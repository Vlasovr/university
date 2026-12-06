"""Единый источник данных курсового проекта «Локальная компьютерная сеть», вариант 4.

Из этого файла берут данные:
  * генераторы чертежей (С1, С2, С3, ПЭ, Д1);
  * сборщик пояснительной записки (таблицы адресации, портов, смета, расчёт кабеля);
  * конфигурации устройств (адреса, VLAN, порты).

Менять адрес, модель или цену нужно только здесь.
Цены: минимальные подтверждённые цены магазинов РБ на 26.10.2026 (research/*.md).
"""
from __future__ import annotations

import ipaddress
import math
from dataclasses import dataclass, field

# --------------------------------------------------------------------------
# Общие сведения
# --------------------------------------------------------------------------
PROJECT = {
    "topic": "Локальная компьютерная сеть",
    "variant": 4,
    "group": "250541",
    "student": "Власов Р. Е.",
    "student_short": "Власов",
    "student_title": "Р. Е. Власов",
    "supervisor": "Смирнов Ю. В.",
    "supervisor_short": "Смирнов",
    "supervisor_title": "Ю. В. Смирнов",
    "university": "Белорусский государственный университет информатики и радиоэлектроники",
    "faculty": "компьютерных систем и сетей",
    "department": "электронных вычислительных машин",
    "discipline": "Оборудование компьютерных сетей",
    "year": 2026,
    "pz_code": "БГУИР КП 1-40 02 01 004 ПЗ",
    # Обозначение документов по образцам кафедры и СТП: ГУИР.<код спец.>.<вариант> <код>
    "doc_prefix": "ГУИР.400201.004",
    "org_block": "ЭВМ, гр. 250541",
    "prices_date": "26.10.2026",
}

DOCS = {
    "C1": {"code": "С1", "title": "Схема СКС структурная", "format": "А3"},
    "C2": {"code": "С2", "title": "Схема СКС функциональная", "format": "А3"},
    "C3": {"code": "С3", "title": "План здания", "format": "А3", "sheets": 2},
    "PE": {"code": "ПЭ", "title": "Перечень оборудования, изделий и материалов", "format": "А4"},
    "D1": {"code": "Д1", "title": "Ведомость документов", "format": "А4"},
}


def doc_id(key: str) -> str:
    return f"{PROJECT['doc_prefix']} {DOCS[key]['code']}"


# --------------------------------------------------------------------------
# VLAN и адресация
# --------------------------------------------------------------------------
@dataclass
class Vlan:
    vid: int
    name: str
    purpose: str
    hosts_now: dict  # {building: число узлов сейчас}
    policy: str


VLANS = [
    Vlan(10, "PC", "Стационарные ПК сотрудников", {1: 5, 2: 7},
         "Internet только TCP/80; файловый сервер (SMB, TCP/445); принтер своего здания"),
    Vlan(20, "WIFI", "Личные смартфоны (Wi-Fi)", {1: 11, 2: 11},
         "Internet только TCP/80; DNS к маршрутизатору; доступа к внутренним сетям нет"),
    Vlan(30, "PRINT", "Сетевые принтеры", {1: 1, 2: 1},
         "Соединения не инициирует; доступ только из VLAN 10 своего здания"),
    Vlan(40, "SRV", "Файловый сервер (только здание 1)", {1: 1},
         "Доступ по SMB из VLAN 10 обоих зданий; управление только с ПК администратора"),
    Vlan(99, "MGMT", "Управление сетевым оборудованием", {1: 2, 2: 2},
         "Доступ только с ПК администратора; глобальных IPv6-адресов нет"),
]
VLAN_BY_ID = {v.vid: v for v in VLANS}

# Внутренние IPv4-блоки зданий и распределение VLSM (крупные подсети первыми)
BUILDING_V4_BLOCK = {1: "10.1.0.0/24", 2: "10.2.0.0/24"}
SUBNETS_V4 = {
    1: {20: "10.1.0.0/27", 10: "10.1.0.32/28", 99: "10.1.0.48/29", 30: "10.1.0.56/29", 40: "10.1.0.64/29"},
    2: {20: "10.2.0.0/27", 10: "10.2.0.32/28", 99: "10.2.0.48/29", 30: "10.2.0.56/29"},
}
GROWTH = 0.5  # запас на рост числа узлов 50 %

# Публичные адреса (документационные диапазоны RFC 5737 / RFC 3849 вместо выданных провайдером)
WAN = {
    1: {"v4": "203.0.113.2/30", "v4_gw": "203.0.113.1",
        "v6": "2001:db8:ff01::2/64", "v6_gw": "2001:db8:ff01::1",
        "v6_prefix": "2001:db8:1100::/56"},
    2: {"v4": "198.51.100.2/30", "v4_gw": "198.51.100.1",
        "v6": "2001:db8:ff02::2/64", "v6_gw": "2001:db8:ff02::1",
        "v6_prefix": "2001:db8:2200::/56"},
}
# Туннель GRE поверх IPsec (IKEv2, транспортный режим) между зданиями
TUNNEL = {
    "name": "gre-nio",
    "v4": {1: "172.16.0.1/30", 2: "172.16.0.2/30"},
    "v6": {1: "fd00:4e49:4f::1/64", 2: "fd00:4e49:4f::2/64"},
    "mtu": 1400,
}
PROVIDER_DNS = ["93.84.127.254", "193.232.248.2"]  # пример, заменяется выданными провайдером


def v6_subnet(b: int, vid: int) -> str:
    base = {1: "2001:db8:1100", 2: "2001:db8:2200"}[b]
    return f"{base}:{vid}::/64"


def gw4(b: int, vid: int) -> str:
    net = ipaddress.ip_network(SUBNETS_V4[b][vid])
    return str(net.network_address + 1)


def host4(b: int, vid: int, n: int) -> str:
    """n-й адрес подсети (1 = шлюз)."""
    net = ipaddress.ip_network(SUBNETS_V4[b][vid])
    return str(net.network_address + n)


def prefix_len(b: int, vid: int) -> int:
    return ipaddress.ip_network(SUBNETS_V4[b][vid]).prefixlen


def mask(b: int, vid: int) -> str:
    return str(ipaddress.ip_network(SUBNETS_V4[b][vid]).netmask)


def vlsm_rows():
    """Строки таблицы расчёта подсетей: здание, VLAN, узлов, с запасом, нужно адресов, префикс, подсеть, диапазон."""
    rows = []
    for b in (1, 2):
        for vid, cidr in SUBNETS_V4[b].items():
            v = VLAN_BY_ID[vid]
            n = v.hosts_now.get(b, 0)
            need = math.ceil(n * (1 + GROWTH)) + 1  # + шлюз
            net = ipaddress.ip_network(cidr)
            hosts = list(net.hosts())
            rows.append({
                "b": b, "vid": vid, "name": v.name, "now": n, "need": need,
                "capacity": net.num_addresses - 2, "prefix": net.prefixlen,
                "cidr": cidr, "mask": str(net.netmask),
                "first": str(hosts[0]), "last": str(hosts[-1]),
                "bcast": str(net.broadcast_address), "v6": v6_subnet(b, vid) if vid != 99 else "—",
            })
    return rows


# --------------------------------------------------------------------------
# Устройства (позиционные обозначения сквозные для всего проекта)
# --------------------------------------------------------------------------
@dataclass
class Device:
    pos: str
    kind: str          # router | switch | ap | pc | printer | nas | ups
    model: str
    b: int             # здание
    room: str          # ключ помещения
    vlan: int | None = None
    v4: str | None = None
    v6: str | None = None
    sw_port: int | None = None    # порт коммутатора своего здания
    socket: str | None = None     # обозначение розетки
    addr_mode: str = ""
    note: str = ""


ROUTER_MODEL = "MikroTik hEX refresh (E50UG)"
SWITCH_MODEL = "TP-Link TL-SG2016P"
AP_MODEL = "TP-Link EAP613"
PC_MODEL = "TGPC Office 93037 I-X"
PRINTER_MODEL = "Pantum CP1100DN"
NAS_MODEL = "Synology DS223j"

ADMIN_PC = "PC1"  # рабочее место ответственного за сеть (лаборатория здания 1)

DEVICES: list[Device] = []


def _add(d: Device):
    DEVICES.append(d)
    return d


# Здание 1
_add(Device("RT1", "router", ROUTER_MODEL, 1, "srv", 99, host4(1, 99, 1), None, 16, None, "статический",
            "ether1 – WAN, ether2 – trunk к SW1"))
_add(Device("SW1", "switch", SWITCH_MODEL, 1, "srv", 99, host4(1, 99, 2), None, None, None, "статический"))
_add(Device("AP1", "ap", AP_MODEL, 1, "lab", 99, host4(1, 99, 3), None, 1, "XS6", "статический",
            "SSID NIO-Staff → VLAN 20"))
for i in range(1, 5):
    _add(Device(f"PC{i}", "pc", PC_MODEL, 1, "lab", 10, host4(1, 10, 1 + i), "SLAAC", 1 + i, f"XS{i}",
                "DHCP (резерв. по MAC)", "ПК администратора" if f"PC{i}" == ADMIN_PC else ""))
_add(Device("PC5", "pc", PC_MODEL, 1, "dir", 10, host4(1, 10, 6), "SLAAC", 6, "XS8", "DHCP (резерв. по MAC)"))
_add(Device("PR1", "printer", PRINTER_MODEL, 1, "lab", 30, host4(1, 30, 2), "2001:db8:1100:30::10", 7, "XS5",
            "статический"))
_add(Device("FS1", "nas", NAS_MODEL, 1, "srv", 40, host4(1, 40, 2), "2001:db8:1100:40::10", 8, None, "статический",
            "в шкафу ШТ1"))
# Здание 2
_add(Device("RT2", "router", ROUTER_MODEL, 2, "srv", 99, host4(2, 99, 1), None, 16, None, "статический",
            "ether1 – WAN, ether2 – trunk к SW2"))
_add(Device("SW2", "switch", SWITCH_MODEL, 2, "srv", 99, host4(2, 99, 2), None, None, None, "статический"))
_add(Device("AP2", "ap", AP_MODEL, 2, "lab", 99, host4(2, 99, 3), None, 1, "XS17", "статический",
            "SSID NIO-Staff → VLAN 20"))
for k, i in enumerate(range(6, 12)):
    _add(Device(f"PC{i}", "pc", PC_MODEL, 2, "lab", 10, host4(2, 10, 2 + k), "SLAAC", 2 + k, f"XS{10 + k}",
                "DHCP (резерв. по MAC)"))
_add(Device("PC12", "pc", PC_MODEL, 2, "acc", 10, host4(2, 10, 8), "SLAAC", 8, "XS19", "DHCP (резерв. по MAC)"))
_add(Device("PR2", "printer", PRINTER_MODEL, 2, "lab", 30, host4(2, 30, 2), "2001:db8:2200:30::10", 9, "XS16",
            "статический"))

DEV = {d.pos: d for d in DEVICES}

# Мобильные устройства (личные, не закупаются): DHCP в VLAN 20
MOBILE = {1: {"lab": 10, "dir": 1}, 2: {"lab": 10, "acc": 1}}

SSID = {"name": "NIO-Staff", "security": "WPA2/WPA3-Personal (AES)", "vlan": 20,
        "isolation": "изоляция клиентов включена", "bands": "2,4 ГГц (кан. 1) и 5 ГГц (кан. 36)"}


def router_ports(b: int):
    sw = f"SW{b}"
    return [
        ("ether1", "WAN", f"провайдер, {WAN[b]['v4']}"),
        ("ether2", "trunk 802.1Q", f"{sw} порт 16 (VLAN {', '.join(str(v) for v in sorted(SUBNETS_V4[b]))})"),
        ("ether3", "резерв", "отключён"),
        ("ether4", "резерв", "отключён"),
        ("ether5", "резерв", "отключён"),
    ]


def switch_ports(b: int):
    """Таблица портов коммутатора: (порт, режим, VLAN, устройство, розетка/примечание)."""
    rows = []
    used = {}
    for d in DEVICES:
        if d.b == b and d.sw_port and d.kind not in ("router",):
            used[d.sw_port] = d
    for p in range(1, 17):
        if p == 16:
            vl = ",".join(str(v) for v in sorted(SUBNETS_V4[b]))
            rows.append((p, "trunk", f"{vl} (tagged)", f"RT{b} ether2", "патч-корд в шкафу"))
        elif p in used:
            d = used[p]
            if d.kind == "ap":
                rows.append((p, "trunk, PoE+", "99 untagged (PVID 99), 20 tagged", d.pos, d.socket))
            else:
                rows.append((p, "access", f"{d.vlan} (PVID {d.vlan})", d.pos, d.socket or "патч-корд в шкафу"))
        else:
            rows.append((p, "отключён", "—", "резерв", "—"))
    return rows


# --------------------------------------------------------------------------
# Здания и помещения (координаты в метрах, внутренний контур наружных стен,
# x – вправо, y – вниз; толщина наружной стены 0,40 м, перегородок 0,12 м)
# --------------------------------------------------------------------------
CEILING_H = 3.0
DUCT_H = 2.3      # высота магистрального короба
SOCKET_H = 0.3    # высота розеток
CAB_BOTTOM_H = 1.2  # низ настенного шкафа


@dataclass
class Room:
    key: str
    name: str
    rect: tuple   # x0, y0, x1, y1
    label_area: float
    note: str = ""


@dataclass
class Socket:
    sid: str
    room: str
    pos: tuple          # точка на стене (x, y)
    wall: str           # 'N','S','W','E' – сторона стены, на которой стоит розетка
    device: str | None  # позиционное обозначение или None (резерв)
    path: list          # горизонтальная трасса от шкафа: список точек (x, y), первая – шкаф
    ceiling: bool = False   # розетка у потолка (для точки доступа)
    panel_port: int = 0
    branch: int = 1         # число конечных точек трассы, проложенных вне магистрального короба


@dataclass
class Building:
    num: int
    title: str
    size: tuple                 # внутренние размеры (W, H)
    rooms: list
    doors: list                 # (x, y, ширина, ориентация 'h'|'v', сторона открывания)
    windows: list               # (x0, y0, x1, y1) на наружной стене
    entrance: tuple
    cabinet: dict
    ap: tuple                   # координаты точки доступа на потолке
    sockets: list = field(default_factory=list)
    partitions: list = field(default_factory=list)   # отрезки перегородок ((x0,y0),(x1,y1))


B1 = Building(
    1, "Здание 1", (10.0, 6.0),
    rooms=[
        Room("lab", "Лаборатория", (0.0, 0.0, 5.0, 4.0), 20.0),
        Room("dir", "Кабинет директора", (5.0, 0.0, 7.5, 4.0), 10.0),
        Room("srv", "Служебное помещение (серверная)", (7.5, 0.0, 10.0, 4.0), 10.0),
        Room("aux", "Служебное помещение", (0.0, 4.0, 2.5, 6.0), 5.0),
        Room("cor", "Коридор", (2.5, 4.0, 10.0, 6.0), 15.0),
    ],
    doors=[
        (3.6, 4.0, 0.9, "h", "up"),     # лаборатория
        (5.8, 4.0, 0.9, "h", "up"),     # кабинет директора
        (8.4, 4.0, 0.9, "h", "up"),     # серверная
        (2.5, 4.6, 0.8, "v", "left"),   # служебное 5 м²
        (10.0, 4.55, 1.0, "v", "right"),  # входная (в наружной стене)
    ],
    windows=[(1.0, 0.0, 2.2, 0.0), (3.0, 0.0, 4.2, 0.0), (0.0, 1.4, 0.0, 2.6),
             (5.65, 0.0, 6.85, 0.0), (8.3, 0.0, 9.3, 0.0), (5.5, 6.0, 6.7, 6.0), (0.8, 6.0, 1.6, 6.0)],
    entrance=(10.0, 5.05),
    cabinet={"room": "srv", "x": 7.5, "y": 0.9, "w": 0.55, "d": 0.45, "wall": "W", "units": 9,
             "model": "NTSS Lime NTSS-WL9U5545GS"},
    ap=(3.0, 2.0),
    partitions=[((5.0, 0.0), (5.0, 4.0)), ((7.5, 0.0), (7.5, 4.0)), ((0.0, 4.0), (10.0, 4.0)),
                ((2.5, 4.0), (2.5, 6.0))],
)
# Трассы: короб на высоте 2,3 м вдоль перегородки y = 4,0 (со стороны помещений), далее по стенам
_T1 = [(7.73, 1.15), (7.6, 1.15), (7.6, 3.88)]          # из шкафа вниз по стене серверной к проходу
_T1_DIR = _T1 + [(7.4, 3.88)]                             # проход в кабинет директора
_T1_LAB = _T1_DIR + [(5.1, 3.88), (4.9, 3.88)]            # проход в лабораторию
B1.sockets = [
    Socket("XS1", "lab", (0.0, 1.0), "W", "PC1", _T1_LAB + [(0.1, 3.88), (0.1, 1.0), (0.0, 1.0)]),
    Socket("XS2", "lab", (0.0, 2.6), "W", "PC2", _T1_LAB + [(0.1, 3.88), (0.1, 2.6), (0.0, 2.6)]),
    Socket("XS3", "lab", (1.0, 4.0), "S", "PC3", _T1_LAB + [(1.0, 3.88), (1.0, 4.0)]),
    Socket("XS4", "lab", (2.4, 4.0), "S", "PC4", _T1_LAB + [(2.4, 3.88), (2.4, 4.0)]),
    Socket("XS5", "lab", (4.75, 4.0), "S", "PR1", _T1_LAB + [(4.75, 3.88), (4.75, 4.0)]),
    Socket("XS6", "lab", (3.0, 2.0), "C", "AP1", _T1_LAB + [(3.0, 3.88), (3.0, 2.0)], ceiling=True),
    Socket("XS7", "lab", (0.0, 3.5), "W", None, _T1_LAB + [(0.1, 3.88), (0.1, 3.5), (0.0, 3.5)]),
    Socket("XS8", "dir", (7.1, 4.0), "S", "PC5", _T1_DIR + [(7.1, 3.88), (7.1, 4.0)]),
    Socket("XS9", "dir", (5.3, 4.0), "S", None, _T1_DIR + [(5.3, 3.88), (5.3, 4.0)]),
]

B2 = Building(
    2, "Здание 2", (12.0, 5.0),
    rooms=[
        Room("lab", "Лаборатория", (0.0, 0.0, 8.0, 5.0), 40.0),
        Room("acc", "Бухгалтерия", (8.0, 0.0, 12.0, 2.5), 10.0),
        Room("srv", "Служебное помещение (серверная)", (10.0, 3.5, 12.0, 5.0), 3.0),
        Room("hall", "Холл", (8.0, 2.5, 12.0, 5.0), 7.0),
    ],
    doors=[
        (8.0, 3.85, 0.9, "v", "left"),   # лаборатория
        (8.5, 2.5, 0.9, "h", "up"),      # бухгалтерия
        (10.6, 3.5, 0.8, "h", "down"),   # серверная
        (8.6, 5.0, 1.0, "h", "down"),    # входная
    ],
    windows=[(1.0, 0.0, 2.4, 0.0), (3.3, 0.0, 4.7, 0.0), (5.6, 0.0, 7.0, 0.0), (1.0, 5.0, 2.4, 5.0),
             (3.3, 5.0, 4.7, 5.0), (5.6, 5.0, 7.0, 5.0), (0.0, 1.8, 0.0, 3.2), (9.4, 0.0, 10.8, 0.0),
             (12.0, 0.6, 12.0, 1.8)],
    entrance=(9.1, 5.0),
    cabinet={"room": "srv", "x": 12.0, "y": 3.85, "w": 0.55, "d": 0.45, "wall": "E", "units": 6,
             "model": "NTSS Lime NTSS-WL6U5545GS-BL"},
    ap=(4.0, 2.5),
    partitions=[((8.0, 0.0), (8.0, 5.0)), ((8.0, 2.5), (12.0, 2.5)), ((10.0, 3.5), (12.0, 3.5)),
                ((10.0, 3.5), (10.0, 5.0))],
)
_T2 = [(11.77, 4.12), (11.88, 4.12), (11.88, 3.62), (10.2, 3.62), (10.2, 2.62)]   # из шкафа в холл
_T2_ACC = _T2 + [(10.2, 2.38)]                     # проход в бухгалтерию
_T2_LAB = _T2 + [(8.12, 2.62), (7.88, 2.62)]       # проход в лабораторию через перегородку x = 8
_T2_LAB_N = _T2_LAB + [(7.88, 0.12)]               # вверх по стене x = 8 к северной стене
_T2_LAB_S = _T2_LAB + [(7.88, 4.88)]               # вниз к южной стене
B2.sockets = [
    Socket("XS10", "lab", (1.5, 0.0), "N", "PC6", _T2_LAB_N + [(1.5, 0.12), (1.5, 0.0)]),
    Socket("XS11", "lab", (3.5, 0.0), "N", "PC7", _T2_LAB_N + [(3.5, 0.12), (3.5, 0.0)]),
    Socket("XS12", "lab", (5.5, 0.0), "N", "PC8", _T2_LAB_N + [(5.5, 0.12), (5.5, 0.0)]),
    Socket("XS13", "lab", (1.5, 5.0), "S", "PC9", _T2_LAB_S + [(1.5, 4.88), (1.5, 5.0)]),
    Socket("XS14", "lab", (3.5, 5.0), "S", "PC10", _T2_LAB_S + [(3.5, 4.88), (3.5, 5.0)]),
    Socket("XS15", "lab", (5.5, 5.0), "S", "PC11", _T2_LAB_S + [(5.5, 4.88), (5.5, 5.0)]),
    Socket("XS16", "lab", (0.0, 2.5), "W", "PR2", _T2_LAB_S + [(0.12, 4.88), (0.12, 2.5), (0.0, 2.5)]),
    Socket("XS17", "lab", (4.0, 2.5), "C", "AP2", _T2_LAB + [(4.0, 2.62), (4.0, 2.5)], ceiling=True, branch=2),
    Socket("XS18", "lab", (7.0, 5.0), "S", None, _T2_LAB_S + [(7.0, 4.88), (7.0, 5.0)]),
    Socket("XS19", "acc", (12.0, 1.2), "E", "PC12", _T2_ACC + [(10.2, 2.38), (11.88, 2.38), (11.88, 1.2), (12.0, 1.2)]),
    Socket("XS20", "acc", (8.0, 1.2), "W", None, _T2_ACC + [(8.12, 2.38), (8.12, 1.2), (8.0, 1.2)]),
]
BUILDINGS = {1: B1, 2: B2}

# номера портов патч-панели
for _b in BUILDINGS.values():
    for _i, _s in enumerate(_b.sockets, start=1):
        _s.panel_port = _i


# --------------------------------------------------------------------------
# Расчёт кабеля
# --------------------------------------------------------------------------
RESERVE_CAB = 1.5     # запас у шкафа, м
RESERVE_SOCKET = 0.3  # запас у розетки, м
TECH_K = 1.1          # технологический коэффициент (изгибы, обходы)
SPOOL = 305.0


def _plen(path):
    return sum(math.dist(path[i], path[i + 1]) for i in range(len(path) - 1))


def line_length(b: Building, s: Socket) -> dict:
    horiz = _plen(s.path)
    rise_cab = DUCT_H - (CAB_BOTTOM_H + 0.3)  # от ввода в шкаф (верх шкафа) до короба
    if s.ceiling:
        drop = CEILING_H - DUCT_H
    else:
        drop = DUCT_H - SOCKET_H
    total = horiz + rise_cab + drop + RESERVE_CAB + RESERVE_SOCKET
    return {"horiz": round(horiz, 2), "vert": round(rise_cab + drop, 2), "total": round(total, 2)}


def cable_calc():
    res = {}
    grand = 0.0
    for num, b in BUILDINGS.items():
        lines = [(s.sid, s.device or "резерв", line_length(b, s)) for s in b.sockets]
        totals = [l[2]["total"] for l in lines]
        lmax, lmin = max(totals), min(totals)
        n = len(lines)
        lavg = (lmax + lmin) / 2 * TECH_K
        L = lavg * n
        exact = sum(totals)
        res[num] = {"lines": lines, "n": n, "lmax": lmax, "lmin": lmin, "lavg": round(lavg, 2),
                    "L": round(L, 1), "exact": round(exact, 1),
                    "per_spool": math.floor(SPOOL / lavg)}
        grand += L
    spools = math.ceil(grand / SPOOL)
    return {"buildings": res, "total": round(grand, 1), "spools": spools,
            "reserve": round(spools * SPOOL - grand, 1)}


# Короб: магистральные трассы 40×25 (горизонталь на 2,3 м), спуски к розеткам и отводы к ТД 16×16
def _union_len(segments):
    """Длина объединения осевых отрезков (перекрывающиеся участки считаются один раз)."""
    lines = {}
    for (ax, ay), (bx, by) in segments:
        if abs(ay - by) < 1e-9:
            lines.setdefault(("h", round(ay, 3)), []).append(tuple(sorted((ax, bx))))
        elif abs(ax - bx) < 1e-9:
            lines.setdefault(("v", round(ax, 3)), []).append(tuple(sorted((ay, by))))
        else:
            raise ValueError("трасса короба должна идти вдоль осей")
    total = 0.0
    for ivs in lines.values():
        ivs.sort()
        cs, ce = ivs[0]
        for s0, e0 in ivs[1:]:
            if s0 <= ce + 1e-9:
                ce = max(ce, e0)
            else:
                total += ce - cs
                cs, ce = s0, e0
        total += ce - cs
    return total


def main_path(s):
    return s.path[:-s.branch]


def branch_path(s):
    return s.path[-(s.branch + 1):]


def duct_calc():
    out = {}
    for num, b in BUILDINGS.items():
        segs = []
        for s in b.sockets:
            pts = main_path(s)
            segs += [(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
        main = _union_len(segs)
        drops = 0.0
        for s in b.sockets:
            if s.ceiling:
                drops += (CEILING_H - DUCT_H) + _plen(branch_path(s))
            else:
                drops += DUCT_H - SOCKET_H
        cab_rise = DUCT_H - (CAB_BOTTOM_H + 0.3)
        out[num] = {"main": round(main + cab_rise, 1), "drops": round(drops, 1),
                    "max_cables": len(b.sockets)}
    return out


CABLE_D = 5.2      # наружный диаметр U/UTP Cat.5e, мм (паспорт ExeGate)
DUCT_MAIN = {"name": "Bylectrica КДК-Д 40×25", "w": 40, "h": 25, "wall": 1.2}
DUCT_DROP = {"name": "Bylectrica КДК 16×16", "w": 16, "h": 16, "wall": 1.0}
FILL_LIMIT = 0.40


def duct_fill(duct, n):
    inner = (duct["w"] - 2 * duct["wall"]) * (duct["h"] - duct["wall"])
    cables = n * math.pi * (CABLE_D / 2) ** 2
    return {"inner": round(inner), "cables": round(cables), "fill": round(cables / inner, 3)}


# --------------------------------------------------------------------------
# Wi-Fi: исходные данные для расчёта покрытия (5 ГГц, худший случай)
# --------------------------------------------------------------------------
WIFI_CALC = {
    1: {"f_mhz": 5180, "ptx_dbm": 18, "g_ap_dbi": 5.0, "g_cl_dbi": 0.0,
        "target": "дальний угол кабинета директора", "point": (7.5, 0.0), "walls": 1, "wall_loss_db": 6,
        "body_margin_db": 3},
    2: {"f_mhz": 5180, "ptx_dbm": 18, "g_ap_dbi": 5.0, "g_cl_dbi": 0.0,
        "target": "дальний угол бухгалтерии", "point": (12.0, 0.0), "walls": 1, "wall_loss_db": 6,
        "body_margin_db": 3},
    "threshold_dbm": -67,
}


def wifi_calc():
    out = {}
    for b in (1, 2):
        p = WIFI_CALC[b]
        ap = BUILDINGS[b].ap
        dh = CEILING_H - 1.2  # точка доступа на потолке, смартфон на высоте 1,2 м
        d = math.sqrt(math.dist(ap, p["point"]) ** 2 + dh ** 2)
        fspl = 20 * math.log10(d) + 20 * math.log10(p["f_mhz"]) - 27.55
        loss = fspl + p["walls"] * p["wall_loss_db"] + p["body_margin_db"]
        prx = p["ptx_dbm"] + p["g_ap_dbi"] + p["g_cl_dbi"] - loss
        out[b] = {"d": round(d, 2), "fspl": round(fspl, 1), "loss": round(loss, 1), "prx": round(prx, 1),
                  "margin": round(prx - WIFI_CALC["threshold_dbm"], 1), **p}
    return out


# --------------------------------------------------------------------------
# Перечень оборудования, изделий и материалов + смета
# --------------------------------------------------------------------------
@dataclass
class Item:
    group: str
    pos: str
    name: str
    qty: float
    unit: str
    price: float           # BYN за единицу
    maker: str             # производитель, страна (графа «Примечание» ПЭ)
    source: str            # магазин / ссылка
    in_pe: bool = True
    note: str = ""


def _cable_spools():
    return cable_calc()["spools"]


def _duct_pcs():
    d = duct_calc()
    main = sum(v["main"] for v in d.values())
    drops = sum(v["drops"] for v in d.values())
    return math.ceil(main * 1.1 / 2), math.ceil(drops * 1.1 / 2), round(main, 1), round(drops, 1)


GROUPS = [
    "Устройства сетевые активные",
    "Оконечное оборудование",
    "Электропитание",
    "Мебель для сетевого оборудования",
    "Кабельная продукция и материалы",
]


def bom() -> list[Item]:
    n_sockets = sum(len(b.sockets) for b in BUILDINGS.values())
    duct_main_pcs, duct_drop_pcs, _, _ = _duct_pcs()
    # патч-корды
    cords_short = (7 + 1 + 1 + 1) + (9 + 1 + 1)    # панель–коммутатор, NAS, RT–SW, провайдер–RT
    cords_ap = 2
    cords_work = 6 + 8
    items = [
        Item(GROUPS[0], "RT1, RT2", f"Маршрутизатор {ROUTER_MODEL}", 2, "шт.", 244.00, "MikroTik, Латвия",
             "shop.by, 100pro.by"),
        Item(GROUPS[0], "SW1, SW2", f"Коммутатор {SWITCH_MODEL}", 2, "шт.", 562.00, "TP-Link, Китай",
             "shop.by, 100pro.by"),
        Item(GROUPS[0], "AP1, AP2", f"Точка доступа {AP_MODEL}", 2, "шт.", 303.40, "TP-Link, Китай",
             "shop.by, vexo.by"),
        Item(GROUPS[1], "PC1…PC12", f"Системный блок {PC_MODEL}", 12, "шт.", 1317.99, "TGPC, Беларусь",
             "catalog.onliner.by"),
        Item(GROUPS[1], "", "Монитор LG 24U411A-B 23,8\"", 12, "шт.", 277.70, "LG, Корея", "catalog.onliner.by"),
        Item(GROUPS[1], "", "Комплект клавиатура и мышь Logitech MK120", 12, "шт.", 68.49, "Logitech, Швейцария",
             "catalog.onliner.by"),
        Item(GROUPS[1], "", "ОС Microsoft Windows 11 Pro OEI (FQC-10547)", 12, "шт.", 150.00, "Microsoft, США",
             "catalog.onliner.by (медиана)", in_pe=False),
        Item(GROUPS[1], "PR1, PR2", f"Принтер цветной лазерный {PRINTER_MODEL}", 2, "шт.", 1370.00,
             "Pantum, Китай", "shop.by"),
        Item(GROUPS[1], "FS1", f"Сетевое хранилище {NAS_MODEL}", 1, "шт.", 757.00, "Synology, Тайвань", "shop.by"),
        Item(GROUPS[1], "", "Жёсткий диск Seagate IronWolf 4 ТБ ST4000VN006", 2, "шт.", 730.18,
             "Seagate, США", "catalog.onliner.by"),
        Item(GROUPS[2], "UPS1", "ИБП CyberPower UT850EG (850 ВА)", 1, "шт.", 232.85, "CyberPower, Тайвань",
             "catalog.onliner.by"),
        Item(GROUPS[2], "UPS2", "ИБП IPPON Back Basic 650 Euro (650 ВА)", 1, "шт.", 152.94, "IPPON, Китай",
             "catalog.onliner.by"),
        Item(GROUPS[2], "", "Блок розеток 19\" ExeGate ServerPro PDU-19H807", 2, "шт.", 67.33, "ExeGate, Россия",
             "catalog.onliner.by"),
        Item(GROUPS[3], "ШТ1", "Шкаф настенный 19\" 9U NTSS Lime NTSS-WL9U5545GS", 1, "шт.", 305.31,
             "NTSS, Россия", "shop.by, gigamarket.by"),
        Item(GROUPS[3], "ШТ2", "Шкаф настенный 19\" 6U NTSS Lime NTSS-WL6U5545GS-BL", 1, "шт.", 293.10,
             "NTSS, Россия", "shop.by, gigamarket.by"),
        Item(GROUPS[3], "", "Полка консольная 19\" 1U", 3, "шт.", 38.00, "—", "opatov.by"),
        Item(GROUPS[3], "", "Органайзер горизонтальный 1U ЦМО ГКО-1-9", 2, "шт.", 45.40, "ЦМО, Россия",
             "catalog.onliner.by"),
        Item(GROUPS[4], "", "Кабель U/UTP Cat.5e 4×2×0,5 медь ExeGate UTP4-C5e-CU-S25-IN-PVC-GY-305, 305 м",
             _cable_spools(), "бухта", 300.00, "ExeGate, Россия", "catalog.onliner.by"),
        Item(GROUPS[4], "X1, X2", "Патч-панель 19\" 1U 24×RJ-45 Cat.5e REXANT", 2, "шт.", 54.38, "REXANT, Россия",
             "deal.by"),
        Item(GROUPS[4], "XS1…XS20", "Розетка RJ-45 накладная Cat.5e Cabeus WS-8P8C-Cat.5e-1", n_sockets, "шт.",
             7.20, "Cabeus, Россия", "catalog.onliner.by"),
        Item(GROUPS[4], "", "Патч-корд U/UTP Cat.5e 0,5 м ITK PC01-C5EU-05M", cords_short + cords_ap, "шт.",
             3.90, "ITK, Россия", "catalog.onliner.by"),
        Item(GROUPS[4], "", "Патч-корд U/UTP Cat.5e 2 м ITK PC01-C5EU-2M", cords_work, "шт.", 3.25, "ITK, Россия",
             "catalog.onliner.by"),
        Item(GROUPS[4], "", "Кабель-канал 40×25 Bylectrica КДК-Д, 2 м", duct_main_pcs, "шт.", 8.00,
             "Светоприбор, Беларусь", "21vek.by"),
        Item(GROUPS[4], "", "Кабель-канал 16×16 Bylectrica КДК, 2 м", duct_drop_pcs, "шт.", 3.00,
             "Светоприбор, Беларусь", "оценка"),
        Item(GROUPS[4], "", "Стяжки, маркировочные бирки, дюбели (комплект на здание)", 2, "компл.", 30.00, "—",
             "catalog.onliner.by"),
    ]
    return items


def bom_totals():
    items = bom()
    by_group = {}
    for it in items:
        by_group.setdefault(it.group, 0.0)
        by_group[it.group] += it.qty * it.price
    total = sum(by_group.values())
    return {k: round(v, 2) for k, v in by_group.items()}, round(total, 2)


# Провайдер (для раздела 2/3): Белтелеком, тарифы с 06.04.2026, без НДС
PROVIDER = {
    "name": "РУП «Белтелеком»",
    "tariff": "«Бизнес-комплект 500» – 500/250 Мбит/с, 299 руб./мес",
    "static_v4": "28,00 руб. единовременно + 4,80 руб./мес за адрес",
    "v6": "IPv6-подсеть /56 юридическим лицам – 5,80 руб./мес",
}


if __name__ == "__main__":
    import json
    print("VLSM:")
    for r in vlsm_rows():
        print(r)
    print("\nКабель:", json.dumps(cable_calc(), ensure_ascii=False, indent=1)[:1500])
    print("\nКороб:", duct_calc(), _duct_pcs())
    print("Заполнение 40x25 (здание 2, макс.):", duct_fill(DUCT_MAIN, len(B2.sockets)))
    print("Wi-Fi:", json.dumps(wifi_calc(), ensure_ascii=False, indent=1))
    g, t = bom_totals()
    print("\nСмета:", g, t)
    for b in (1, 2):
        print(switch_ports(b))
