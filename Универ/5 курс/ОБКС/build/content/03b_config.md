## Схема адресации

Логическая структура сети построена по принципу «одна виртуальная сеть – одна подсеть IPv4 и один префикс IPv6 /64» (IEEE 802.1Q [@ieee8021q]). Рабочие компьютеры вынесены в VLAN 10, личные смартфоны – в VLAN 20, принтеры – в VLAN 30, файловый сервер первого здания – в VLAN 40, управление оборудованием – в VLAN 99. Маршрутизация между сегментами выполняется на RT1 и RT2 по схеме «маршрутизатор на палочке» через магистральный порт ether2, поэтому весь межсегментный трафик проходит межсетевой экран (таблица {tab:vlan_table}, рисунок {fig:s3_vlan_roas}).

::gen vlan_table

Рисунок[s3_vlan_roas]: Схема логической сегментации VLAN и межвлановой маршрутизации | images/fig_3_2_vlan_roas.png

Внутренние подсети IPv4 выделены из частного блока 10.0.0.0/8 [@rfc1918; @rfc791]: 10.1.0.0/24 для первого здания и 10.2.0.0/24 для второго. Второй октет сразу указывает на здание, адреса не пересекаются, а трафик к соседней площадке описывается одним маршрутом /24. Длина маски p при разбиении методом VLSM с 50-процентным запасом выбирается из условия ({eq:s3_hosts}):

Формула[s3_hosts]: N_{\text{макс}} = 2^{32 - p} - 2 \ge N_{\text{треб}}
где N_макс – число доступных адресов узлов при маске длины p; N_треб – требуемое число адресов с учётом запаса 50 % и шлюза.

Для VLAN 20 (11 смартфонов) нужно N_треб = ⌈11 · 1,5⌉ + 1 = 18 адресов – назначена маска /27 (30 адресов). Для VLAN 10 (5 и 7 ПК) требуется 9 и 12 адресов – оба здания унифицированы маской /28 (14 адресов). Для сетей VLAN 99 (2 узла, нужно 4 адреса), VLAN 30 и VLAN 40 (по 1 узлу, нужно 3 адреса) выбрана маска /29 (6 адресов). Первым адресом каждой подсети назначен шлюз маршрутизатора; более 70 % исходных блоков (10.1.0.72–255 и 10.2.0.64–255) остаётся в резерве (таблица {tab:vlsm_table}, рисунок {fig:s3_vlsm_map}).

::gen vlsm_table

Рисунок[s3_vlsm_map]: Карта распределения подсетей IPv4 методом VLSM | images/fig_3_1_vlsm_map.png

В протоколе IPv6 [@rfc8200] провайдер выделяет каждому зданию публичный блок /56 (256 подсетей /64). По правилам адресации и автоконфигурации SLAAC [@rfc4291; @rfc4862] каждая рабочая сеть получает префикс /64, где четвёртая группа совпадает с номером VLAN (:10::/64…:40::/64), а шлюзом служит ::1/64. ПК и смартфоны настраиваются автоматически по объявлениям маршрутизатора [@rfc4861] с передачей адреса DNS через расширение RDNSS [@rfc8106]; принтерам и серверу заданы статические адреса ::10. NAT в IPv6 не применяется. В сети управления VLAN 99 глобальный IPv6 намеренно не назначается, чтобы исключить доступ к панелям управления извне и привязать администрирование к статическому IPv4-адресу PC1 (10.1.0.34; таблица {tab:ipv6_table}).

::gen ipv6_table

Вместо коммерческих адресов оператора в проекте применены зарезервированные документационные диапазоны: 203.0.113.2/30 (RT1) и 198.51.100.2/30 (RT2) для IPv4 [@rfc5737]; 2001:db8:ff01::2/64 с блоком 2001:db8:1100::/56 и 2001:db8:ff02::2/64 с блоком 2001:db8:2200::/56 для IPv6 [@rfc3849]. Туннель gre-nio использует частные адреса 172.16.0.1/30 и 172.16.0.2/30, а также локальные уникальные адреса fd00:4e49:4f::/64 [@rfc4193]. Клиентам IPv4 выдаёт сервер DHCP маршрутизатора [@rfc2131]: для VLAN 10 строго по MAC-адресам (режим static-only, аренда 1 сутки), для VLAN 20 – из пулов 10.1.0.2–30 и 10.2.0.2–30 (4 часа). Адресация узлов и распределение портов приведены в таблицах {tab:hosts_table}–{tab:switch_ports_2}.

::gen hosts_table

::gen router_ports

::gen switch_ports_1

::gen switch_ports_2

## Политика безопасности

Защита персональных данных строится по принципу «запрещено всё, что не разрешено явно» (default deny) с симметричными правилами для IPv4 и IPv6 (таблица {tab:s3_fw_policy}).

Таблица[s3_fw_policy]: Политика фильтрации трафика на маршрутизаторах RT1 и RT2
| Источник | Назначение | Протокол и порт | Версия IP | Действие | Назначение правила |
|---|---|---|---|---|---|
| Любой узел | Любой (установленные сессии) | Любой | IPv4, IPv6 | Разрешить | Обратный трафик открытых сеансов |
| Любой узел | Любой (некорректные пакеты) | Любой | IPv4, IPv6 | Отбросить | Отсев повреждённых пакетов |
| Внешний порт RT2 / RT1 | Внешний порт RT1 / RT2 | UDP 500, 4500; ESP; GRE | IPv4 | Разрешить | Согласование IKEv2 и туннель IPsec |
| VLAN 10 и VLAN 20 | RT1 / RT2 (входящие) | UDP/TCP 53; UDP 67 | IPv4, IPv6 | Разрешить | Локальные DNS и DHCP |
| Все внутренние VLAN | RT1 / RT2 (входящие) | UDP 123 | IPv4, IPv6 | Разрешить | Синхронизация времени NTP |
| Все интерфейсы | Маршрутизатор и транзит | ICMP и служебный ICMPv6 | IPv4, IPv6 | Разрешить | Поиск соседей и подбор MTU 1 400 |
| VLAN 10 и VLAN 20 | Внешний порт (ether1) | TCP 80 | IPv4, IPv6 | Разрешить | Выход в Интернет только по HTTP |
| VLAN 10 обоих зданий | FS1 (10.1.0.66 и ::10) | TCP 445 | IPv4, IPv6 | Разрешить | Доступ к файлам по SMB 3 |
| VLAN 10 своего здания | PR1 или PR2 своего здания | TCP 9100, 631, 515 | IPv4, IPv6 | Разрешить | Локальная сетевая печать |
| PC1 (10.1.0.34) | VLAN 99 обоих зданий | TCP 22, 443, 8291; UDP 161 | IPv4 | Разрешить | Управление RT, SW и AP |
| PC1 (10.1.0.34) | FS1 (10.1.0.66) | TCP 5000, 5001; ICMP | IPv4 | Разрешить | Панель DSM только с PC1 |
| VLAN 10 и VLAN 20 | Любой (более 60 SYN на узел) | TCP (флаг SYN) | IPv4, IPv6 | Отбросить | Защита от флуда соединений |
| Остальной трафик | Любой узел | Любой | IPv4, IPv6 | Отбросить | Запрет HTTPS и изоляция VLAN 20 |

Требование «только HTTP» [@rfc9110] реализовано буквально: из VLAN 10 и 20 на внешний порт ether1 открыт только TCP/80 (IPv4 и IPv6), а запросы DNS обслуживает локальный сервер маршрутизатора (исключаются DNS-туннели и DoH). Следствие такого режима – недоступность HTTPS (TCP/443), QUIC и сетевых обновлений операционных систем, драйверов и антивирусных баз. Обновления устанавливаются из автономных пакетов через служебную папку на FS1 либо (по решению руководства) по точечному исключению TCP/443 на серверы обновлений.

Дополнительная защита действует на каждом уровне сети. На маршрутизаторах включены tcp-syncookies, строгая проверка обратного маршрута (rp-filter=strict), лимит ICMP (5 пак./с) и ограничение до 60 новых TCP-соединений на узел. На коммутаторах работают подавление сетевых штормов (5 % на портах ПК, 10 % на ТД), RSTP с BPDU Guard, ограничение MAC-адресов (1 на порт доступа, 32 на ТД) и отключение свободных портов. Точки доступа используют WPA2/WPA3 и изоляцию клиентов. Незашифрованные службы (Telnet, HTTP, FTP, API) и учётные записи admin отключены; администрирование ведётся с PC1 по SSHv2, WinBox, HTTPS и SNMPv3, шкафы запираются. На сервере FS1 закрыты гостевой вход, SMB 1, QuickConnect и UPnP, включены шифрование SMB 3, квоты, снимки Btrfs и еженедельное копирование на USB-диск. Схемы фильтрации и инкапсуляции приведены на рисунках {fig:s3_firewall} и {fig:s3_gre_ipsec}.

Рисунок[s3_firewall]: Схема политики межсетевого экрана (контроль состояния соединений IPv4 и IPv6) | images/fig_3_4_firewall.png

Рисунок[s3_gre_ipsec]: Инкапсуляция пакета в туннеле GRE поверх IPsec и расчёт MTU | images/fig_3_3_gre_ipsec.png

## Конфигурирование оборудования

Далее приведена пошаговая настройка сетевых устройств с пояснением ключевых команд. Для удобства чтения длинные команды перенесены символом `\`. Полные файлы конфигураций RT1, RT2, SW1 и SW2 (1 145 строк) вынесены в приложение {app:CFG} (отдельный документ ГУИР.400201.004 Д2).

### Маршрутизатор RT1

Настройка MikroTik hEX refresh в RouterOS 7 [@ros7_firewall; @ros7_ipsec; @ros7_nd; @ros7_ntp] выполняется за семь шагов.

1. Задание имени устройства, часового пояса и отключение свободных портов ether3–ether5:

```code
# Имя маршрутизатора, время и отключение резервных портов
/system identity set name=RT1
/system clock set time-zone-name=Europe/Minsk
/interface ethernet
set [ find default-name=ether1 ] comment="WAN 1 GbE"
set [ find default-name=ether2 ] comment="Trunk SW1 G16"
set [ find default-name=ether3 ] disabled=yes
set [ find default-name=ether4 ] disabled=yes
set [ find default-name=ether5 ] disabled=yes
```

2. Создание интерфейсов виртуальных сетей на магистральном порту ether2 (далее они группируются в списки WAN, LAN_CLIENTS, LAN_ALL и MGMT):

```code
# VLAN-интерфейсы 802.1Q на магистральном порту ether2
/interface vlan
add interface=ether2 name=vlan10-pc vlan-id=10
add interface=ether2 name=vlan20-wifi vlan-id=20
add interface=ether2 name=vlan30-print vlan-id=30
add interface=ether2 name=vlan40-srv vlan-id=40
add interface=ether2 name=vlan99-mgmt vlan-id=99
```

3. Создание туннеля GRE ко второму зданию [@rfc2784]. Флаг allow-fast-path=no обязателен, чтобы трафик шифровался политикой IPsec; MTU 1 400 байт учитывает заголовки IP (20 Б), GRE (4 Б) и ESP/AES-GCM (до 58 Б) [@rfc4303]:

```code
# Туннельный интерфейс GRE к RT2
/interface gre
add allow-fast-path=no keepalive=10s,5 mtu=1400 \
    local-address=203.0.113.2 \
    remote-address=198.51.100.2 name=gre-nio
```

4. Назначение адресов IPv4 и IPv6, статических маршрутов и автонастройки SLAAC с RDNSS (в VLAN 99 глобальный адрес IPv6 не задаётся):

```code
# Адреса и маршруты IPv4 (шлюз - первый адрес подсети)
/ip address
add address=203.0.113.2/30 interface=ether1
add address=10.1.0.33/28 interface=vlan10-pc
add address=10.1.0.1/27 interface=vlan20-wifi
add address=10.1.0.57/29 interface=vlan30-print
add address=10.1.0.65/29 interface=vlan40-srv
add address=10.1.0.49/29 interface=vlan99-mgmt
add address=172.16.0.1/30 interface=gre-nio
/ip route
add dst-address=0.0.0.0/0 gateway=203.0.113.1
add dst-address=10.2.0.0/24 gateway=172.16.0.2
/ip settings set rp-filter=strict tcp-syncookies=yes

# Адреса IPv6, объявления SLAAC+RDNSS и маршруты
/ipv6 settings
set accept-router-advertisements=no forward=yes
/ipv6 address
add address=2001:db8:ff01::2/64 advertise=no \
    interface=ether1
add address=2001:db8:1100:10::1/64 advertise=yes \
    interface=vlan10-pc
add address=2001:db8:1100:20::1/64 advertise=yes \
    interface=vlan20-wifi
add address=fd00:4e49:4f::1/64 advertise=no \
    interface=gre-nio
/ipv6 nd
set [ find default=yes ] disabled=yes
add advertise-dns=yes dns=2001:db8:1100:10::1 \
    interface=vlan10-pc ra-lifetime=30m
add advertise-dns=yes dns=2001:db8:1100:20::1 \
    interface=vlan20-wifi ra-lifetime=30m
/ipv6 route
add dst-address=::/0 gateway=2001:db8:ff01::1
add dst-address=2001:db8:2200::/56 gateway=fd00:4e49:4f::2
```

5. Настройка серверов DHCP (для ПК – static-only по MAC, показан пример PC1; для Wi-Fi – динамический пул), локального DNS и службы NTP [@rfc5905]:

```code
# DHCP, статическая привязка PC1, DNS и сервер NTP
/ip pool add name=pool-wifi ranges=10.1.0.2-10.1.0.30
/ip dhcp-server
add address-pool=static-only interface=vlan10-pc \
    lease-time=1d name=dhcp-pc
add address-pool=pool-wifi interface=vlan20-wifi \
    lease-time=4h name=dhcp-wifi
/ip dhcp-server lease
add address=10.1.0.34 mac-address=00:E0:4C:01:00:01 \
    server=dhcp-pc comment="PC1 admin"
/ip dns set allow-remote-requests=yes \
    servers=93.84.127.254,193.232.248.2
/system ntp client set enabled=yes
/system ntp client servers add address=0.by.pool.ntp.org
/system ntp server set enabled=yes
```

6. Шифрование туннеля GRE по протоколу IPsec IKEv2 [@rfc7296] в транспортном режиме (для AEAD-шифра AES-GCM поле auth-algorithms остаётся пустым):

```code
# Профиль IKEv2, предложение AES-GCM и политика для GRE
/ip ipsec profile
add dh-group=modp2048 enc-algorithm=aes-256 \
    hash-algorithm=sha256 name=prof-nio
/ip ipsec proposal
add auth-algorithms="" lifetime=1h name=prop-nio \
    enc-algorithms=aes-256-gcm,aes-128-gcm \
    pfs-group=modp2048
/ip ipsec peer
add address=198.51.100.2/32 exchange-mode=ike2 \
    local-address=203.0.113.2 name=peer-rt2 \
    profile=prof-nio
/ip ipsec policy
add dst-address=198.51.100.2/32 peer=peer-rt2 \
    proposal=prop-nio protocol=gre \
    src-address=203.0.113.2/32 tunnel=no
```

7. Правила межсетевого экрана, NAT и ограничение служб управления. FastTrack отключён (он обходит IPsec; без него hEX refresh пропускает 1 430,3 Мбит/с с 25 правилами [@mikrotik_hex_refresh]). В NAT указано ipsec-policy=out,none, чтобы не транслировать трафик туннеля; в IPv6 разрешены обязательные служебные сообщения ICMPv6 [@rfc4890]:

```code
# Транзитный фильтр IPv4 и трансляция NAT
/ip firewall filter
add action=accept chain=forward \
    connection-state=established,related,untracked
add action=drop chain=forward connection-limit=60,32 \
    connection-state=new in-interface-list=LAN_CLIENTS \
    protocol=tcp tcp-flags=syn
add action=accept chain=forward dst-port=80 protocol=tcp \
    in-interface-list=LAN_CLIENTS out-interface=ether1
add action=accept chain=forward dst-address-list=NAS \
    dst-port=445 out-interface=vlan40-srv protocol=tcp
add action=drop chain=forward
/ip firewall nat
add action=src-nat chain=srcnat ipsec-policy=out,none \
    out-interface=ether1 src-address=10.1.0.0/24 \
    to-addresses=203.0.113.2

# Фильтр IPv6 (без NAT) и отключение лишних служб
/ipv6 firewall filter
add action=accept chain=forward icmp-options=2:0-255 \
    protocol=icmpv6
add action=accept chain=forward dst-port=80 protocol=tcp \
    in-interface-list=LAN_CLIENTS out-interface=ether1
add action=drop chain=forward
/ip service
set telnet,ftp,www,www-ssl,api,api-ssl disabled=yes
set ssh,winbox address=10.1.0.34/32,10.1.0.48/29
```

Завершается настройка созданием учётной записи netadmin с полными правами и отключением стандартного пользователя admin (см. RT1.rsc в Д2).

### Маршрутизатор RT2

Конфигурация RT2 (файл RT2.rsc в Д2) повторяет RT1 с пятью отличиями: на ether2 созданы 4 VLAN (без VLAN 40); внешние адреса равны 198.51.100.2/30 и 2001:db8:ff02::2/64, локальные сети – из 10.2.0.0/24 и 2001:db8:2200::/56; туннель gre-nio и маршруты зеркальны; в dhcp-pc внесены 7 привязок PC6–PC12 (10.2.0.34–40); доступ к FS1 уходит в gre-nio, а управление с PC1 (10.1.0.34) принимается из туннеля:

```code
# Зеркальный туннель, маршруты и ключевые правила RT2
/interface gre
add allow-fast-path=no keepalive=10s,5 mtu=1400 \
    local-address=198.51.100.2 \
    remote-address=203.0.113.2 name=gre-nio
/ip route
add dst-address=0.0.0.0/0 gateway=198.51.100.1
add dst-address=10.1.0.0/24 gateway=172.16.0.1
/ipv6 route
add dst-address=2001:db8:1100::/56 gateway=fd00:4e49:4f::1
/ip firewall filter
add action=accept chain=forward dst-address-list=NAS \
    dst-port=445 in-interface=vlan10-pc \
    out-interface=gre-nio protocol=tcp
add action=accept chain=forward dst-port=22,443 \
    dst-address-list=MGMT_NETS in-interface=gre-nio \
    out-interface=vlan99-mgmt protocol=tcp \
    src-address-list=ADMIN_PC
```

### Коммутаторы SW1 и SW2

Настройка TP-Link TL-SG2016P выполняется в командной строке JetStream CLI [@tplink_jetstream_cli] на примере SW1 в четыре шага (полные файлы SW1.cfg и SW2.cfg – в Д2).

1. Базовые параметры, отключение Telnet/HTTP, включение SSHv2, HTTPS и RSTP:

```code
! Имя, NTP от RT1, защищенное управление и RSTP
enable
configure
hostname SW1
system-time ntp UTC+03:00 10.1.0.49 12
user name netadmin privilege admin secret 0 \
    ChangeMe-Switch-2026!
no user name admin
telnet disable
no ip http server
ip http secure-server
ip ssh server
ip ssh version v2
spanning-tree
spanning-tree mode rstp
```

2. Создание виртуальных сетей и перенос управления в VLAN 99 (интерфейс VLAN 1 отключается):

```code
! Создание VLAN 10, 20, 30, 40, 99 и адрес управления
vlan 10,20,30,40,99
interface vlan 99
 ip address 10.1.0.50 255.255.255.248
exit
interface vlan 1
 no ip address
exit
ip route 0.0.0.0 0.0.0.0 10.1.0.49 1
```

3. Настройка порта 1 точки доступа AP1 (PoE+, VLAN 99 без тега, VLAN 20 с тегом, лимит 32 MAC) и типового порта доступа PC1 (порт 2, без PoE, лимит 1 MAC, подавление штормов 5 %):

```code
! Порт 1: точка доступа AP1 (XS6), PoE+
interface gigabitEthernet 1/0/1
 switchport mode general
 switchport general allowed vlan 99 untagged
 switchport general allowed vlan 20 tagged
 switchport pvid 99
 power inline supply enable
 power inline priority high
 mac address-table max-mac-count max-number 32 \
     status drop mode dynamic
 spanning-tree bpduguard
exit

! Порт 2: рабочая станция PC1 (аналогично порты 3-8)
interface gigabitEthernet 1/0/2
 switchport mode general
 switchport general allowed vlan 10 untagged
 switchport pvid 10
 power inline supply disable
 mac address-table max-mac-count max-number 1 \
     status drop mode dynamic
 spanning-tree portfast enable
 spanning-tree bpduguard
 storm-control broadcast rate 5
exit
```

4. Отключение резервных портов 9–15, настройка магистрального порта 16 к маршрутизатору и сохранение конфигурации:

```code
! Отключение резерва и магистраль 802.1Q к RT1
interface range gigabitEthernet 1/0/9-15
 shutdown
exit
interface gigabitEthernet 1/0/16
 switchport mode general
 switchport general allowed vlan 10,20,30,40,99 tagged
exit
end
copy running-config startup-config
```

На SW2 адрес управления равен 10.2.0.50/29 (шлюз 10.2.0.49), VLAN 40 не создаётся, порты G2–G8 отданы PC6–PC12, G9 – принтеру PR2, G10–G15 отключены, а порт G16 тегирует сети VLAN 10, 20, 30 и 99.

### Точки доступа AP1 и AP2

Точки доступа TP-Link EAP613 настраиваются автономно через HTTPS [@tplink_eap613_ug] с включённой опцией Layer-3 Accessibility (для управления с PC1 через маршрутизатор). Так как здания разнесены на 5 км, на обеих точках заданы одинаковые каналы 1 (2,4 ГГц) и 36 (5 ГГц). Параметры сведены в таблицу {tab:s3_ap_cfg}.

Таблица[s3_ap_cfg]: Параметры настройки точек доступа AP1 и AP2
| Параметр | AP1 (здание 1) | AP2 (здание 2) |
|---|---|---|
| Режим управления | Автономный, HTTPS (доступ L3) | Автономный, HTTPS (доступ L3) |
| Адрес IPv4 (VLAN 99, без тега) | 10.1.0.51/29 (шлюз 10.1.0.49) | 10.2.0.51/29 (шлюз 10.2.0.49) |
| Электропитание | PoE+ 802.3at от SW1 (порт G1) | PoE+ 802.3at от SW2 (порт G1) |
| Имя сети и VLAN клиентов | NIO-Staff, тег VLAN 20 | NIO-Staff, тег VLAN 20 |
| Защита беспроводной сети | WPA2/WPA3, изоляция клиентов | WPA2/WPA3, изоляция клиентов |
| Каналы и ширина полосы | 2,4 ГГц: кан. 1 (20 МГц); 5 ГГц: кан. 36 (40 МГц) | 2,4 ГГц: кан. 1 (20 МГц); 5 ГГц: кан. 36 (40 МГц) |
| Мощность и усиление (ЭИИМ) | 18 дБм + 5 дБи = 23 дБм | 18 дБм + 5 дБи = 23 дБм |
| Синхронизация времени NTP | 10.1.0.49 (RT1, UTC+03:00) | 10.2.0.49 (RT2, UTC+03:00) |

### Файловый сервер FS1

Хранилище Synology DS223j под управлением DSM 7.2+ [@synology_dsm_doc] разворачивается в массиве RAID 1 с файловой системой Btrfs. Встроенный межсетевой экран дублирует правила RT1: SMB 3 принимается только из VLAN 10 обоих зданий, порты 5000 и 5001 открыты только для PC1 (таблица {tab:s3_nas_cfg}).

Таблица[s3_nas_cfg]: Параметры настройки файлового сервера FS1
| Параметр | Настроенное значение |
|---|---|
| Дисковый массив и ФС | RAID 1 (2 × 4 ТБ, около 3,6 ТиБ), Btrfs |
| Сетевые адреса (VLAN 40) | 10.1.0.66/29 (шлюз 10.1.0.65); 2001:db8:1100:40::10/64 |
| Файловый доступ | SMB 2/3 с шифрованием; SMB 1, FTP, AFP, NFS отключены |
| Общие папки и квоты | «Обмен» (1 000 ГБ); «Личные/<фамилия>» (по 150 ГБ) |
| Учётные записи | admin и guest отключены; nasadmin и 12 пользователей |
| Снимки Btrfs | Ежедневно в 22:00 (14 суточных и 4 недельных) |
| Резервное копирование | Hyper Backup раз в неделю на внешний USB-диск |
| Управление и ИБП | HTTPS (порт 5001) с PC1; QuickConnect откл.; USB к UPS1 |

### Принтеры PR1, PR2 и рабочие станции PC1–PC12

У принтеров Pantum CP1100DN модуль Wi-Fi аппаратно отсутствует [@pantum_cp1100dn]. На PR1 (10.1.0.58/29, 2001:db8:1100:30::10/64) и PR2 (10.2.0.58/29, 2001:db8:2200:30::10/64) через веб-интерфейс отключаются DHCP, WSD, Bonjour и запись по SNMP, задаётся пароль администратора, оставляются порты RAW (9100), IPP (631) и LPD (515).

На рабочих станциях PC1–PC12 адреса IPv4 получаются по DHCP (привязка по MAC), IPv6 и DNS – через SLAAC и RDNSS. Сетевые папки подключаются по путям `\\10.1.0.66\Обмен` и `\\10.1.0.66\Личные\<фамилия>`, принтер своего здания – по TCP/IP (RAW 9100, драйвер PCL6). На PC1 дополнительно установлены WinBox и OpenSSH.

## Описание функциональной схемы

Функциональная схема СКС (ГУИР.400201.004 С2, приложение {app:C2}, формат А3) повторяет компоновку структурной схемы (слева – второе здание, справа – первое, сверху – Интернет и туннель gre-nio) и детализирует её до моделей, портов, виртуальных сетей, розеток и адресов IPv4/IPv6. Позиционные обозначения (RT1–RT2, SW1–SW2, AP1–AP2, FS1, PR1–PR2, PC1–PC12, XS1–XS20) согласованы с перечнем ПЭ (приложение {app:PE}) и планами С3 (приложение {app:C3}). Сплошными линиями показаны медные тракты Gigabit Ethernet, штрихпунктирной – шифрованный туннель GRE/IPsec, пунктирными – беспроводные каналы Wi-Fi 6 (сеть NIO-Staff, VLAN 20).
