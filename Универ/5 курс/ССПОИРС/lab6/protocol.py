"""Протокол прикладного уровня для однорангового UDP-чата (ЛР 6)."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from typing import Any, Optional

MAX_PACKET_BYTES = 1400


class MessageType:
    HELLO = "HELLO"
    HERE = "HERE"
    BYE = "BYE"
    CHAT = "CHAT"
    IGNORE = "IGNORE"
    UNIGNORE = "UNIGNORE"


class TransportMode:
    BROADCAST = "broadcast"
    MULTICAST = "multicast"
    BOTH = "both"


@dataclass(frozen=True)
class ChatPacket:
    msg_type: str
    peer_id: str
    sender_name: str
    sender_ip: str
    channel: str
    text: str = ""
    target_ip: str = ""
    timestamp: float = 0.0

    def encode(self) -> bytes:
        payload: dict[str, Any] = {
            "v": 1,
            "type": self.msg_type,
            "peer_id": self.peer_id,
            "name": self.sender_name,
            "ip": self.sender_ip,
            "channel": self.channel,
            "ts": round(self.timestamp or time.time(), 3),
        }
        if self.text:
            payload["text"] = self.text
        if self.target_ip:
            payload["target_ip"] = self.target_ip
        raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        if len(raw) > MAX_PACKET_BYTES:
            raise ValueError(f"Сообщение превышает лимит дейтаграммы ({len(raw)} > {MAX_PACKET_BYTES} байт)")
        return raw

    @classmethod
    def decode(cls, data: bytes, fallback_ip: str = "") -> Optional["ChatPacket"]:
        try:
            obj = json.loads(data.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return None
        if not isinstance(obj, dict) or obj.get("v") != 1:
            return None
        msg_type = str(obj.get("type", ""))
        peer_id = str(obj.get("peer_id", ""))
        if not msg_type or not peer_id:
            return None
        return cls(
            msg_type=msg_type,
            peer_id=peer_id,
            sender_name=str(obj.get("name", "peer")),
            sender_ip=str(obj.get("ip") or fallback_ip),
            channel=str(obj.get("channel", TransportMode.BROADCAST)),
            text=str(obj.get("text", "")),
            target_ip=str(obj.get("target_ip", "")),
            timestamp=float(obj.get("ts", 0.0)),
        )
