# ССПОиРС — Лабораторные работы № 1–9 (БГУИР, каф. ЭВМ)

Комплект лабораторных работ по дисциплине «Сетевое системное программное обеспечение и распределённые системы» (ЭРУД `SPOLKS E-1572` и методические указания `Споирс_ЛР.pdf`), выполненный на Python 3 с автоматическими проверками, реальными замерами, отчётами по **СТП 01-2024** (`DOCX` + `PDF`) и шпаргалкой к защите [Защита.md](Защита.md).

## 1. Состав лабораторных работ

| ЛР | Каталог | Тема и ключевые механизмы | Отчёт (СТП 01-2024) |
|---|---|---|---|
| **ЛР 1** | `lab1/` | Последовательный TCP-сервер (`ECHO`, `TIME`, `CLOSE`), `UPLOAD`/`DOWNLOAD`, `SO_KEEPALIVE`, докачка, внеполосные данные `MSG_OOB` (`UPLOAD_OOB`/`DOWNLOAD_OOB`) | `lab1/250541_Власов_РЕ_Отчёт_Л1.docx` / `.pdf` |
| **ЛР 2** | `lab2/` | TCP + UDP передача файлов: скользящее окно (`W=256`), выборочные подтверждения SACK, CRC32, ретрансмит, подбор оптимального буфера | `lab2/250541_Власов_РЕ_Отчёт_Л2.docx` / `.pdf` |
| **ЛР 3** | `lab3/` | Однопоточный параллельный TCP-сервер на `select` с квантованием файловых сессий по 64 КБ | `lab3/250541_Власов_РЕ_Отчёт_Л3.docx` / `.pdf` |
| **ЛР 4** | `lab4/` | Параллельный UDP-сервер (вариант 4: поток на клиентскую сессию + `MSG_PEEK` на общем сокете) | `lab4/250541_Власов_РЕ_Отчёт_Л4.docx` / `.pdf` |
| **ЛР 5** | `lab5/` | Raw-сокеты ICMP/IP: параллельный `ping` (`MSG_PEEK`), `traceroute` (TTL, `Time Exceeded` / `Echo Reply` / `Host Unreachable`), 4-узловой Linux Docker-стенд + `tcpdump`/`tshark` + защитный аудит Smurf | `lab5/250541_Власов_РЕ_Отчёт_Л5.docx` / `.pdf` |
| **ЛР 6** | `lab6/` | Одноранговый UDP-чат: Broadcast + Multicast, автоопределение IP/маски/broadcast (`ctypes getifaddrs`), список IP участников, `/leave`, `/join`, принудительное `/ignore` | `lab6/250541_Власов_РЕ_Отчёт_Л6.docx` / `.pdf` |
| **ЛР 7** | `lab7/` | MPI (`mpi4py` + OpenMPI): парные блокирующие (`Send`/`Recv`) и неблокирующие (`Isend`/`Irecv`/`Waitall`) операции умножения матриц `N ≥ 1000` | `lab7/250541_Власов_РЕ_Отчёт_Л7.docx` / `.pdf` |
| **ЛР 8** | `lab8/` | MPI: коллективные операции (`Bcast`, `Scatterv`, `Gatherv`) и произвольное число случайных групп (`MPI.Group` + `Create_group`) | `lab8/250541_Власов_РЕ_Отчёт_Л8.docx` / `.pdf` |
| **ЛР 9** | `lab9/` | MPI-IO (`MPI.File.Open`, `Read_at_all`, `Write_at_all`): параллельное чтение 2 матриц из файлов и запись результатов в файлы групп | `lab9/250541_Власов_РЕ_Отчёт_Л9.docx` / `.pdf` |

> **Примечание по ЛР 5 (Smurf):** из соображений информационной безопасности функциональный код подмены IP-адреса источника для генерации атаки в проект не включался; реализованы параллельный `ping`, `traceroute`, захват/разбор `.pcap` через `tshark` и защитный аудит параметров ядра ОС (`lab5/inspector.py`), а теоретический разбор механизма Smurf и мер противодействия (RFC 2644, BCP 38, `icmp_echo_ignore_broadcasts`) приведён в отчёте ЛР 5 и [Защита.md](Защита.md).

## 2. Подготовка окружения (macOS / Linux)

```bash
# Установка OpenMPI (macOS)
brew install open-mpi

# Виртуальное окружение Python
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## 3. Быстрая локальная проверка всех работ

```bash
# ЛР 1–4 (сокетные серверы + докачка + скорость UDP/TCP + select + MSG_PEEK)
python3 scripts/autocheck_demo.py --labs 1,2,3,4

# Полный сбор замеров ЛР 1–4 (включая MSG_OOB в ЛР 1 и sweep буферов ЛР 2)
.venv/bin/python scripts/bench_l1_l4.py

# ЛР 5 (4-узловая Linux Docker-сеть: parallel ping + traceroute + tcpdump/tshark)
.venv/bin/python lab5/run_docker_demo.py

# ЛР 6 (3 узла Broadcast + Multicast + /leave + /ignore)
.venv/bin/python lab6/run_demo.py

# ЛР 7–9 (реальные прогоны под OpenMPI)
.venv/bin/python lab7/run_bench.py
.venv/bin/python lab8/run_bench.py
.venv/bin/python lab9/run_bench.py

# Единая сквозная проверка ЛР 1–9
.venv/bin/python scripts/autocheck_demo.py --labs 1,2,3,4,5,6,7,8,9
```

## 4. Демонстрация на 2+ машинах в реальной сети

### ЛР 1–4 (сервер + клиент)
На машине сервера:
```bash
cd lab1 && python3 server.py 0.0.0.0 50505
cd lab2 && python3 server.py 0.0.0.0 50505
cd lab3 && python3 server.py 0.0.0.0 50500
cd lab4 && python3 server.py 0.0.0.0 50500
```
На машине клиента (передавать реальный IP сервера в локальной сети, например `192.168.1.2`):
```bash
python3 scripts/autocheck_demo.py --labs 1 --host <SERVER_IP> --port 50505
python3 scripts/autocheck_demo.py --labs 2 --host <SERVER_IP> --port 50505 --lab1-tcp-port 50506
python3 scripts/autocheck_demo.py --labs 3 --host <SERVER_IP> --port 50500
python3 scripts/autocheck_demo.py --labs 4 --host <SERVER_IP> --port 50500
```
Для ЛР 1 дополнительно на защите показать `nmap <SERVER_IP> -p 50505` со второй машины и `netstat -anp tcp` на сервере; в интерактивном клиенте `lab1/client.py` доступны команды `UPLOAD_OOB` и `DOWNLOAD_OOB`.

### ЛР 5 (Linux с `sudo` / `CAP_NET_RAW`)
```bash
sudo python3 lab5/main.py ping 192.168.1.1 192.168.1.10 --count 5
sudo python3 lab5/main.py traceroute 8.8.8.8 1.1.1.1 --max-hops 15
python3 lab5/main.py audit --pcap lab5/results/icmp_capture.pcap
```

### ЛР 6 (интерактивный одноранговый чат на 2+ машинах)
```bash
python3 lab6/main.py --list-ifaces
python3 lab6/main.py --name node1 --mode both
# В чате: /peers, /ifaces, /leave, /join, /mode broadcast|multicast|both, /ignore <ip>, /unignore <ip>
```

### ЛР 7–9 (OpenMPI)
```bash
mpiexec -n 4 .venv/bin/python lab7/main.py --size 1280 --tiles 4 --repeats 3
mpiexec -n 6 .venv/bin/python lab8/main.py --size 1280 --groups 2 --seed 303
mpiexec -n 6 .venv/bin/python lab9/main.py --size 1280 --groups 2 --seed 303 --keep-files
```

## 5. Пересборка схем, графиков и отчётов (СТП 01-2024)

```bash
.venv/bin/python tools/gost_diagrams.py
.venv/bin/python tools/report_figures.py
.venv/bin/python tools/build_reports.py --labs 1,2,3,4,5,6,7,8,9
```

Скрипт `tools/build_reports.py` выполняет многопроходную сборку с расчётом точных номеров страниц через LibreOffice Writer (`soffice`) и `pypdf`, экспортирует `.docx` и `.pdf` в каждый каталог `labN/` и прогоняет автоматический нормоконтроль СТП 01-2024 (поля `3,0/1,5/2,0/2,0 см`, Times New Roman `14 пт`, отсутствие юникодных индексов, длинных тире и нарушений порядка ссылок).
