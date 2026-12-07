## Схема адресации

Логическая структура сети строится по принципу «одна виртуальная сеть – одна подсеть IPv4 и один префикс IPv6 /64». Каждая группа устройств вынесена в отдельную VLAN стандарта IEEE 802.1Q [@ieee8021q]. Маршрутизация между VLAN выполняется только на RT1 и RT2 по схеме router-on-a-stick через магистральный порт ether2, поэтому весь межсегментный трафик проходит межсетевой экран. Состав VLAN и политика доступа приведены в таблице {tab:vlan_table}.

::gen vlan_table

Принцип логической сегментации трафика по виртуальным сетям и межвлановой маршрутизации по схеме router-on-a-stick (на примере здания 1) показан на рисунке {fig:s3_vlan_roas}.

Рисунок[s3_vlan_roas]: Схема логической сегментации VLAN и межвлановой маршрутизации | images/fig_3_2_vlan_roas.png

Внутренние подсети IPv4 выделены из частного пространства 10.0.0.0/8 [@rfc1918; @rfc791]: блок 10.1.0.0/24 для здания 1 и 10.2.0.0/24 для здания 2. Второй октет сразу указывает на здание в журналах и правилах фильтрации, адреса двух площадок не перекрываются (не требуется двойной NAT), а все подсети удалённого здания задаются одним статическим маршрутом /24 через туннель gre-nio.

Внутри блока /24 подсети распределяются методом VLSM с запасом 50 % на рост числа узлов. Первыми от начала блока выделяются самые крупные подсети, что выравнивает их по двоичным границам и исключает фрагментацию. Длина префикса p выбирается из условия ({eq:s3_hosts}):

Формула[s3_hosts]: N_{\text{макс}} = 2^{32 - p} - 2 \ge N_{\text{треб}}
где N_макс – число доступных адресов узлов при маске длины p; N_треб = ceil(N_тек · 1,5) + 1 – требуемое число адресов с учётом запаса 50 % и шлюза по умолчанию.

Для VLAN 20 WIFI (11 смартфонов, требуется 18 адресов) выбрана маска /27 (30 адресов, 10.x.0.0/27), для VLAN 10 PC (5 и 7 ПК, требуется 9 и 12 адресов) – маска /28 (14 адресов, 10.x.0.32/28), для VLAN 99 MGMT, VLAN 30 PRINT и VLAN 40 SRV – минимальная практичная маска /29 (6 адресов). Первый пригодный адрес каждой подсети назначен маршрутизатору как шлюз по умолчанию. Неиспользованный остаток блоков (10.1.0.72–10.1.0.255 и 10.2.0.64–10.2.0.255) остаётся в резерве. Результаты расчёта подсетей IPv4 приведены в таблице {tab:vlsm_table}.

::gen vlsm_table

Визуальное распределение адресного пространства IPv4 в блоках 10.1.0.0/24 и 10.2.0.0/24 с учётом свободного резерва (более 70 % адресов в каждом здании) представлено на рисунке {fig:s3_vlsm_map}.

Рисунок[s3_vlsm_map]: Карта распределения подсетей IPv4 методом VLSM | images/fig_3_1_vlsm_map.png

Для работы по IPv6 [@rfc8200] РУП «Белтелеком» выделяет каждому зданию статический префикс /56 (256 подсетей /64). По требованиям RFC 4291 [@rfc4291] и автоконфигурации SLAAC [@rfc4862] каждая рабочая VLAN получает стандартную подсеть /64, четвёртая 16-битная группа которой совпадает с номером VLAN (:10::/64, :20::/64, :30::/64, :40::/64), а шлюз маршрутизатора имеет суффикс ::1/64. ПК (VLAN 10) и смартфоны (VLAN 20) получают адреса через SLAAC по объявлениям RA [@rfc4861], а IPv6-адрес локального DNS-резолвера маршрутизатора передаётся через опцию RDNSS по RFC 8106 [@rfc8106]. Принтерам и NAS заданы статические адреса (::10) для предсказуемости правил межсетевого экрана. NAT для IPv6 не используется: все рабочие подсети глобально маршрутизируемы, а входящий трафик извне отбрасывается межсетевым экраном. Сегменту VLAN 99 MGMT глобальные IPv6-адреса не назначаются: сетевое оборудование не должно быть адресуемо в глобальном пространстве, а управление с единственного ПК администратора PC1 надёжнее ограничивать по статическому IPv4-адресу 10.1.0.34, поскольку SLAAC с временными адресами периодически меняет идентификатор узла. Распределение подсетей IPv6 приведено в таблице {tab:ipv6_table}.

::gen ipv6_table

Вместо реальных публичных адресов провайдера в проекте указаны документационные диапазоны IETF: 203.0.113.2/30 (RT1) и 198.51.100.2/30 (RT2) по RFC 5737 [@rfc5737], а также 2001:db8:ff01::2/64, 2001:db8:1100::/56 (здание 1) и 2001:db8:ff02::2/64, 2001:db8:2200::/56 (здание 2) по RFC 3849 [@rfc3849]. При вводе сети в эксплуатацию они заменяются адресами из договора с провайдером. Для туннеля GRE поверх IPsec (gre-nio) назначены транзитные адреса 172.16.0.1/30 и 172.16.0.2/30 (IPv4) и уникальный локальный префикс ULA fd00:4e49:4f::/64 по RFC 4193 [@rfc4193] (4e494f – ASCII-код NIO). ПК в VLAN 10 получают IPv4 по DHCP [@rfc2131] со статическим резервированием по MAC в режиме static-only (неизвестным устройствам адреса не выдаются), смартфоны в VLAN 20 – из динамических пулов 10.x.0.2–10.x.0.30 (аренда 4 ч), а сервер, принтеры и активное оборудование настроены статически. Полный перечень узлов приведён в таблице {tab:hosts_table}.

::gen hosts_table

Назначение физических портов маршрутизаторов RT1 и RT2 одинаково для обоих зданий (порты ether3–ether5 отключены) и показано в таблице {tab:router_ports}.

::gen router_ports

Распределение портов коммутатора SW1 (здание 1) приведено в таблице {tab:switch_ports_1}.

::gen switch_ports_1

Распределение портов коммутатора SW2 (здание 2, без VLAN 40) приведено в таблице {tab:switch_ports_2}.

::gen switch_ports_2

## Политика безопасности

Медицинская научно-исследовательская организация хранит результаты исследований и сведения, подпадающие под требования Закона РБ «О защите персональных данных». Защита построена по принципу default deny (запрещено всё, что явно не разрешено) с одинаковой политикой для IPv4 и IPv6, чтобы исключить обход ограничений через второй стек. Сводка правил межсетевых экранов RT1 и RT2 приведена в таблице {tab:s3_fw_policy}.

Таблица[s3_fw_policy]: Политика фильтрации трафика на маршрутизаторах RT1 и RT2
| Источник | Назначение | Протокол / порт | Стек | Действие | Примечание |
|---|---|---|---|---|---|
| Любой | Любой (established, related, untracked) | Любой | IPv4, IPv6 | Разрешить | Обратный трафик активных сессий |
| Любой | Любой (invalid) | Любой | IPv4, IPv6 | Отбросить | Отбрасывание некорректных пакетов |
| WAN RT2 / RT1 | WAN RT1 / RT2 | UDP 500, 4500; ESP; GRE (в IPsec) | IPv4 | Разрешить | IKEv2 и шифрованный туннель |
| VLAN 10, 20 | RT1 / RT2 (input) | UDP/TCP 53; UDP 67 | IPv4, IPv6 (DNS) | Разрешить | Локальный DNS и DHCP |
| Все внутренние VLAN | RT1 / RT2 (input) | UDP 123 | IPv4, IPv6 | Разрешить | Локальный сервер NTP |
| Все интерфейсы | RT1 / RT2 и транзит | ICMP (лимит); ICMPv6 (RFC 4890, fe80::/10) | IPv4, IPv6 | Разрешить | Диагностика, NDP, PMTUD (MTU 1 400) |
| VLAN 10, 20 | WAN (ether1) | TCP 80 | IPv4, IPv6 | Разрешить | Выход в Internet строго по HTTP |
| VLAN 10 обоих зданий | FS1 (10.1.0.66; 2001:db8:1100:40::10) | TCP 445 | IPv4, IPv6 | Разрешить | Доступ к файлам по SMB 3 |
| VLAN 10 своего здания | PR1 / PR2 своего здания | TCP 9100, 631, 515 | IPv4, IPv6 | Разрешить | Печать на принтер своего здания |
| PC1 (10.1.0.34) | VLAN 99 MGMT обоих зданий | TCP 22, 443, 8291; UDP 161; ICMP | IPv4 | Разрешить | Управление RT, SW, AP только с PC1 |
| PC1 (10.1.0.34) | FS1 (10.1.0.66) | TCP 5000, 5001; ICMP | IPv4 | Разрешить | Администрирование DSM на FS1 |
| VLAN 10, 20 | Любой (> 60 новых SYN с узла) | TCP (SYN) | IPv4, IPv6 | Отбросить | Защита таблицы соединений от DoS |
| Любой другой трафик | Любой | Любой | IPv4, IPv6 | Отбросить | Запрет HTTPS, изоляция VLAN 20, WAN→LAN |

Требование задания «только HTTP» [@rfc9110] выполняется строго: из VLAN 10 и VLAN 20 к WAN открыт только порт TCP/80 (IPv4 и IPv6), а DNS-запросы обслуживаются только самим маршрутизатором, что перекрывает DNS-туннелирование и DoH. Прямое следствие такого режима – недоступность HTTPS-сайтов (TCP/443), QUIC (UDP/443), а также автоматических обновлений Windows 11, драйверов и антивирусных баз. Чтобы не снижать защищённость рабочих станций, предусмотрены два варианта сопровождения: централизованное распространение проверенных пакетов обновлений через служебную папку на FS1 (перенос администратором на проверенном носителе) либо добавление по решению руководства адресного исключения в межсетевом экране с открытием TCP/443 строго на адреса серверов обновлений.

Защита от DoS реализована на двух уровнях. На RT1 и RT2 включены tcp-syncookies=yes и rp-filter=strict, отбрасываются invalid-пакеты, ограничен ICMP/ICMPv6 (5 пак./с, всплеск 10) и установлен предел 60 одновременных новых TCP-соединений с одного клиента LAN (предотвращает переполнение таблицы соединений заражённым узлом). На коммутаторах SW1 и SW2 включены storm-control (5 % на портах доступа, 10 % на порту ТД), RSTP с BPDU Guard и ограничение числа MAC-адресов (1 MAC на порт ПК/принтера/NAS, 32 MAC на порт AP).

Беспроводная сеть NIO-Staff защищена шифрованием WPA2/WPA3-Personal (AES-CCMP), помещает личные смартфоны в VLAN 20 и использует изоляцию клиентов (Client Isolation) на AP1 и AP2, запрещающую обмен трафиком между смартфонами на уровне L2. Физическая защита обеспечивается размещением активного оборудования и NAS в запираемых шкафах ШТ1 и ШТ2 внутри служебных помещений и программным отключением всех резервных портов. Службы управления переведены на защищённые протоколы (SSHv2, WinBox, HTTPS, SNMPv3 authPriv) с отключением Telnet, HTTP, FTP и штатных учётных записей admin.

Защита файлового сервера FS1 опирается на индивидуальные учётные записи (без гостевого доступа), разграничение прав между общей папкой «Обмен» и каталогами «Личные/<фамилия>», квоты дискового пространства, принудительное шифрование SMB 3 (без SMB 1), ежедневные Btrfs-снапшоты для отката после сбоев и шифровальщиков, еженедельное копирование Hyper Backup на внешний USB-накопитель вне шкафа и отключение QuickConnect и UPnP.

Обобщённая схема разрешённых и блокируемых потоков трафика через межсетевой экран маршрутизаторов RT1 и RT2 показана на рисунке {fig:s3_firewall}, а структура инкапсуляции пакета в туннеле GRE поверх IPsec (с обоснованием значения MTU 1 400 байт) – на рисунке {fig:s3_gre_ipsec}.

Рисунок[s3_firewall]: Схема политики межсетевого экрана (stateful firewall IPv4 и IPv6) | images/fig_3_4_firewall.png

Рисунок[s3_gre_ipsec]: Инкапсуляция пакета в туннеле GRE поверх IPsec и расчёт MTU | images/fig_3_3_gre_ipsec.png

## Конфигурирование оборудования

Полные файлы конфигураций RT1, RT2, SW1 и SW2 вынесены в приложение {app:CFG} (отдельный документ ГУИР.400201.004 Д2). Далее показаны ключевые фрагменты настроек с пояснениями, таблицы параметров точек доступа и NAS, а также порядок настройки принтеров и рабочих станций.

### Маршрутизатор RT1

Настройка MikroTik hEX refresh (E50UG) выполняется в синтаксисе RouterOS 7 [@ros7_firewall; @ros7_ipsec; @ros7_nd; @ros7_ntp]. Сначала задаются системное имя, часовой пояс Europe/Minsk, отключаются резервные порты ether3–ether5, создаются интерфейсы VLAN 10, 20, 30, 40, 99 на ether2 и туннельный интерфейс gre-nio.

```code
/system identity set name=RT1
/system clock set time-zone-name=Europe/Minsk
/interface ethernet
set [ find default-name=ether3 ] disabled=yes
set [ find default-name=ether4 ] disabled=yes
set [ find default-name=ether5 ] disabled=yes
/interface vlan
add interface=ether2 name=vlan10-pc vlan-id=10
add interface=ether2 name=vlan20-wifi vlan-id=20
add interface=ether2 name=vlan30-print vlan-id=30
add interface=ether2 name=vlan40-srv vlan-id=40
add interface=ether2 name=vlan99-mgmt vlan-id=99
/interface gre
add allow-fast-path=no keepalive=10s,5 local-address=203.0.113.2 mtu=1400 \
    name=gre-nio remote-address=198.51.100.2
```

Параметр allow-fast-path=no обязателен для прохождения GRE через политики IPsec. Значение MTU 1 400 байт исключает фрагментацию с учётом заголовков IP (20 байт), GRE (4 байта) [@rfc2784] и ESP/AES-GCM (до 58 байт) [@rfc4303]. Проверка keepalive=10s,5 переводит интерфейс в неактивное состояние после потери пяти проверок подряд.

Далее назначаются адреса IPv4 и IPv6, статические маршруты к провайдеру и ко второму зданию через gre-nio, а также объявления маршрутизатора IPv6 (/ipv6 nd). Приём внешних RA отключён (accept-router-advertisements=no). В VLAN 10 и 20 флаг advertise=yes включает SLAAC, а /ipv6 nd передаёт адрес локального DNS-резолвера; в VLAN 30 и 40 префикс не объявляется (адреса статические), сохраняется только объявление шлюза.

```code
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

/ipv6 settings set accept-router-advertisements=no forward=yes
/ipv6 address
add address=2001:db8:ff01::2/64 advertise=no interface=ether1
add address=2001:db8:1100:10::1/64 advertise=yes interface=vlan10-pc
add address=2001:db8:1100:20::1/64 advertise=yes interface=vlan20-wifi
add address=2001:db8:1100:30::1/64 advertise=no interface=vlan30-print
add address=2001:db8:1100:40::1/64 advertise=no interface=vlan40-srv
add address=fd00:4e49:4f::1/64 advertise=no interface=gre-nio
/ipv6 nd
set [ find default=yes ] disabled=yes
add advertise-dns=yes dns=2001:db8:1100:10::1 interface=vlan10-pc
add advertise-dns=yes dns=2001:db8:1100:20::1 interface=vlan20-wifi
add advertise-dns=no interface=vlan30-print
add advertise-dns=no interface=vlan40-srv
/ipv6 route
add dst-address=::/0 gateway=2001:db8:ff01::1
add dst-address=2001:db8:2200::/56 gateway=fd00:4e49:4f::2
```

Затем поднимаются DHCP-серверы (static-only со статическими привязками PC1–PC5 в VLAN 10 и динамический пул 10.1.0.2–10.1.0.30 в VLAN 20), кэширующий DNS на серверы провайдера и служба времени NTP [@rfc5905] (клиент с серверами в /system ntp client servers и локальный сервер для внутренних VLAN).

```code
/ip pool add name=pool-wifi ranges=10.1.0.2-10.1.0.30
/ip dhcp-server
add address-pool=static-only interface=vlan10-pc lease-time=1d name=dhcp-pc
add address-pool=pool-wifi interface=vlan20-wifi lease-time=4h name=dhcp-wifi
/ip dhcp-server network
add address=10.1.0.32/28 dns-server=10.1.0.33 gateway=10.1.0.33 ntp-server=10.1.0.33
add address=10.1.0.0/27 dns-server=10.1.0.1 gateway=10.1.0.1 ntp-server=10.1.0.1
/ip dhcp-server lease
add address=10.1.0.34 mac-address=00:E0:4C:01:00:01 server=dhcp-pc comment="PC1"
# аналогично PC2–PC5 (10.1.0.35–10.1.0.38, см. приложение Г)
/ip dns set allow-remote-requests=yes servers=93.84.127.254,193.232.248.2
/system ntp client set enabled=yes
/system ntp client servers
add address=0.by.pool.ntp.org
add address=1.by.pool.ntp.org
/system ntp server set broadcast=no enabled=yes manycast=no multicast=no
```

Шифрование туннеля GRE выполняется по IPsec IKEv2 [@rfc7296] в транспортном режиме (tunnel=no, protocol=gre). В предложении второй фазы используются AEAD-шифры aes-256-gcm и aes-128-gcm с pfs-group=modp2048; поскольку аутентификация встроена в GCM, параметр auth-algorithms в RouterOS 7 задаётся пустой строкой.

```code
/ip ipsec profile
add dh-group=modp2048 dpd-interval=30s dpd-maximum-failures=3 \
    enc-algorithm=aes-256 hash-algorithm=sha256 name=prof-nio
/ip ipsec proposal
add auth-algorithms="" enc-algorithms=aes-256-gcm,aes-128-gcm \
    lifetime=1h name=prop-nio pfs-group=modp2048
/ip ipsec peer
add address=198.51.100.2/32 exchange-mode=ike2 local-address=203.0.113.2 \
    name=peer-rt2 profile=prof-nio
/ip ipsec identity
add auth-method=pre-shared-key peer=peer-rt2 secret="NIO-IPsec-PSK-Example-2026!"
/ip ipsec policy
add dst-address=198.51.100.2/32 peer=peer-rt2 proposal=prop-nio \
    protocol=gre src-address=203.0.113.2/32 tunnel=no
```

Межсетевой экран настроен без правила FastTrack: оно обходит политики IPsec, тогда как паспортная пропускная способность MikroTik hEX refresh с 25 правилами фильтра составляет 1 430,3 Мбит/с при кадрах 1 518 байт [@mikrotik_hex_refresh] и почти втрое превышает тариф 500/250 Мбит/с. Ключевые правила IPv4, NAT и IPv6 показаны в листинге (полный набор правил и списки адресов – в приложении {app:CFG}, документ ГУИР.400201.004 Д2). Правило src-nat действует только на out-interface=ether1 с ipsec-policy=out,none, поэтому трафик в туннель gre-nio не транслируется. В /ipv6 firewall filter разрешены обязательные сообщения ICMPv6 по RFC 4890 [@rfc4890], включая Packet Too Big (тип 2) для PMTUD и NDP (типы 133–136) с проверкой hop-limit=equal:255.

```code
/ip settings set rp-filter=strict tcp-syncookies=yes
/ip firewall filter
add action=accept chain=input connection-state=established,related,untracked
add action=drop chain=input connection-state=invalid
add action=accept chain=input dst-port=500,4500 in-interface=ether1 \
    protocol=udp src-address-list=PEER_WAN
add action=accept chain=input in-interface=ether1 protocol=ipsec-esp src-address-list=PEER_WAN
add action=accept chain=input in-interface=ether1 ipsec-policy=in,ipsec \
    protocol=gre src-address-list=PEER_WAN
add action=accept chain=input dst-port=22,8291 in-interface=vlan10-pc \
    protocol=tcp src-address-list=ADMIN_PC
add action=drop chain=input

add action=accept chain=forward connection-state=established,related,untracked
add action=drop chain=forward connection-state=invalid
add action=drop chain=forward connection-limit=60,32 connection-state=new \
    in-interface-list=LAN_CLIENTS protocol=tcp tcp-flags=syn
add action=accept chain=forward dst-port=80 in-interface-list=LAN_CLIENTS \
    out-interface=ether1 protocol=tcp
add action=accept chain=forward dst-address-list=NAS dst-port=445 \
    in-interface=vlan10-pc out-interface=vlan40-srv protocol=tcp src-address-list=PC_LOCAL
add action=accept chain=forward dst-address-list=NAS dst-port=445 \
    in-interface=gre-nio out-interface=vlan40-srv protocol=tcp src-address-list=PC_REMOTE
add action=accept chain=forward dst-address-list=PRINTERS dst-port=9100,631,515 \
    in-interface=vlan10-pc out-interface=vlan30-print protocol=tcp src-address-list=PC_LOCAL
add action=accept chain=forward dst-address-list=NAS dst-port=5000,5001 \
    in-interface=vlan10-pc out-interface=vlan40-srv protocol=tcp src-address-list=ADMIN_PC
add action=drop chain=forward

/ip firewall nat
add action=src-nat chain=srcnat ipsec-policy=out,none out-interface=ether1 \
    src-address=10.1.0.0/24 to-addresses=203.0.113.2

/ipv6 firewall filter
add action=accept chain=input icmp-options=2:0-255 protocol=icmpv6
add action=accept chain=input hop-limit=equal:255 icmp-options=133:0-255 protocol=icmpv6
add action=accept chain=input hop-limit=equal:255 icmp-options=134:0-255 protocol=icmpv6
add action=accept chain=input limit=20,40:packet protocol=icmpv6 src-address=fe80::/10
add action=accept chain=forward icmp-options=2:0-255 protocol=icmpv6
add action=drop chain=forward connection-limit=60,128 connection-state=new \
    in-interface-list=LAN_CLIENTS protocol=tcp tcp-flags=syn
add action=accept chain=forward dst-port=80 in-interface-list=LAN_CLIENTS \
    out-interface=ether1 protocol=tcp
add action=accept chain=forward dst-address-list=NAS_V6 dst-port=445 \
    in-interface=gre-nio out-interface=vlan40-srv protocol=tcp src-address-list=PC_REMOTE_V6
add action=drop chain=forward
```

Завершается настройка RT1 отключением неиспользуемых сервисов (/ip service: telnet, ftp, www, www-ssl, api, api-ssl), ограничением ssh и winbox адресами 10.1.0.34/32 и 10.1.0.48/29, переводом MAC-сервера и обнаружения соседей только на список MGMT, созданием пользователя netadmin и отключением admin (приложение {app:CFG}).

### Маршрутизатор RT2

Конфигурация RT2 повторяет структуру RT1 (полный листинг в приложении {app:CFG}) со следующими отличиями:

- на порту ether2 созданы четыре VLAN (10, 20, 30, 99), сегмент VLAN 40 отсутствует;
- WAN-интерфейс ether1 имеет адреса 198.51.100.2/30 (шлюз 198.51.100.1) и 2001:db8:ff02::2/64 (шлюз 2001:db8:ff02::1), внутренние подсети взяты из 10.2.0.0/24 и 2001:db8:2200::/56;
- туннель gre-nio терминируется на 198.51.100.2 ↔ 203.0.113.2 с адресами 172.16.0.2/30 и fd00:4e49:4f::2/64; маршруты к 10.1.0.0/24 и 2001:db8:1100::/56 направлены в сторону RT1;
- DHCP-сервер dhcp-pc содержит семь статических лизингов для PC6–PC12 (10.2.0.34–10.2.0.40);
- в правилах межсетевого экрана трафик SMB к FS1 направляется из vlan10-pc в gre-nio, а административный доступ с PC1 (10.1.0.34) к RT2 (цепочка input) и к SW2/AP2 в vlan99-mgmt (цепочка forward) принимается с интерфейса gre-nio.

```code
/ip firewall filter
add action=accept chain=input dst-port=22,8291 in-interface=gre-nio \
    protocol=tcp src-address-list=ADMIN_PC
add action=accept chain=forward dst-address-list=NAS dst-port=445 \
    in-interface=vlan10-pc out-interface=gre-nio protocol=tcp src-address-list=PC_LOCAL
add action=accept chain=forward dst-address-list=MGMT_NETS dst-port=22,443 \
    in-interface=gre-nio out-interface=vlan99-mgmt protocol=tcp src-address-list=ADMIN_PC
/ip firewall nat
add action=src-nat chain=srcnat ipsec-policy=out,none out-interface=ether1 \
    src-address=10.2.0.0/24 to-addresses=198.51.100.2
```

### Коммутаторы SW1 и SW2

Коммутаторы TP-Link TL-SG2016P настраиваются в JetStream CLI [@tplink_jetstream_cli]. Задаются системное имя, NTP-синхронизация с RT1/RT2, учётная запись netadmin (с удалением admin), отключаются Telnet и HTTP, включаются HTTPS, SSHv2, SNMPv3 (authPriv), RSTP и LLDP. После создания VLAN управление переносится на interface vlan 99 (10.1.0.50/29 и 10.2.0.50/29), а адрес с VLAN 1 снимается. На порту 1 (AP1/AP2) включается PoE+ с высоким приоритетом, VLAN 99 передаётся без тега (PVID 99), VLAN 20 – с тегом, лимит MAC составляет 32. На портах доступа ПК, принтера и NAS питание PoE отключается (на портах 2–8), задаётся предел 1 MAC-адрес, portfast, bpduguard и storm-control 5 %. Резервные порты отключаются командой shutdown, а порт 16 настраивается как тегированная магистраль 802.1Q к маршрутизатору без VLAN 1.

```code
enable
configure
hostname SW1
system-time ntp UTC+03:00 10.1.0.49 12
user name netadmin privilege admin secret 0 ChangeMe-Switch-2026!
no user name admin
telnet disable
no ip http server
ip http secure-server
ip ssh server
ip ssh version v2
spanning-tree
spanning-tree mode rstp
lldp
vlan 10
 name PC
exit
! аналогично VLAN 20 WIFI, 30 PRINT, 40 SRV, 99 MGMT
interface vlan 99
 ip address 10.1.0.50 255.255.255.248
exit
ip route 0.0.0.0 0.0.0.0 10.1.0.49 1

interface gigabitEthernet 1/0/1
 description AP1_XS6
 switchport mode general
 switchport general allowed vlan 99 untagged
 switchport general allowed vlan 20 tagged
 switchport pvid 99
 no switchport general allowed vlan 1
 power inline supply enable
 power inline priority high
 mac address-table max-mac-count max-number 32 status drop mode dynamic
 spanning-tree portfast enable
 spanning-tree bpduguard
 storm-control broadcast rate 10
exit

interface gigabitEthernet 1/0/2
 description PC1_XS1_ADMIN
 switchport mode general
 switchport general allowed vlan 10 untagged
 switchport pvid 10
 no switchport general allowed vlan 1
 power inline supply disable
 mac address-table max-mac-count max-number 1 status drop mode dynamic
 spanning-tree portfast enable
 spanning-tree bpduguard
 storm-control broadcast rate 5
exit

interface range gigabitEthernet 1/0/9-15
 no switchport general allowed vlan 1
 shutdown
exit

interface gigabitEthernet 1/0/16
 description UPLINK_RT1_ether2
 switchport mode general
 switchport general allowed vlan 10,20,30,40,99 tagged
 no switchport general allowed vlan 1
exit
end
copy running-config startup-config
```

На SW2 (полные листинги обоих коммутаторов – в приложении {app:CFG}) отсутствует VLAN 40, адрес управления 10.2.0.50/29 (шлюз 10.2.0.49), порты 2–8 выделены под PC6–PC12 (VLAN 10), порт 9 – под PR2 (VLAN 30), порты 10–15 отключены, порт 16 тегирует VLAN 10, 20, 30, 99.

### Точки доступа AP1 и AP2

Точки доступа TP-Link EAP613 настраиваются в автономном режиме (Standalone) через HTTPS-интерфейс [@tplink_eap613_ug]. Так как VLAN 99 приходит на порт 1 коммутатора без тега (PVID 99), тегирование Management VLAN на точке не включается, но в разделе Management → Web Server обязательно активируется Layer-3 Accessibility, чтобы администратор с PC1 (VLAN 10) мог управлять точками в VLAN 99 через маршрутизатор. Каналы 1 (2,4 ГГц) и 36 (5 ГГц) одинаковы для обеих точек, поскольку здания удалены на 5 км и радиозоны не пересекаются. Выходная мощность 18 дБм при усилении антенн 5 дБи даёт ЭИИМ 23 дБм в пределах норм для помещений. Сводка параметров приведена в таблице {tab:s3_ap_cfg}.

Таблица[s3_ap_cfg]: Параметры настройки точек доступа AP1 и AP2 (TP-Link EAP613)
| Параметр | AP1 (здание 1) | AP2 (здание 2) |
|---|---|---|
| Режим управления | Автономный (Standalone, HTTPS), Layer-3 Accessibility вкл. | Автономный (Standalone, HTTPS), Layer-3 Accessibility вкл. |
| IPv4 управления (VLAN 99 untagged) | 10.1.0.51/29, шлюз 10.1.0.49 | 10.2.0.51/29, шлюз 10.2.0.49 |
| Питание | PoE+ (IEEE 802.3at), порт 1 SW1 | PoE+ (IEEE 802.3at), порт 1 SW2 |
| SSID и привязка VLAN | NIO-Staff → Wireless VLAN ID 20 (tagged) | NIO-Staff → Wireless VLAN ID 20 (tagged) |
| Безопасность и изоляция | WPA2/WPA3-Personal (AES), Client Isolation вкл. | WPA2/WPA3-Personal (AES), Client Isolation вкл. |
| Каналы (ширина полосы) | 2,4 ГГц: кан. 1 (20 МГц); 5 ГГц: кан. 36 (40 МГц) | 2,4 ГГц: кан. 1 (20 МГц); 5 ГГц: кан. 36 (40 МГц) |
| Мощность передатчика / ЭИИМ | 18 дБм + 5 дБи = 23 дБм ЭИИМ | 18 дБм + 5 дБи = 23 дБм ЭИИМ |
| Синхронизация времени (NTP) | 10.1.0.49 (RT1), UTC+03:00 | 10.2.0.49 (RT2), UTC+03:00 |

### Файловый сервер FS1

Сетевое хранилище Synology DS223j под управлением DSM 7.2+ [@synology_dsm_doc] разворачивается на двух дисках Seagate IronWolf 4 ТБ в RAID 1 с файловой системой Btrfs (поддерживает проверку контрольных сумм и пакет Snapshot Replication). Встроенный брандмауэр DSM дублирует политику RT1, разрешая SMB 3 только из VLAN 10 обоих зданий, а порты управления 5000/5001 – только с PC1 (10.1.0.34). Основные параметры сведены в таблице {tab:s3_nas_cfg}.

Таблица[s3_nas_cfg]: Параметры настройки файлового сервера FS1 (Synology DS223j)
| Группа параметров | Настроенное значение |
|---|---|
| Массив и файловая система | RAID 1 (2 × 4 ТБ, ~3,6 ТиБ полезно), Btrfs, проверка целостности раз в квартал |
| Сетевые параметры (VLAN 40) | Статический IPv4 10.1.0.66/29 (шлюз 10.1.0.65); IPv6 2001:db8:1100:40::10/64 (шлюз ::1) |
| Протокол обмена файлами | SMB 2/3 с принудительным шифрованием; SMB 1, AFP, NFS, FTP, Bonjour отключены |
| Общие папки и квоты | «Обмен» (чтение/запись для staff, квота 1 000 ГБ); «Личные/<фамилия>» (только владелец, 150 ГБ) |
| Учётные записи | Штатный admin и гость отключены; создан nasadmin и 12 личных учётных записей |
| Снапшоты Btrfs | Snapshot Replication: ежедневно в 22:00, хранение 14 суточных и 4 недельных копий |
| Внешнее резервирование | Hyper Backup: еженедельное копирование папок и настроек DSM на внешний USB-диск |
| Управление и ИБП | Порты 5000 (редирект на HTTPS) и 5001 только с PC1; QuickConnect/UPnP выкл.; USB к UPS1 |

### Принтеры PR1, PR2 и рабочие станции PC1–PC12

В выбранной модификации Pantum CP1100DN модуль Wi-Fi аппаратно отсутствует (в отличие от CP1100DW) [@pantum_cp1100dn], что исключает неконтролируемую беспроводную точку входа; при замене принтера на модель с Wi-Fi беспроводной модуль и Wi-Fi Direct отключаются обязательно. Через встроенный веб-интерфейс на PR1 и PR2 отключается DHCP, задаются статические адреса (PR1: 10.1.0.58/29 и 2001:db8:1100:30::10/64; PR2: 10.2.0.58/29 и 2001:db8:2200:30::10/64), устанавливается пароль администратора, оставляются активными порты печати RAW (9100), IPP (631) и LPD (515), а сервисы WSD, AirPrint/Bonjour и SNMP-запись отключаются.

Рабочие станции PC1–PC12 (ОС семейства Linux или Windows 11 Pro) получают параметры IPv4 автоматически по DHCP (фиксированные привязки на RT1/RT2) и IPv6 по SLAAC с DNS через RDNSS. Сетевые папки подключаются напрямую по адресам \\10.1.0.66\Обмен и \\10.1.0.66\Личные\<фамилия> с индивидуальными учётными данными DSM. Локальный принтер добавляется как стандартный TCP/IP-порт (10.1.0.58 в здании 1, 10.2.0.58 в здании 2, протокол RAW 9100) с драйвером Pantum PCL6. На ПК администратора PC1 дополнительно устанавливаются WinBox и OpenSSH для управления оборудованием обоих зданий.

## Описание функциональной схемы

Функциональная схема СКС (ГУИР.400201.004 С2) приведена в приложении {app:C2}. Она детализирует структурную схему до портов оборудования, виртуальных сетей, типов линий связи и адресов IPv4 и IPv6. На чертеже формата А3 сохранено единое со структурной схемой позиционирование: слева выделен контур «Второе здание», справа – «Первое здание», сверху по центру – сеть Интернет (провайдер РУП «Белтелеком») и штрихпунктирная линия туннеля GRE/IPsec (gre-nio).

Устройства и пассивные элементы обозначены сквозными позиционными обозначениями, согласованными с перечнем элементов (приложение {app:PE}) и планами зданий (приложение {app:C3}): маршрутизаторы RT1 и RT2, коммутаторы SW1 и SW2, точки доступа AP1 и AP2, файловый сервер FS1, принтеры PR1 и PR2, рабочие станции PC1–PC12, ИБП UPS1 и UPS2, шкафы ШТ1 и ШТ2, патч-панели X1 и X2 и информационные розетки XS1–XS20 (включая резервные XS7, XS9, XS18 и XS20).

На каждом соединении указаны номера портов и сетевые адреса: на RT1 и RT2 показаны порт ether1 (WAN 1000BASE-T с документационными адресами 203.0.113.2/30, 2001:db8:ff01::2/64 и 198.51.100.2/30, 2001:db8:ff02::2/64), порт ether2 (trunk 802.1Q к порту 16 коммутатора) и отключённые порты ether3–ether5. На коммутаторах SW1 и SW2 показан порт 1 с PoE+ к потолочным розеткам точек доступа (XS6 и XS17), порты доступа к ПК, принтерам и FS1 (подключённому патч-кордом внутри ШТ1) и отключённые резервные порты. Различие технологий передачи отражено типом линий:

- сплошные линии обозначают медные тракты 1000BASE-T (горизонтальные линии Cat.5e через X1/X2 и XS1–XS20 и патч-корды в шкафах), с подписями 802.1Q и PoE+ на магистральных и питающих участках;
- штриховая линия между RT1 и RT2 поверх Internet показывает защищённый туннель GRE поверх IPsec (gre-nio, 172.16.0.1/30 ↔ 172.16.0.2/30, fd00:4e49:4f::1/64 ↔ fd00:4e49:4f::2/64, IKEv2, AES-GCM, MTU 1 400 байт);
- пунктирные линии отражают беспроводные соединения IEEE 802.11ax (SSID NIO-Staff, VLAN 20) от AP1 и AP2 к группам личных смартфонов;
- цепи питания показывают подключение оборудования шкафов ШТ1 и ШТ2 к UPS1 и UPS2, а также сигнальный кабель USB между UPS1 и FS1.
