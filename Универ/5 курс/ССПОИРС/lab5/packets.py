"""Разбор и формирование пакетов IPv4 и ICMP (RFC 791, RFC 792, RFC 1071) для ЛР 5."""

from __future__ import annotations

import socket
import struct
import time
from dataclasses import dataclass
from typing import Optional

ICMP_ECHO_REPLY = 0
ICMP_DEST_UNREACH = 3
ICMP_ECHO_REQUEST = 8
ICMP_TIME_EXCEEDED = 11

DEST_UNREACH_CODES = {
    0: "Сеть недостижима (Net Unreachable)",
    1: "Хост недостижим (Host Unreachable)",
    2: "Протокол недостижим (Protocol Unreachable)",
    3: "Порт недостижим (Port Unreachable)",
    4: "Требуется фрагментация, установлен DF",
    13: "Административно запрещено фильтром",
}

TIME_EXCEEDED_CODES = {
    0: "Время жизни истекло при передаче (TTL Exceeded in Transit)",
    1: "Истекло время сборки фрагментов",
}

PAYLOAD_MAGIC = b"SPOIRS5!"
PAYLOAD_STRUCT = struct.Struct("!8sdI")  # magic(8B), send_timestamp(float64), probe_tag(uint32)


@dataclass(frozen=True)
class IPv4Header:
    version: int
    ihl_bytes: int
    tos: int
    total_length: int
    identification: int
    flags: int
    fragment_offset: int
    ttl: int
    protocol: int
    checksum: int
    src_ip: str
    dst_ip: str

    def to_dict(self) -> dict:
        return {
            "version": self.version,
            "ihl_bytes": self.ihl_bytes,
            "tos": self.tos,
            "total_length": self.total_length,
            "identification": self.identification,
            "flags": self.flags,
            "fragment_offset": self.fragment_offset,
            "ttl": self.ttl,
            "protocol": self.protocol,
            "checksum": f"0x{self.checksum:04x}",
            "src_ip": self.src_ip,
            "dst_ip": self.dst_ip,
        }


@dataclass(frozen=True)
class ICMPMessage:
    icmp_type: int
    icmp_code: int
    checksum: int
    identifier: int
    sequence: int
    payload: bytes
    send_timestamp: Optional[float]
    inner_ip: Optional[IPv4Header]
    inner_icmp_id: Optional[int]
    inner_icmp_seq: Optional[int]
    inner_send_timestamp: Optional[float]

    @property
    def owner_id(self) -> Optional[int]:
        """Идентификатор потока-отправителя: для Echo Reply — прямой, для ошибок — из вложенного ICMP."""
        if self.icmp_type in (ICMP_ECHO_REPLY, ICMP_ECHO_REQUEST):
            return self.identifier
        return self.inner_icmp_id

    @property
    def owner_seq(self) -> Optional[int]:
        if self.icmp_type in (ICMP_ECHO_REPLY, ICMP_ECHO_REQUEST):
            return self.sequence
        return self.inner_icmp_seq

    @property
    def origin_timestamp(self) -> Optional[float]:
        if self.icmp_type in (ICMP_ECHO_REPLY, ICMP_ECHO_REQUEST):
            return self.send_timestamp
        return self.inner_send_timestamp


def internet_checksum(data: bytes) -> int:
    """16-битная контрольная сумма дополнением до единицы (RFC 1071)."""
    if len(data) % 2 == 1:
        data += b"\x00"
    total = 0
    for i in range(0, len(data), 2):
        total += (data[i] << 8) + data[i + 1]
    while total >> 16:
        total = (total & 0xFFFF) + (total >> 16)
    return (~total) & 0xFFFF


def parse_ipv4_header(raw: bytes) -> IPv4Header:
    if len(raw) < 20:
        raise ValueError("Слишком короткий IPv4-пакет")
    ver_ihl, tos, total_len, ident, flags_frag, ttl, proto, csum, src, dst = struct.unpack(
        "!BBHHHBBH4s4s", raw[:20]
    )
    version = ver_ihl >> 4
    ihl_bytes = (ver_ihl & 0x0F) * 4
    if version != 4 or ihl_bytes < 20 or len(raw) < ihl_bytes:
        raise ValueError(f"Некорректный IPv4-заголовок: version={version}, ihl={ihl_bytes}")
    flags = (flags_frag >> 13) & 0x07
    frag_offset = flags_frag & 0x1FFF
    return IPv4Header(
        version=version,
        ihl_bytes=ihl_bytes,
        tos=tos,
        total_length=total_len,
        identification=ident,
        flags=flags,
        fragment_offset=frag_offset,
        ttl=ttl,
        protocol=proto,
        checksum=csum,
        src_ip=socket.inet_ntoa(src),
        dst_ip=socket.inet_ntoa(dst),
    )


def _extract_timestamp(payload: bytes) -> Optional[float]:
    if len(payload) >= PAYLOAD_STRUCT.size and payload[:8] == PAYLOAD_MAGIC:
        _, ts, _ = PAYLOAD_STRUCT.unpack_from(payload, 0)
        return ts
    return None


def build_echo_request(identifier: int, sequence: int, send_ts: Optional[float] = None, extra_pad: int = 24) -> bytes:
    """Формирует пакет ICMP Echo Request (Type=8, Code=0) с меткой времени в теле."""
    ts = send_ts if send_ts is not None else time.time()
    payload = PAYLOAD_STRUCT.pack(PAYLOAD_MAGIC, ts, sequence & 0xFFFFFFFF) + (b"\x42" * max(0, extra_pad))
    header_zero = struct.pack("!BBHHH", ICMP_ECHO_REQUEST, 0, 0, identifier & 0xFFFF, sequence & 0xFFFF)
    csum = internet_checksum(header_zero + payload)
    header = struct.pack("!BBHHH", ICMP_ECHO_REQUEST, 0, csum, identifier & 0xFFFF, sequence & 0xFFFF)
    return header + payload


def parse_icmp_from_ip_packet(raw_packet: bytes) -> tuple[IPv4Header, ICMPMessage]:
    """Извлекает IPv4-заголовок и ICMP-сообщение (включая вложенный IP/ICMP для ошибок)."""
    ip_hdr = parse_ipv4_header(raw_packet)
    icmp_raw = raw_packet[ip_hdr.ihl_bytes:]
    if len(icmp_raw) < 8:
        raise ValueError("Слишком короткое ICMP-сообщение")

    icmp_type, icmp_code, csum, ident, seq = struct.unpack("!BBHHH", icmp_raw[:8])
    payload = icmp_raw[8:]
    send_ts = _extract_timestamp(payload)

    inner_ip = None
    inner_id = None
    inner_seq = None
    inner_ts = None

    if icmp_type in (ICMP_TIME_EXCEEDED, ICMP_DEST_UNREACH) and len(payload) >= 28:
        try:
            inner_ip = parse_ipv4_header(payload)
            inner_icmp = payload[inner_ip.ihl_bytes:]
            if len(inner_icmp) >= 8:
                _, _, _, inner_id, inner_seq = struct.unpack("!BBHHH", inner_icmp[:8])
                inner_ts = _extract_timestamp(inner_icmp[8:])
        except ValueError:
            pass

    msg = ICMPMessage(
        icmp_type=icmp_type,
        icmp_code=icmp_code,
        checksum=csum,
        identifier=ident,
        sequence=seq,
        payload=payload,
        send_timestamp=send_ts,
        inner_ip=inner_ip,
        inner_icmp_id=inner_id,
        inner_icmp_seq=inner_seq,
        inner_send_timestamp=inner_ts,
    )
    return ip_hdr, msg
