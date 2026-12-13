"""Кроссплатформенная обёртка raw-сокета ICMP и демультиплексирования через MSG_PEEK (ЛР 5)."""

from __future__ import annotations

import select
import socket
import threading
import time
from typing import Optional

from packets import ICMPMessage, IPv4Header, parse_icmp_from_ip_packet

MAX_ICMP_FRAME = 4096


class RawIcmpSocket:
    """Общий raw ICMP-сокет для многопоточного ping/traceroute с контролем MSG_PEEK."""

    def __init__(self) -> None:
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_RAW, socket.IPPROTO_ICMP)
        except PermissionError as exc:
            raise PermissionError(
                "Для создания RAW ICMP-сокета требуются привилегии root / CAP_NET_RAW "
                "(запустите через sudo или внутри Docker-стенда lab5/docker)."
            ) from exc
        self.sock.setblocking(False)
        self._send_lock = threading.Lock()
        self._peek_lock = threading.Lock()

    def close(self) -> None:
        try:
            self.sock.close()
        except OSError:
            pass

    def __enter__(self) -> "RawIcmpSocket":
        return self

    def __exit__(self, *args) -> None:
        self.close()

    def send_icmp(self, target_ip: str, packet: bytes, ttl: Optional[int] = None) -> None:
        """Отправляет ICMP-пакет на целевой IP, при необходимости задавая TTL в IP-заголовке."""
        with self._send_lock:
            if ttl is not None:
                self.sock.setsockopt(socket.IPPROTO_IP, socket.IP_TTL, int(ttl))
            self.sock.sendto(packet, (target_ip, 0))

    def recv_for_owner(
        self,
        expected_id: int,
        expected_seq: Optional[int],
        timeout: float,
        allowed_types: tuple[int, ...],
        expected_src_ip: Optional[str] = None,
    ) -> Optional[tuple[IPv4Header, ICMPMessage, float, int]]:
        """Ожидает ICMP-ответ для конкретного потока через MSG_PEEK.

        Каждый поток просматривает голову входного буфера с флагом MSG_PEEK без удаления.
        Пакет окончательно извлекается без MSG_PEEK только если его ICMP-идентификатор
        совпадает с expected_id текущего потока (или пакет устарел/не относится к активным потокам).
        Возвращает (ip_hdr, icmp_msg, recv_timestamp, peek_count) либо None по таймауту.
        """
        deadline = time.monotonic() + timeout
        peek_count = 0
        foreign_head_since: Optional[float] = None

        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return None

            ready, _, _ = select.select([self.sock], [], [], min(remaining, 0.02))
            if not ready:
                continue

            with self._peek_lock:
                try:
                    raw, _ = self.sock.recvfrom(MAX_ICMP_FRAME, socket.MSG_PEEK)
                    peek_count += 1
                except BlockingIOError:
                    continue

                now_ts = time.time()
                try:
                    ip_hdr, icmp_msg = parse_icmp_from_ip_packet(raw)
                except ValueError:
                    # Нераспознанный пакет вычитываем, чтобы не блокировать очередь буфера
                    self._consume_one()
                    foreign_head_since = None
                    continue

                matches_owner = icmp_msg.owner_id == (expected_id & 0xFFFF)
                matches_type = icmp_msg.icmp_type in allowed_types
                matches_seq = expected_seq is None or icmp_msg.owner_seq == (expected_seq & 0xFFFF)
                matches_src = expected_src_ip is None or ip_hdr.src_ip == expected_src_ip

                if matches_owner and matches_type and matches_seq and matches_src:
                    self._consume_one()
                    return ip_hdr, icmp_msg, now_ts, peek_count

                if matches_owner and not matches_type:
                    # Чужой тип (например собственный Echo Request на loopback) — удаляем сразу
                    self._consume_one()
                    foreign_head_since = None
                    continue

                # Пакет принадлежит другому потоку: оставляем в буфере на короткое окно,
                # чтобы целевой поток забрал его; если никто не забрал за 0.08 с — очищаем голову.
                now_mono = time.monotonic()
                if foreign_head_since is None:
                    foreign_head_since = now_mono
                elif now_mono - foreign_head_since > 0.08:
                    self._consume_one()
                    foreign_head_since = None

            time.sleep(0.001)

    def _consume_one(self) -> None:
        try:
            self.sock.recvfrom(MAX_ICMP_FRAME)
        except BlockingIOError:
            pass
