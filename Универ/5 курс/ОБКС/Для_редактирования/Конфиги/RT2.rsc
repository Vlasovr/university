# ============================================================================
# Маршрутизатор RT2 — MikroTik hEX refresh (E50UG), RouterOS 7.x
# Здание 2 (лаборатория, бухгалтерия, серверная ШТ2)
# Публичные WAN-адреса приведены из документационных диапазонов RFC 5737/3849.
# При вводе в эксплуатацию заменить на адреса провайдера, реальные MAC и ключи.
# ============================================================================

# --- Системное имя и часовой пояс ---
/system identity
set name=RT2
/system clock
set time-zone-name=Europe/Minsk

# --- Физические порты Ethernet (отключение неиспользуемых портов) ---
/interface ethernet
set [ find default-name=ether1 ] comment="WAN Белтелеком 1 GbE"
set [ find default-name=ether2 ] comment="Trunk 802.1Q к SW2 порт 16"
set [ find default-name=ether3 ] disabled=yes comment="Резерв (отключён)"
set [ find default-name=ether4 ] disabled=yes comment="Резерв (отключён)"
set [ find default-name=ether5 ] disabled=yes comment="Резерв (отключён)"

# --- VLAN-интерфейсы (IEEE 802.1Q) на магистральном порту ether2 ---
# VLAN 40 SRV в здании 2 отсутствует: файловый сервер FS1 размещён в здании 1
/interface vlan
add interface=ether2 name=vlan10-pc vlan-id=10 comment="VLAN 10 PC — стационарные ПК"
add interface=ether2 name=vlan20-wifi vlan-id=20 comment="VLAN 20 WIFI — личные смартфоны"
add interface=ether2 name=vlan30-print vlan-id=30 comment="VLAN 30 PRINT — принтер PR2"
add interface=ether2 name=vlan99-mgmt vlan-id=99 comment="VLAN 99 MGMT — управление оборудованием"

# --- GRE-туннель к RT1 (здание 1) поверх IPsec ---
# allow-fast-path=no обязателен для корректного шифрования GRE политикой IPsec
/interface gre
add allow-fast-path=no keepalive=10s,5 local-address=198.51.100.2 mtu=1400 \
    name=gre-nio remote-address=203.0.113.2 \
    comment="Туннель GRE поверх IPsec к RT1 (здание 1)"

# --- Списки интерфейсов для межсетевого экрана и сервисов управления ---
/interface list
add name=WAN
add name=LAN_CLIENTS
add name=LAN_ALL
add name=MGMT
add name=TUNNEL

/interface list member
add interface=ether1 list=WAN
add interface=vlan10-pc list=LAN_CLIENTS
add interface=vlan20-wifi list=LAN_CLIENTS
add interface=vlan10-pc list=LAN_ALL
add interface=vlan20-wifi list=LAN_ALL
add interface=vlan30-print list=LAN_ALL
add interface=vlan99-mgmt list=LAN_ALL
add interface=vlan99-mgmt list=MGMT
add interface=gre-nio list=TUNNEL

# --- Адресация IPv4 (шлюз — первый адрес каждой подсети) ---
/ip address
add address=198.51.100.2/30 interface=ether1 comment="WAN IPv4 (RFC 5737, заменить адресом провайдера)"
add address=10.2.0.33/28 interface=vlan10-pc comment="Шлюз VLAN 10 PC (здание 2)"
add address=10.2.0.1/27 interface=vlan20-wifi comment="Шлюз VLAN 20 WIFI (здание 2)"
add address=10.2.0.57/29 interface=vlan30-print comment="Шлюз VLAN 30 PRINT (здание 2)"
add address=10.2.0.49/29 interface=vlan99-mgmt comment="Шлюз VLAN 99 MGMT (здание 2)"
add address=172.16.0.2/30 interface=gre-nio comment="IPv4-интерфейс туннеля GRE к RT1"

# --- Статическая маршрутизация IPv4 ---
/ip route
add dst-address=0.0.0.0/0 gateway=198.51.100.1 comment="Маршрут по умолчанию к провайдеру"
add dst-address=10.1.0.0/24 gateway=172.16.0.1 comment="Подсети здания 1 через туннель gre-nio"

# --- Глобальные параметры IPv4 и защита от SYN-flood ---
/ip settings
set rp-filter=strict tcp-syncookies=yes

# --- Адресация IPv6 (глобальные префиксы /64 из 2001:db8:2200::/56; в VLAN 99 MGMT IPv6 не назначается) ---
/ipv6 settings
set accept-router-advertisements=no forward=yes

/ipv6 address
add address=2001:db8:ff02::2/64 advertise=no interface=ether1 comment="WAN IPv6 (RFC 3849)"
add address=2001:db8:2200:10::1/64 advertise=yes interface=vlan10-pc comment="Шлюз IPv6 VLAN 10 PC (SLAAC)"
add address=2001:db8:2200:20::1/64 advertise=yes interface=vlan20-wifi comment="Шлюз IPv6 VLAN 20 WIFI (SLAAC)"
add address=2001:db8:2200:30::1/64 advertise=no interface=vlan30-print comment="Шлюз IPv6 VLAN 30 PRINT (статика)"
add address=fd00:4e49:4f::2/64 advertise=no interface=gre-nio comment="ULA IPv6 туннеля GRE к RT1"

# --- Объявления маршрутизатора IPv6 (RA / SLAAC и RDNSS по RFC 8106) ---
/ipv6 nd
set [ find default=yes ] disabled=yes
add advertise-dns=yes dns=2001:db8:2200:10::1 interface=vlan10-pc \
    managed-address-configuration=no other-configuration=no \
    ra-interval=3m20s-10m ra-lifetime=30m comment="RA+SLAAC+DNS для VLAN 10 PC"
add advertise-dns=yes dns=2001:db8:2200:20::1 interface=vlan20-wifi \
    managed-address-configuration=no other-configuration=no \
    ra-interval=3m20s-10m ra-lifetime=30m comment="RA+SLAAC+DNS для VLAN 20 WIFI"
add advertise-dns=no interface=vlan30-print \
    managed-address-configuration=no other-configuration=no \
    ra-lifetime=30m comment="RA шлюза по умолчанию для PR2 (без SLAAC)"

# --- Статическая маршрутизация IPv6 ---
/ipv6 route
add dst-address=::/0 gateway=2001:db8:ff02::1 comment="Маршрут по умолчанию IPv6 к провайдеру"
add dst-address=2001:db8:1100::/56 gateway=fd00:4e49:4f::1 comment="IPv6-подсети здания 1 через gre-nio"

# --- DHCP-серверы: VLAN 10 (только статические привязки) и VLAN 20 (динамический пул) ---
/ip pool
add name=pool-wifi ranges=10.2.0.2-10.2.0.30

/ip dhcp-server
add address-pool=static-only interface=vlan10-pc lease-time=1d name=dhcp-pc \
    comment="Только зарезервированные по MAC адреса ПК"
add address-pool=pool-wifi interface=vlan20-wifi lease-time=4h name=dhcp-wifi \
    comment="Динамическая выдача адресов личным смартфонам"

/ip dhcp-server network
add address=10.2.0.32/28 dns-server=10.2.0.33 gateway=10.2.0.33 ntp-server=10.2.0.33 \
    comment="Сеть VLAN 10 PC (здание 2)"
add address=10.2.0.0/27 dns-server=10.2.0.1 gateway=10.2.0.1 ntp-server=10.2.0.1 \
    comment="Сеть VLAN 20 WIFI (здание 2)"

# Статические лизинги ПК здания 2 (пример MAC-адресов, заменить фактическими при монтаже)
/ip dhcp-server lease
# пример MAC-адреса
add address=10.2.0.34 mac-address=00:E0:4C:02:00:06 server=dhcp-pc comment="PC6 (лаборатория)"
# пример MAC-адреса
add address=10.2.0.35 mac-address=00:E0:4C:02:00:07 server=dhcp-pc comment="PC7 (лаборатория)"
# пример MAC-адреса
add address=10.2.0.36 mac-address=00:E0:4C:02:00:08 server=dhcp-pc comment="PC8 (лаборатория)"
# пример MAC-адреса
add address=10.2.0.37 mac-address=00:E0:4C:02:00:09 server=dhcp-pc comment="PC9 (лаборатория)"
# пример MAC-адреса
add address=10.2.0.38 mac-address=00:E0:4C:02:00:10 server=dhcp-pc comment="PC10 (лаборатория)"
# пример MAC-адреса
add address=10.2.0.39 mac-address=00:E0:4C:02:00:11 server=dhcp-pc comment="PC11 (лаборатория)"
# пример MAC-адреса
add address=10.2.0.40 mac-address=00:E0:4C:02:00:12 server=dhcp-pc comment="PC12 (бухгалтерия)"

# --- Кэширующий DNS-сервер (серверы провайдера) ---
/ip dns
set allow-remote-requests=yes cache-max-ttl=1d servers=93.84.127.254,193.232.248.2

# --- Клиент и локальный сервер NTP (RouterOS 7) ---
/system ntp client
set enabled=yes
/system ntp client servers
add address=0.by.pool.ntp.org comment="Первичный NTP-сервер РБ"
add address=1.by.pool.ntp.org comment="Резервный NTP-сервер РБ"
/system ntp server
set broadcast=no enabled=yes manycast=no multicast=no

# --- IPsec IKEv2 в транспортном режиме для шифрования GRE ---
/ip ipsec profile
add dh-group=modp2048 dpd-interval=30s dpd-maximum-failures=3 \
    enc-algorithm=aes-256 hash-algorithm=sha256 name=prof-nio

# Для AEAD-шифров AES-GCM поле auth-algorithms остаётся пустым
/ip ipsec proposal
add auth-algorithms="" enc-algorithms=aes-256-gcm,aes-128-gcm \
    lifetime=1h name=prop-nio pfs-group=modp2048

/ip ipsec peer
add address=203.0.113.2/32 exchange-mode=ike2 local-address=198.51.100.2 \
    name=peer-rt1 profile=prof-nio

# пример ключа, должен совпадать с ключом на RT1; заменить при вводе в эксплуатацию
/ip ipsec identity
add auth-method=pre-shared-key peer=peer-rt1 secret="NIO-IPsec-PSK-Example-2026!" \
    comment="пример ключа"

/ip ipsec policy
add dst-address=203.0.113.2/32 peer=peer-rt1 proposal=prop-nio \
    protocol=gre src-address=198.51.100.2/32 tunnel=no \
    comment="Транспортный режим IPsec для GRE между RT2 и RT1"

# --- Списки адресов IPv4 для правил межсетевого экрана ---
/ip firewall address-list
add address=10.2.0.32/28 list=LAN_CLIENTS comment="VLAN 10 PC (здание 2)"
add address=10.2.0.0/27 list=LAN_CLIENTS comment="VLAN 20 WIFI (здание 2)"
add address=10.2.0.32/28 list=PC_LOCAL comment="ПК здания 2"
add address=10.1.0.34 list=ADMIN_PC comment="PC1 — рабочее место администратора (здание 1)"
add address=10.2.0.48/29 list=MGMT_NETS comment="VLAN 99 MGMT (здание 2)"
add address=10.2.0.58 list=PRINTERS comment="Принтер PR2 (здание 2)"
add address=10.1.0.66 list=NAS comment="Файловый сервер FS1 (здание 1, через GRE)"
add address=203.0.113.2 list=PEER_WAN comment="WAN-адрес RT1 (здание 1)"

# --- Межсетевой экран IPv4 ---
# FastTrack намеренно отключён: он обходит политики IPsec и счётчики фильтрации,
# а производительность hEX refresh с 25 правилами фильтра (1430 Мбит/с)
# многократно превышает тариф провайдера 500/250 Мбит/с.
/ip firewall filter
# Цепочка input (трафик к самому маршрутизатору RT2)
add action=accept chain=input connection-state=established,related,untracked \
    comment="Разрешить установленные и связанные соединения"
add action=drop chain=input connection-state=invalid \
    comment="Отбросить некорректные пакеты"
add action=accept chain=input limit=5,10:packet protocol=icmp \
    comment="ICMP к маршрутизатору с ограничением скорости"
add action=accept chain=input dst-port=500,4500 in-interface=ether1 \
    protocol=udp src-address-list=PEER_WAN comment="IKEv2 / NAT-T от RT1"
add action=accept chain=input in-interface=ether1 protocol=ipsec-esp \
    src-address-list=PEER_WAN comment="IPsec ESP от RT1"
add action=accept chain=input in-interface=ether1 ipsec-policy=in,ipsec \
    protocol=gre src-address-list=PEER_WAN comment="GRE от RT1 строго внутри IPsec"
add action=accept chain=input dst-port=53 in-interface-list=LAN_CLIENTS \
    protocol=udp comment="DNS (UDP) для VLAN 10 и 20"
add action=accept chain=input dst-port=53 in-interface-list=LAN_CLIENTS \
    protocol=tcp comment="DNS (TCP) для VLAN 10 и 20"
add action=accept chain=input dst-port=123 in-interface-list=LAN_ALL \
    protocol=udp comment="NTP для всех внутренних VLAN"
add action=accept chain=input dst-port=67 in-interface-list=LAN_CLIENTS \
    protocol=udp comment="DHCP-запросы из VLAN 10 и 20"
add action=accept chain=input dst-port=22,8291 in-interface=gre-nio \
    protocol=tcp src-address-list=ADMIN_PC comment="SSH и WinBox с PC1 через туннель GRE"
add action=accept chain=input dst-port=22,8291 in-interface=vlan99-mgmt \
    protocol=tcp comment="SSH и WinBox из локального VLAN 99 MGMT"
add action=drop chain=input comment="Отбросить весь остальной входящий трафик"

# Цепочка forward (транзитный трафик)
add action=accept chain=forward connection-state=established,related,untracked \
    comment="Разрешить установленные и связанные транзитные соединения"
add action=drop chain=forward connection-state=invalid \
    comment="Отбросить некорректные транзитные пакеты"
add action=drop chain=forward connection-limit=60,32 connection-state=new \
    in-interface-list=LAN_CLIENTS protocol=tcp tcp-flags=syn \
    comment="Защита от DoS: не более 60 одновременных TCP-соединений с узла LAN"
add action=drop chain=forward connection-state=new in-interface=ether1 \
    comment="Запретить любые новые входящие транзитные соединения со стороны WAN"
add action=accept chain=forward dst-port=80 in-interface-list=LAN_CLIENTS \
    out-interface=ether1 protocol=tcp \
    comment="Выход ПК и смартфонов в Internet строго по HTTP (TCP/80)"
add action=accept chain=forward dst-address-list=NAS dst-port=445 \
    in-interface=vlan10-pc out-interface=gre-nio protocol=tcp \
    src-address-list=PC_LOCAL comment="Доступ ПК здания 2 к FS1 по SMB через GRE"
add action=accept chain=forward dst-address-list=PRINTERS dst-port=9100,631,515 \
    in-interface=vlan10-pc out-interface=vlan30-print protocol=tcp \
    src-address-list=PC_LOCAL comment="Печать с ПК здания 2 на принтер PR2"
add action=accept chain=forward dst-address-list=MGMT_NETS dst-port=22,443 \
    in-interface=gre-nio out-interface=vlan99-mgmt protocol=tcp \
    src-address-list=ADMIN_PC comment="Управление SW2 и AP2 (SSH/HTTPS) с PC1 через GRE"
add action=accept chain=forward dst-address-list=MGMT_NETS dst-port=161 \
    in-interface=gre-nio out-interface=vlan99-mgmt protocol=udp \
    src-address-list=ADMIN_PC comment="Мониторинг SW2 (SNMP) с PC1 через GRE"
add action=accept chain=forward dst-address-list=MGMT_NETS in-interface=gre-nio \
    limit=5,10:packet out-interface=vlan99-mgmt protocol=icmp \
    src-address-list=ADMIN_PC comment="Диагностика ICMP с PC1 в сеть MGMT здания 2"
add action=drop chain=forward comment="Отбросить весь остальной транзитный трафик"

# --- Трансляция адресов IPv4 (SRC-NAT строго на WAN ether1, трафик в GRE не транслируется) ---
/ip firewall nat
add action=src-nat chain=srcnat ipsec-policy=out,none out-interface=ether1 \
    src-address=10.2.0.0/24 to-addresses=198.51.100.2 \
    comment="SRC-NAT подсетей здания 2 на статический WAN-адрес"

# --- Списки адресов IPv6 для межсетевого экрана ---
/ipv6 firewall address-list
add address=2001:db8:2200:10::/64 list=LAN_CLIENTS_V6 comment="VLAN 10 PC (здание 2)"
add address=2001:db8:2200:20::/64 list=LAN_CLIENTS_V6 comment="VLAN 20 WIFI (здание 2)"
add address=2001:db8:2200:10::/64 list=PC_LOCAL_V6 comment="ПК здания 2"
add address=2001:db8:2200:30::10/128 list=PRINTERS_V6 comment="Принтер PR2 (здание 2)"
add address=2001:db8:1100:40::10/128 list=NAS_V6 comment="Файловый сервер FS1 (здание 1)"

# --- Межсетевой экран IPv6 (политика идентична IPv4; NAT не применяется) ---
/ipv6 firewall filter
# Цепочка input (ICMPv6 по RFC 4890 и служебные протоколы LAN)
add action=accept chain=input connection-state=established,related,untracked \
    comment="Разрешить установленные и связанные соединения IPv6"
add action=drop chain=input connection-state=invalid \
    comment="Отбросить некорректные пакеты IPv6"
add action=accept chain=input icmp-options=1:0-255 protocol=icmpv6 \
    comment="RFC 4890: ICMPv6 Destination Unreachable"
add action=accept chain=input icmp-options=2:0-255 protocol=icmpv6 \
    comment="RFC 4890: ICMPv6 Packet Too Big (PMTUD)"
add action=accept chain=input icmp-options=3:0-255 protocol=icmpv6 \
    comment="RFC 4890: ICMPv6 Time Exceeded"
add action=accept chain=input icmp-options=4:0-255 protocol=icmpv6 \
    comment="RFC 4890: ICMPv6 Parameter Problem"
add action=accept chain=input icmp-options=128:0-255 limit=5,10:packet protocol=icmpv6 \
    comment="RFC 4890: ICMPv6 Echo Request с ограничением скорости"
add action=accept chain=input icmp-options=129:0-255 limit=5,10:packet protocol=icmpv6 \
    comment="RFC 4890: ICMPv6 Echo Reply с ограничением скорости"
add action=accept chain=input hop-limit=equal:255 icmp-options=133:0-255 protocol=icmpv6 \
    comment="RFC 4890: Router Solicitation (NDP)"
add action=accept chain=input hop-limit=equal:255 icmp-options=134:0-255 protocol=icmpv6 \
    comment="RFC 4890: Router Advertisement (NDP)"
add action=accept chain=input hop-limit=equal:255 icmp-options=135:0-255 protocol=icmpv6 \
    comment="RFC 4890: Neighbor Solicitation (NDP)"
add action=accept chain=input hop-limit=equal:255 icmp-options=136:0-255 protocol=icmpv6 \
    comment="RFC 4890: Neighbor Advertisement (NDP)"
add action=accept chain=input limit=20,40:packet protocol=icmpv6 src-address=fe80::/10 \
    comment="Служебный ICMPv6 link-local (DAD, MLD)"
add action=accept chain=input dst-port=53 in-interface-list=LAN_CLIENTS \
    protocol=udp comment="DNS (UDP) по IPv6 из VLAN 10 и 20"
add action=accept chain=input dst-port=53 in-interface-list=LAN_CLIENTS \
    protocol=tcp comment="DNS (TCP) по IPv6 из VLAN 10 и 20"
add action=accept chain=input dst-port=123 in-interface-list=LAN_ALL \
    protocol=udp comment="NTP по IPv6 для внутренних VLAN"
add action=drop chain=input comment="Отбросить весь остальной входящий трафик IPv6"

# Цепочка forward (транзитный трафик IPv6)
add action=accept chain=forward connection-state=established,related,untracked \
    comment="Разрешить установленные и связанные транзитные соединения IPv6"
add action=drop chain=forward connection-state=invalid \
    comment="Отбросить некорректные транзитные пакеты IPv6"
add action=accept chain=forward icmp-options=1:0-255 protocol=icmpv6 \
    comment="RFC 4890: транзитный Destination Unreachable"
add action=accept chain=forward icmp-options=2:0-255 protocol=icmpv6 \
    comment="RFC 4890: транзитный Packet Too Big (критично для MTU 1400 в GRE)"
add action=accept chain=forward icmp-options=3:0-255 protocol=icmpv6 \
    comment="RFC 4890: транзитный Time Exceeded"
add action=accept chain=forward icmp-options=4:0-255 protocol=icmpv6 \
    comment="RFC 4890: транзитный Parameter Problem"
add action=drop chain=forward connection-limit=60,128 connection-state=new \
    in-interface-list=LAN_CLIENTS protocol=tcp tcp-flags=syn \
    comment="Защита от DoS: не более 60 одновременных TCP-соединений IPv6 с узла"
add action=drop chain=forward connection-state=new in-interface=ether1 \
    comment="Запретить новые входящие соединения IPv6 из Internet"
add action=accept chain=forward dst-port=80 in-interface-list=LAN_CLIENTS \
    out-interface=ether1 protocol=tcp \
    comment="Выход ПК и смартфонов в Internet по IPv6 строго по HTTP (TCP/80)"
add action=accept chain=forward dst-address-list=NAS_V6 dst-port=445 \
    in-interface=vlan10-pc out-interface=gre-nio protocol=tcp \
    src-address-list=PC_LOCAL_V6 comment="Доступ ПК здания 2 к FS1 по SMB через GRE (IPv6)"
add action=accept chain=forward dst-address-list=PRINTERS_V6 dst-port=9100,631,515 \
    in-interface=vlan10-pc out-interface=vlan30-print protocol=tcp \
    src-address-list=PC_LOCAL_V6 comment="Печать с ПК здания 2 на PR2 (IPv6)"
add action=drop chain=forward comment="Отбросить весь остальной транзитный трафик IPv6"

# --- Ограничение служб управления и усиление безопасности маршрутизатора ---
/ip service
set telnet disabled=yes
set ftp disabled=yes
set www disabled=yes
set www-ssl disabled=yes
set api disabled=yes
set api-ssl disabled=yes
set ssh address=10.1.0.34/32,10.2.0.48/29
set winbox address=10.1.0.34/32,10.2.0.48/29

/tool mac-server
set allowed-interface-list=MGMT
/tool mac-server mac-winbox
set allowed-interface-list=MGMT
/tool mac-server ping
set enabled=no

/ip neighbor discovery-settings
set discover-interface-list=MGMT

# Учётная запись администратора (пример пароля, заменить при вводе в эксплуатацию)
/user
add group=full name=netadmin password="ChangeMe-NetAdmin-2026!" \
    comment="пример пароля"
disable [ find name=admin ]
