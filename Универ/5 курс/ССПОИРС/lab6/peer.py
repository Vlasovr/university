"""Сетевой узел однорангового UDP-чата (Broadcast + Multicast, ЛР 6)."""

from __future__ import annotations

import os
import select
import socket
import struct
import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Set

from net_ifaces import InterfaceInfo, select_interface
from protocol import ChatPacket, MAX_PACKET_BYTES, MessageType, TransportMode

DEFAULT_BROADCAST_PORT = 50600
DEFAULT_MULTICAST_GROUP = "239.255.42.99"
DEFAULT_MULTICAST_PORT = 50601
PEER_TTL_SECONDS = 15.0
HEARTBEAT_INTERVAL = 4.0


@dataclass
class PeerEntry:
    peer_id: str
    name: str
    ip: str
    last_seen: float
    channels: Set[str] = field(default_factory=set)

    def to_dict(self) -> dict:
        return {
            "peer_id": self.peer_id,
            "name": self.name,
            "ip": self.ip,
            "channels": sorted(self.channels),
            "last_seen": round(self.last_seen, 3),
        }


def _enable_reuse(sock: socket.socket) -> None:
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    if hasattr(socket, "SO_REUSEPORT"):
        try:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
        except OSError:
            pass


def _mreq(group: str, iface_ip: str) -> bytes:
    return struct.pack("4s4s", socket.inet_aton(group), socket.inet_aton(iface_ip))


class ChatPeer:
    """Одноранговый узел чата с поддержкой Broadcast, Multicast, discovery и ignore."""

    def __init__(
        self,
        name: Optional[str] = None,
        mode: str = TransportMode.BOTH,
        iface_name: Optional[str] = None,
        broadcast_port: int = DEFAULT_BROADCAST_PORT,
        multicast_group: str = DEFAULT_MULTICAST_GROUP,
        multicast_port: int = DEFAULT_MULTICAST_PORT,
        broadcast_target: Optional[str] = None,
        on_event: Optional[Callable[[str, dict], None]] = None,
        allow_loopback: bool = False,
        peer_id: Optional[str] = None,
        advertised_ip: Optional[str] = None,
    ) -> None:
        self.iface: InterfaceInfo = select_interface(iface_name, allow_loopback=allow_loopback)
        self.advertised_ip = advertised_ip or self.iface.ip
        self.broadcast_target = broadcast_target or self.iface.broadcast
        self.peer_id = peer_id or f"{os.getpid()}-{uuid.uuid4().hex[:6]}"
        self.name = name or f"peer-{self.peer_id[-4:]}"
        self.mode = mode
        self.broadcast_port = broadcast_port
        self.multicast_group = multicast_group
        self.multicast_port = multicast_port
        self.on_event = on_event

        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._bcast_sock: Optional[socket.socket] = None
        self._mcast_sock: Optional[socket.socket] = None
        self._mcast_joined = False
        self._rx_thread: Optional[threading.Thread] = None
        self._hb_thread: Optional[threading.Thread] = None

        self._peers: Dict[str, PeerEntry] = {}
        self._ignored_targets: Set[str] = set()
        self.received_messages: List[dict] = []
        self.dropped_ignored: List[dict] = []

    def start(self) -> None:
        self._bcast_sock = self._create_broadcast_socket()
        self._mcast_sock = self._create_multicast_socket()
        if self.mode in (TransportMode.MULTICAST, TransportMode.BOTH):
            self.join_multicast()
        self._stop.clear()
        self._rx_thread = threading.Thread(target=self._recv_loop, daemon=True)
        self._hb_thread = threading.Thread(target=self._heartbeat_loop, daemon=True)
        self._rx_thread.start()
        self._hb_thread.start()
        self.send_discovery(MessageType.HELLO)

    def stop(self) -> None:
        if self._stop.is_set():
            return
        try:
            self.send_discovery(MessageType.BYE)
        except OSError:
            pass
        self._stop.set()
        if self._rx_thread:
            self._rx_thread.join(timeout=1.5)
        if self._hb_thread:
            self._hb_thread.join(timeout=1.5)
        if self._mcast_joined:
            try:
                self.leave_multicast()
            except OSError:
                pass
        for sock in (self._bcast_sock, self._mcast_sock):
            if sock:
                try:
                    sock.close()
                except OSError:
                    pass
        self._bcast_sock = None
        self._mcast_sock = None

    def _create_broadcast_socket(self) -> socket.socket:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
        _enable_reuse(sock)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.bind(("", self.broadcast_port))
        sock.setblocking(False)
        return sock

    def _create_multicast_socket(self) -> socket.socket:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
        _enable_reuse(sock)
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, struct.pack("b", 2))
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_LOOP, 1)
        try:
            sock.setsockopt(
                socket.IPPROTO_IP,
                socket.IP_MULTICAST_IF,
                socket.inet_aton(self.iface.ip),
            )
        except OSError:
            pass
        sock.bind(("", self.multicast_port))
        sock.setblocking(False)
        return sock

    @property
    def multicast_joined(self) -> bool:
        return self._mcast_joined

    def join_multicast(self) -> bool:
        if not self._mcast_sock or self._mcast_joined:
            return False
        self._mcast_sock.setsockopt(
            socket.IPPROTO_IP,
            socket.IP_ADD_MEMBERSHIP,
            _mreq(self.multicast_group, self.iface.ip),
        )
        self._mcast_joined = True
        self._emit("system", {"message": f"Вход в multicast-группу {self.multicast_group}:{self.multicast_port}"})
        return True

    def leave_multicast(self) -> bool:
        if not self._mcast_sock or not self._mcast_joined:
            return False
        self._mcast_sock.setsockopt(
            socket.IPPROTO_IP,
            socket.IP_DROP_MEMBERSHIP,
            _mreq(self.multicast_group, self.iface.ip),
        )
        self._mcast_joined = False
        self._emit("system", {"message": f"Выход из multicast-группы {self.multicast_group}"})
        return True

    def ignore_host(self, target_ip: str, propagate: bool = True) -> None:
        with self._lock:
            self._ignored_targets.add(target_ip)
        self._emit("ignore", {"target_ip": target_ip, "propagate": propagate})
        if propagate:
            self._send_control(MessageType.IGNORE, target_ip=target_ip)

    def unignore_host(self, target_ip: str, propagate: bool = True) -> None:
        with self._lock:
            self._ignored_targets.discard(target_ip)
        self._emit("unignore", {"target_ip": target_ip, "propagate": propagate})
        if propagate:
            self._send_control(MessageType.UNIGNORE, target_ip=target_ip)

    def get_ignored_hosts(self) -> List[str]:
        with self._lock:
            return sorted(self._ignored_targets)

    def get_peers(self) -> List[PeerEntry]:
        cutoff = time.time() - PEER_TTL_SECONDS
        with self._lock:
            stale = [pid for pid, entry in self._peers.items() if entry.last_seen < cutoff]
            for pid in stale:
                self._peers.pop(pid, None)
            return list(self._peers.values())

    def send_chat(self, text: str, channel: Optional[str] = None) -> None:
        target_mode = channel or self.mode
        if target_mode == TransportMode.BOTH:
            self._send_one(MessageType.CHAT, TransportMode.BROADCAST, text=text)
            if self._mcast_joined:
                self._send_one(MessageType.CHAT, TransportMode.MULTICAST, text=text)
            return
        if target_mode == TransportMode.MULTICAST and not self._mcast_joined:
            raise RuntimeError("Узел вышел из multicast-группы; выполните /join перед отправкой.")
        self._send_one(MessageType.CHAT, target_mode, text=text)

    def send_discovery(self, msg_type: str) -> None:
        if self.mode in (TransportMode.BROADCAST, TransportMode.BOTH):
            self._send_one(msg_type, TransportMode.BROADCAST)
        if self.mode in (TransportMode.MULTICAST, TransportMode.BOTH) and self._mcast_joined:
            self._send_one(msg_type, TransportMode.MULTICAST)

    def _send_control(self, msg_type: str, target_ip: str) -> None:
        if self._mcast_joined:
            self._send_one(msg_type, TransportMode.MULTICAST, target_ip=target_ip)
        elif self.mode == TransportMode.BROADCAST:
            self._send_one(msg_type, TransportMode.BROADCAST, target_ip=target_ip)

    def _send_one(self, msg_type: str, channel: str, text: str = "", target_ip: str = "") -> None:
        pkt = ChatPacket(
            msg_type=msg_type,
            peer_id=self.peer_id,
            sender_name=self.name,
            sender_ip=self.advertised_ip,
            channel=channel,
            text=text,
            target_ip=target_ip,
        )
        raw = pkt.encode()
        if channel == TransportMode.BROADCAST and self._bcast_sock:
            self._bcast_sock.sendto(raw, (self.broadcast_target, self.broadcast_port))
        elif channel == TransportMode.MULTICAST and self._mcast_sock:
            self._mcast_sock.sendto(raw, (self.multicast_group, self.multicast_port))

    def _recv_loop(self) -> None:
        while not self._stop.is_set():
            sockets = [s for s in (self._bcast_sock, self._mcast_sock) if s is not None]
            if not sockets:
                break
            try:
                ready, _, _ = select.select(sockets, [], [], 0.15)
            except OSError:
                break
            for sock in ready:
                self._drain_socket(sock)

    def _drain_socket(self, sock: socket.socket) -> None:
        expected_channel = TransportMode.BROADCAST if sock is self._bcast_sock else TransportMode.MULTICAST
        while True:
            try:
                data, addr = sock.recvfrom(MAX_PACKET_BYTES + 256)
            except BlockingIOError:
                return
            except OSError:
                return
            pkt = ChatPacket.decode(data, fallback_ip=addr[0])
            if not pkt or pkt.peer_id == self.peer_id:
                continue
            if expected_channel == TransportMode.MULTICAST and not self._mcast_joined:
                continue
            self._handle_packet(pkt, addr[0])

    def _handle_packet(self, pkt: ChatPacket, src_ip: str) -> None:
        effective_ip = pkt.sender_ip or src_ip
        if pkt.msg_type == MessageType.BYE:
            with self._lock:
                self._peers.pop(pkt.peer_id, None)
            self._emit("peer_left", {"peer_id": pkt.peer_id, "name": pkt.sender_name, "ip": effective_ip})
            return

        self._record_peer(pkt, effective_ip)
        if pkt.msg_type == MessageType.HELLO:
            self._send_one(MessageType.HERE, pkt.channel)
            return
        if pkt.msg_type == MessageType.HERE:
            return
        if pkt.msg_type == MessageType.IGNORE and pkt.target_ip:
            with self._lock:
                self._ignored_targets.add(pkt.target_ip)
            self._emit("force_ignore", {"by": pkt.sender_name, "target_ip": pkt.target_ip})
            return
        if pkt.msg_type == MessageType.UNIGNORE and pkt.target_ip:
            with self._lock:
                self._ignored_targets.discard(pkt.target_ip)
            self._emit("force_unignore", {"by": pkt.sender_name, "target_ip": pkt.target_ip})
            return
        if pkt.msg_type == MessageType.CHAT:
            self._handle_chat_message(pkt, effective_ip)

    def _record_peer(self, pkt: ChatPacket, effective_ip: str) -> None:
        now = time.time()
        with self._lock:
            entry = self._peers.get(pkt.peer_id)
            if entry is None:
                self._peers[pkt.peer_id] = PeerEntry(
                    peer_id=pkt.peer_id,
                    name=pkt.sender_name,
                    ip=effective_ip,
                    last_seen=now,
                    channels={pkt.channel},
                )
            else:
                entry.name = pkt.sender_name
                entry.ip = effective_ip
                entry.last_seen = now
                entry.channels.add(pkt.channel)

    def _handle_chat_message(self, pkt: ChatPacket, effective_ip: str) -> None:
        record = {
            "peer_id": pkt.peer_id,
            "name": pkt.sender_name,
            "ip": effective_ip,
            "channel": pkt.channel,
            "text": pkt.text,
            "ts": pkt.timestamp,
        }
        with self._lock:
            if effective_ip in self._ignored_targets or pkt.peer_id in self._ignored_targets:
                self.dropped_ignored.append(record)
                return
            self.received_messages.append(record)
        self._emit("chat", record)

    def _heartbeat_loop(self) -> None:
        while not self._stop.wait(HEARTBEAT_INTERVAL):
            try:
                self.send_discovery(MessageType.HERE)
            except OSError:
                pass

    def _emit(self, kind: str, payload: dict) -> None:
        if self.on_event:
            self.on_event(kind, payload)
