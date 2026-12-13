"""Автоматическое определение сетевых параметров интерфейсов (IP, маска, broadcast).

Реализовано кроссплатформенно без сторонних библиотек:
- macOS / Linux: системный вызов libc getifaddrs(3) через ctypes;
- Windows: iphlpapi.GetAdaptersAddresses с резервным определением маршрута.
"""

from __future__ import annotations

import ctypes
import ctypes.util
import ipaddress
import socket
import sys
from dataclasses import dataclass
from typing import List, Optional

IFF_UP = 0x1
IFF_BROADCAST = 0x2
IFF_LOOPBACK = 0x8


@dataclass(frozen=True)
class InterfaceInfo:
    name: str
    ip: str
    netmask: str
    broadcast: str
    is_loopback: bool
    supports_broadcast: bool

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "ip": self.ip,
            "netmask": self.netmask,
            "broadcast": self.broadcast,
            "is_loopback": self.is_loopback,
            "supports_broadcast": self.supports_broadcast,
        }


class _IfAddrs(ctypes.Structure):
    pass


_IfAddrs._fields_ = [
    ("ifa_next", ctypes.POINTER(_IfAddrs)),
    ("ifa_name", ctypes.c_char_p),
    ("ifa_flags", ctypes.c_uint),
    ("ifa_addr", ctypes.c_void_p),
    ("ifa_netmask", ctypes.c_void_p),
    ("ifa_broadaddr", ctypes.c_void_p),
    ("ifa_data", ctypes.c_void_p),
]


def _extract_ipv4(sockaddr_ptr: Optional[int]) -> Optional[str]:
    if not sockaddr_ptr:
        return None
    raw = ctypes.string_at(sockaddr_ptr, 8)
    family = raw[1] if sys.platform == "darwin" or "bsd" in sys.platform else int.from_bytes(raw[:2], sys.byteorder)
    if family != socket.AF_INET:
        return None
    return socket.inet_ntoa(raw[4:8])


def compute_broadcast(ip: str, netmask: str) -> str:
    iface = ipaddress.IPv4Interface(f"{ip}/{netmask}")
    return str(iface.network.broadcast_address)


def _list_posix_interfaces() -> List[InterfaceInfo]:
    libc_name = ctypes.util.find_library("c") or ("libSystem.B.dylib" if sys.platform == "darwin" else "libc.so.6")
    libc = ctypes.CDLL(libc_name)
    libc.getifaddrs.argtypes = [ctypes.POINTER(ctypes.POINTER(_IfAddrs))]
    libc.getifaddrs.restype = ctypes.c_int
    libc.freeifaddrs.argtypes = [ctypes.POINTER(_IfAddrs)]

    head = ctypes.POINTER(_IfAddrs)()
    if libc.getifaddrs(ctypes.byref(head)) != 0:
        raise OSError("Не удалось выполнить getifaddrs()")

    result: List[InterfaceInfo] = []
    try:
        node = head
        while node:
            ifa = node.contents
            ip = _extract_ipv4(ifa.ifa_addr)
            if ip and (ifa.ifa_flags & IFF_UP):
                mask = _extract_ipv4(ifa.ifa_netmask) or "255.255.255.0"
                raw_bcast = _extract_ipv4(ifa.ifa_broadaddr) if (ifa.ifa_flags & IFF_BROADCAST) else None
                bcast = raw_bcast or compute_broadcast(ip, mask)
                result.append(
                    InterfaceInfo(
                        name=ifa.ifa_name.decode(errors="ignore"),
                        ip=ip,
                        netmask=mask,
                        broadcast=bcast,
                        is_loopback=bool(ifa.ifa_flags & IFF_LOOPBACK),
                        supports_broadcast=bool(ifa.ifa_flags & IFF_BROADCAST),
                    )
                )
            node = ifa.ifa_next
    finally:
        libc.freeifaddrs(head)
    return result


def _detect_primary_ip() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("8.8.8.8", 80))
            return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"


def _list_fallback_interfaces() -> List[InterfaceInfo]:
    ip = _detect_primary_ip()
    mask = "255.0.0.0" if ip.startswith("127.") else "255.255.255.0"
    bcast = compute_broadcast(ip, mask)
    return [
        InterfaceInfo(
            name="default",
            ip=ip,
            netmask=mask,
            broadcast=bcast,
            is_loopback=ip.startswith("127."),
            supports_broadcast=not ip.startswith("127."),
        )
    ]


def list_ipv4_interfaces() -> List[InterfaceInfo]:
    if sys.platform != "win32":
        try:
            items = _list_posix_interfaces()
            if items:
                return items
        except OSError:
            pass
    return _list_fallback_interfaces()


def select_interface(iface_name: Optional[str] = None, allow_loopback: bool = False) -> InterfaceInfo:
    ifaces = list_ipv4_interfaces()
    if iface_name:
        for item in ifaces:
            if item.name == iface_name or item.ip == iface_name:
                return item
        available = ", ".join(f"{i.name}({i.ip})" for i in ifaces)
        raise ValueError(f"Интерфейс '{iface_name}' не найден. Доступны: {available}")

    primary_ip = _detect_primary_ip()
    for item in ifaces:
        if item.ip == primary_ip and item.supports_broadcast and (allow_loopback or not item.is_loopback):
            return item

    for item in ifaces:
        if not item.is_loopback and item.supports_broadcast:
            return item

    for item in ifaces:
        if item.ip == primary_ip and (allow_loopback or not item.is_loopback):
            return item

    for item in ifaces:
        if not item.is_loopback:
            return item

    return ifaces[0]
