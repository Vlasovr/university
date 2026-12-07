## Схема адресации

Логическая структура строится по принципу «одна VLAN – одна подсеть IPv4 и один префикс IPv6 /64» (IEEE 802.1Q [@ieee8021q]). Межвлановая маршрутизация выполняется на RT1 и RT2 по схеме router-on-a-stick через порт `ether2`, поэтому весь межсегментный трафик проходит firewall (таблица {tab:vlan_table}, рисунок {fig:s3_vlan_roas}).

::gen vlan_table

Рисунок[s3_vlan_roas]: Схема логической сегментации VLAN и межвлановой маршрутизации | images/fig_3_2_vlan_roas.png

Внутренние подсети IPv4 выделены из диапазона RFC 1918 `10.0.0.0/8` [@rfc1918; @rfc791]: `10.1.0.0/24` для здания 1 и `10.2.0.0/24` для здания 2. Второй октет сразу указывает на здание, адреса не перекрываются, а удалённая площадка маршрутизируется одной записью `/24` через `gre-nio`. Длина префикса `p` при разбиении VLSM с запасом 50 % выбирается из условия ({eq:s3_hosts}):

Формула[s3_hosts]: N_{\text{макс}} = 2^{32 - p} - 2 \ge N_{\text{треб}}
где N_макс – число доступных адресов узлов при маске длины p; N_треб = ceil(N_тек · 1,5) + 1 – требуемое число адресов с учётом запаса 50 % и шлюза.

Для VLAN 20 WIFI (11 смартфонов, нужно 18 адресов) назначена маска `/27` (30 адресов), для VLAN 10 PC (5 и 7 ПК, нужно 9 и 12) – `/28` (14 адресов), для VLAN 99, 30 и 40 – `/29` (6 адресов). Первый адрес подсети – шлюз; остаток блоков (`10.1.0.72–255` и `10.2.0.64–255`, >70 % пространства) в резерве (таблица {tab:vlsm_table}, рисунок {fig:s3_vlsm_map}).

::gen vlsm_table

Рисунок[s3_vlsm_map]: Карта распределения подсетей IPv4 методом VLSM | images/fig_3_1_vlsm_map.png

Для IPv6 [@rfc8200] провайдер выделяет каждому зданию префикс `/56` (256 подсетей `/64`). По RFC 4291 [@rfc4291] и SLAAC [@rfc4862] каждая рабочая VLAN получает `/64`, где четвёртая группа совпадает с номером VLAN (`:10::/64`…`:40::/64`), шлюз – `::1/64`. ПК и смартфоны настраиваются через SLAAC (RA [@rfc4861]) с передачей DNS по RDNSS (RFC 8106 [@rfc8106]); принтерам и NAS заданы статические `::10`. NAT в IPv6 не используется (защита через firewall). В VLAN 99 MGMT глобальный IPv6 не назначается, чтобы исключить доступность интерфейсов управления извне и привязать доступ администратора PC1 к статическому IPv4 `10.1.0.34` (таблица {tab:ipv6_table}).

::gen ipv6_table

Внешние адреса взяты из документационных блоков IETF: `203.0.113.2/30` (RT1) и `198.51.100.2/30` (RT2) по RFC 5737 [@rfc5737]; `2001:db8:ff01::2/64`, `2001:db8:1100::/56` и `2001:db8:ff02::2/64`, `2001:db8:2200::/56` по RFC 3849 [@rfc3849] (при запуске заменяются адресами Белтелекома). Туннель `gre-nio` использует `172.16.0.1/30 ↔ .2/30` и ULA `fd00:4e49:4f::/64` (RFC 4193 [@rfc4193]). ПК получают IPv4 по DHCP [@rfc2131] в режиме `static-only` (по MAC), смартфоны – из динамических пулов `10.x.0.2–30` (аренда 4 ч). Полная адресация узлов приведена в таблице {tab:hosts_table}, распределение портов маршрутизаторов и коммутаторов – в таблицах {tab:router_ports}–{tab:switch_ports_2}.

::gen hosts_table

::gen router_ports

::gen switch_ports_1

::gen switch_ports_2

## Политика безопасности

Защита персональных данных построена по принципу default deny (запрещено всё, что не разрешено явно) с едиными правилами для IPv4 и IPv6 (таблица {tab:s3_fw_policy}).

Таблица[s3_fw_policy]: Политика фильтрации трафика на маршрутизаторах RT1 и RT2
| Источник | Назначение | Протокол / порт | Стек | Действие | Примечание |
|---|---|---|---|---|---|
| Любой | Любой (estab., related) | Любой | v4, v6 | Разрешить | Обратный трафик сессий |
| Любой | Любой (invalid) | Любой | v4, v6 | Отбросить | Некорректные пакеты |
| WAN RT2 / RT1 | WAN RT1 / RT2 | UDP 500, 4500; ESP; GRE | IPv4 | Разрешить | IKEv2 и туннель в IPsec |
| VLAN 10, 20 | RT1 / RT2 (input) | UDP/TCP 53; UDP 67 | v4, v6 | Разрешить | Локальный DNS и DHCP |
| Внутр. VLAN | RT1 / RT2 (input) | UDP 123 | v4, v6 | Разрешить | Локальный NTP |
| Все интерфейсы | RT и транзит | ICMP; ICMPv6 (RFC 4890) | v4, v6 | Разрешить | NDP, PMTUD (MTU 1 400) |
| VLAN 10, 20 | WAN (`ether1`) | TCP 80 | v4, v6 | Разрешить | Internet строго по HTTP |
| VLAN 10 обоих зд. | FS1 (`10.1.0.66`, `::10`) | TCP 445 | v4, v6 | Разрешить | Файлы по SMB 3 |
| VLAN 10 своего зд. | PR1 / PR2 своего зд. | TCP 9100, 631, 515 | v4, v6 | Разрешить | Локальная печать |
| PC1 (`10.1.0.34`) | VLAN 99 обоих зд. | TCP 22, 443, 8291; UDP 161 | IPv4 | Разрешить | Управление RT, SW, AP |
| PC1 (`10.1.0.34`) | FS1 (`10.1.0.66`) | TCP 5000, 5001; ICMP | IPv4 | Разрешить | DSM только с PC1 |
| VLAN 10, 20 | Любой (>60 SYN/узел) | TCP (SYN) | v4, v6 | Отбросить | Защита от DoS |
| Остальной трафик | Любой | Любой | v4, v6 | Отбросить | Запрет HTTPS, изол. V20 |

Требование «только HTTP» [@rfc9110] выполняется строго: из VLAN 10 и 20 к WAN открыт только `TCP/80` (IPv4/IPv6), а DNS идёт через маршрутизатор (перекрывает DNS-туннели и DoH). Следствие – недоступность HTTPS-сайтов (`TCP/443`), QUIC и онлайн-обновлений ОС/антивируса. Для безопасного сопровождения предусмотрены офлайн-пакеты через служебную папку на FS1 либо (по решению руководства) адресное исключение `TCP/443` только на серверы обновлений.

На RT1/RT2 включены `tcp-syncookies`, `rp-filter=strict`, лимит ICMP (5 пак./с) и предел 60 новых TCP SYN на хост. На SW1/SW2 работают `storm-control` (5 % на портах ПК, 10 % на ТД), RSTP с BPDU Guard, ограничение MAC (1 на порт доступа, 32 на ТД) и `shutdown` пустых портов. На AP1/AP2 включены WPA2/WPA3-Personal и изоляция клиентов (Client Isolation). Службы управления переведены на SSHv2, WinBox, HTTPS и SNMPv3 (Telnet, HTTP, FTP и `admin` отключены); шкафы запираются. На FS1 отключены гостевой доступ, SMB 1, QuickConnect и UPnP, включены шифрование SMB 3, квоты, ежедневные снимки Btrfs и еженедельный бэкап на внешний USB-диск. Схемы политики firewall и инкапсуляции GRE/IPsec показаны на рисунках {fig:s3_firewall} и {fig:s3_gre_ipsec}.

Рисунок[s3_firewall]: Схема политики межсетевого экрана (stateful firewall IPv4 и IPv6) | images/fig_3_4_firewall.png

Рисунок[s3_gre_ipsec]: Инкапсуляция пакета в туннеле GRE поверх IPsec и расчёт MTU | images/fig_3_3_gre_ipsec.png

## Конфигурирование оборудования

Полные листинги конфигураций RT1, RT2, SW1 и SW2 (1 145 строк) вынесены в приложение {app:CFG} (отдельный документ `ГУИР.400201.004 Д2`). Далее показаны ключевые фрагменты команд, сводные таблицы параметров AP1/AP2 и FS1 и порядок настройки принтеров и ПК.

### Маршрутизатор RT1

Настройка MikroTik hEX refresh выполнена в RouterOS 7 [@ros7_firewall; @ros7_ipsec; @ros7_nd; @ros7_ntp]: отключены `ether3–ether5`, на `ether2` созданы VLAN 10, 20, 30, 40, 99, подняты DHCP (`static-only` для PC1–PC5, пул `10.1.0.2–30` для Wi-Fi), локальные DNS и NTP [@rfc5905], объявления `/ipv6 nd` с RDNSS (`accept-router-advertisements=no`). В туннеле `gre-nio` [@rfc2784] обязателен флаг `allow-fast-path=no` (иначе пакеты обходят IPsec), а MTU 1 400 байт учитывает заголовки IP (20 Б), GRE (4 Б) и ESP/AES-GCM (до 58 Б) [@rfc4303]. Шифрование работает по IPsec IKEv2 [@rfc7296] в транспортном режиме (`tunnel=no`, `auth-algorithms=""` для AEAD GCM):

```code
/interface gre add allow-fast-path=no keepalive=10s,5 mtu=1400 name=gre-nio \
    local-address=203.0.113.2 remote-address=198.51.100.2
/ip ipsec profile add dh-group=modp2048 enc-algorithm=aes-256 hash-algorithm=sha256 name=prof-nio
/ip ipsec proposal add auth-algorithms="" enc-algorithms=aes-256-gcm,aes-128-gcm \
    lifetime=1h name=prop-nio pfs-group=modp2048
/ip ipsec peer add address=198.51.100.2/32 exchange-mode=ike2 local-address=203.0.113.2 \
    name=peer-rt2 profile=prof-nio
/ip ipsec policy add dst-address=198.51.100.2/32 peer=peer-rt2 proposal=prop-nio \
    protocol=gre src-address=203.0.113.2/32 tunnel=no
```

Правило FastTrack не используется (оно обходит IPsec; без него hEX refresh пропускает 1 430,3 Мбит/с с 25 правилами [@mikrotik_hex_refresh]). В NAT указано `ipsec-policy=out,none`, чтобы не транслировать трафик туннеля; в IPv6 разрешены обязательные ICMPv6 по RFC 4890 [@rfc4890] (Packet Too Big и NDP с `hop-limit=255`). Ключевые правила HTTP-only и NAT (полный скрипт `RT1.rsc` – в `Д2`):

```code
/ip firewall filter
add action=accept chain=forward connection-state=established,related,untracked
add action=drop chain=forward connection-limit=60,32 connection-state=new \
    in-interface-list=LAN_CLIENTS protocol=tcp tcp-flags=syn
add action=accept chain=forward dst-port=80 in-interface-list=LAN_CLIENTS out-interface=ether1 protocol=tcp
add action=accept chain=forward dst-address-list=NAS dst-port=445 out-interface=vlan40-srv protocol=tcp
add action=drop chain=forward
/ip firewall nat add action=src-nat chain=srcnat ipsec-policy=out,none out-interface=ether1 \
    src-address=10.1.0.0/24 to-addresses=203.0.113.2
/ipv6 firewall filter
add action=accept chain=forward icmp-options=2:0-255 protocol=icmpv6
add action=accept chain=forward dst-port=80 in-interface-list=LAN_CLIENTS out-interface=ether1 protocol=tcp
add action=drop chain=forward
```

Завершается настройка отключением Telnet/FTP/WWW/API, ограничением SSH и WinBox адресом `10.1.0.34/32` и созданием `netadmin` вместо `admin`.

### Маршрутизатор RT2

Конфигурация RT2 (полный скрипт `RT2.rsc` – в `Д2`) повторяет RT1 с пятью отличиями: на `ether2` созданы 4 VLAN (без VLAN 40); WAN имеет адреса `198.51.100.2/30` и `2001:db8:ff02::2/64`, локальные сети – из `10.2.0.0/24` и `2001:db8:2200::/56`; туннель `gre-nio` зеркален (`172.16.0.2/30`, `fd00:4e49:4f::2/64`, маршруты к зданию 1); в `dhcp-pc` задано 7 привязок `PC6–PC12` (`10.2.0.34–40`); SMB-трафик к FS1 уходит в `gre-nio`, а управление с PC1 (`10.1.0.34`) к RT2/SW2/AP2 принимается со стороны `gre-nio`.

### Коммутаторы SW1 и SW2

Настройка TP-Link TL-SG2016P выполнена в JetStream CLI [@tplink_jetstream_cli]: заданы NTP, `netadmin` (удалён `admin`), SSHv2, HTTPS, SNMPv3, RSTP, LLDP, отключены Telnet и HTTP; управление перенесено на `interface vlan 99` (`10.1.0.50/29` и `10.2.0.50/29`), VLAN 1 снят со всех портов. Фрагмент настройки портов `SW1` (полные `SW1.cfg` и `SW2.cfg` – в `Д2`):

```code
interface gigabitEthernet 1/0/1          ! AP1 (XS6): PoE+, V99 untag, V20 tag
 switchport mode general
 switchport general allowed vlan 99 untagged
 switchport general allowed vlan 20 tagged
 switchport pvid 99
 power inline supply enable
 power inline priority high
 mac address-table max-mac-count max-number 32 status drop mode dynamic
 spanning-tree bpduguard
interface range gigabitEthernet 1/0/9-15 ! Резервные порты отключены
 shutdown
interface gigabitEthernet 1/0/16         ! Trunk к RT1 ether2
 switchport mode general
 switchport general allowed vlan 10,20,30,40,99 tagged
```

На портах доступа `G2–G8` отключено PoE, выставлен лимит 1 MAC, `portfast`, `bpduguard` и `storm-control 5 %`. На `SW2` отсутствует VLAN 40, `G2–G8` отданы `PC6–PC12`, `G9` – `PR2`, `G10–G15` отключены, `G16` тегирует VLAN 10, 20, 30, 99.

### Точки доступа AP1 и AP2

Точки TP-Link EAP613 настраиваются автономно через HTTPS [@tplink_eap613_ug] с включённой опцией Layer-3 Accessibility (для управления с PC1 через маршрутизатор). Каналы 1 (2,4 ГГц) и 36 (5 ГГц) одинаковы, так как здания удалены на 5 км. Параметры сведены в таблицу {tab:s3_ap_cfg}.

Таблица[s3_ap_cfg]: Параметры настройки точек доступа AP1 и AP2
| Параметр | AP1 (здание 1) | AP2 (здание 2) |
|---|---|---|
| Режим управления | Standalone HTTPS, L3 | Standalone HTTPS, L3 |
| IPv4 (VLAN 99 untag) | 10.1.0.51/29 (gw .49) | 10.2.0.51/29 (gw .49) |
| Питание | PoE+ 802.3at, SW1 G1 | PoE+ 802.3at, SW2 G1 |
| SSID → VLAN | NIO-Staff → VLAN 20 | NIO-Staff → VLAN 20 |
| Защита | WPA2/WPA3, Isolation | WPA2/WPA3, Isolation |
| Каналы (ширина) | 2,4: 1 (20); 5: 36 (40) | 2,4: 1 (20); 5: 36 (40) |
| Мощность / ЭИИМ | 18 + 5 = 23 дБм | 18 + 5 = 23 дБм |
| NTP (UTC+03:00) | 10.1.0.49 (RT1) | 10.2.0.49 (RT2) |

### Файловый сервер FS1

Synology DS223j под DSM 7.2+ [@synology_dsm_doc] разворачивается в RAID 1 (Btrfs); встроенный firewall дублирует правила RT1 (SMB 3 только из VLAN 10 обоих зданий, порты 5000/5001 только с PC1). Параметры сведены в таблицу {tab:s3_nas_cfg}.

Таблица[s3_nas_cfg]: Параметры настройки файлового сервера FS1
| Параметр | Настроенное значение |
|---|---|
| Массив и ФС | RAID 1 (2×4 ТБ, ~3,6 ТиБ), Btrfs, проверка раз в кв. |
| Сеть (VLAN 40) | 10.1.0.66/29 (gw .65); 2001:db8:1100:40::10/64 |
| Файловый доступ | SMB 2/3 с шифрованием; SMB 1, FTP, AFP, NFS выкл. |
| Папки и квоты | «Обмен» (1 000 ГБ); «Личные/<фамилия>» (150 ГБ) |
| Учётные записи | admin/guest выкл.; nasadmin + 12 учётных записей |
| Снапшоты Btrfs | ежедневно в 22:00 (14 суточных, 4 недельных) |
| Внешний бэкап | Hyper Backup еженедельно на внешний USB-диск |
| Управление и ИБП | HTTPS 5001 с PC1; QuickConnect выкл.; USB к UPS1 |

### Принтеры PR1, PR2 и рабочие станции PC1–PC12

У Pantum CP1100DN модуль Wi-Fi аппаратно отсутствует [@pantum_cp1100dn]. На PR1 (`10.1.0.58/29`, `:1100:30::10/64`) и PR2 (`10.2.0.58/29`, `:2200:30::10/64`) отключаются DHCP, WSD, Bonjour и SNMP-запись, задаётся пароль администратора, оставляются порты RAW (9100), IPP (631) и LPD (515).

Рабочие станции PC1–PC12 (ОС семейства Linux или Windows 11 Pro) получают IPv4 по DHCP (привязка по MAC) и IPv6 по SLAAC + RDNSS. Сетевые папки подключаются по `\\10.1.0.66\Обмен` и `\\10.1.0.66\Личные\<фамилия>`, локальный принтер – по TCP/IP (RAW 9100, PCL6). На PC1 установлены WinBox и OpenSSH.

## Описание функциональной схемы

Функциональная схема СКС (`ГУИР.400201.004 С2`, приложение {app:C2}, формат А3) повторяет позиционирование структурной схемы (слева – здание 2, справа – здание 1, сверху по центру – Internet и туннель `gre-nio`) и детализирует её до моделей, портов, VLAN, розеток и адресов IPv4/IPv6. Позиционные обозначения (`RT1–RT2`, `SW1–SW2`, `AP1–AP2`, `FS1`, `PR1–PR2`, `PC1–PC12`, `XS1–XS20`) согласованы с перечнем ПЭ (приложение {app:PE}) и планами С3 (приложение {app:C3}).

Сплошными линиями показаны медные тракты 1000BASE-T (`ether1` WAN, `ether2–G16` trunk 802.1Q, `G1` PoE+ к потолочным розеткам `XS6`/`XS17`, линии доступа), штрихпунктирной – шифрованный туннель GRE/IPsec поверх Internet (`172.16.0.1/30 ↔ .2/30`), пунктирными – беспроводные каналы Wi-Fi 6 (`NIO-Staff`, VLAN 20) к смартфонам.
