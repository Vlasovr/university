import os
import select
import time
import netio
import socket
import cnsl
import shlex
import netstat
import bytes
from typing import Dict
from cnsl import LogTag
from neterror import CommandCancel
from neterror import ServerError
from  neterror import ConnectionClosed
from pogress_tracker import ProgressTracker

DEFAULT_CHUNK_SIZE = 8192
FILES_DIR = "files"
UNCONFIRMED_FILENAME= "Неподтвержденный-файл"
LAST_UPLOAD_SESSION: Dict[str, dict] | None = None
class UploadSessionKeys:
    IP = 'ip'
    FILENAME = 'filename'
    FILE_SIZE = 'file_size'
    RECEIVED = 'received'

os.makedirs(FILES_DIR, exist_ok=True)

def clear_last_session():
    global LAST_UPLOAD_SESSION
    try:
        filepath = os.path.join(FILES_DIR, UNCONFIRMED_FILENAME)
        if os.path.exists(filepath):
            os.remove(filepath)
    except OSError as e:
        cnsl.log(LogTag.ERROR, f"Ошибка при удалении временного файла: {e}")
    LAST_UPLOAD_SESSION = None

def prepare_load(conn, tracker: ProgressTracker, byte_count, file_size):
    conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    tracker.bytes = byte_count
    tracker.start(file_size)

def end_load(conn, tracker: ProgressTracker):
    tracker.stop()
    conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)

def start_new_session(ip, filename, file_size):
    global LAST_UPLOAD_SESSION
    LAST_UPLOAD_SESSION = {
        UploadSessionKeys.IP: ip,
        UploadSessionKeys.FILENAME: filename,
        UploadSessionKeys.FILE_SIZE: file_size,
        UploadSessionKeys.RECEIVED: 0
    }

def is_same_client(ip):
    global LAST_UPLOAD_SESSION
    return LAST_UPLOAD_SESSION and LAST_UPLOAD_SESSION[UploadSessionKeys.IP] == ip

def prepare_new_client(ip):
    if not is_same_client(ip):
        clear_last_session()

def get_received_size(ip, filename, file_size):
    global LAST_UPLOAD_SESSION
    if LAST_UPLOAD_SESSION:
        if (LAST_UPLOAD_SESSION[UploadSessionKeys.IP] == ip and
        LAST_UPLOAD_SESSION[UploadSessionKeys.FILENAME] == filename and
        LAST_UPLOAD_SESSION[UploadSessionKeys.FILE_SIZE] == file_size):
            return LAST_UPLOAD_SESSION[UploadSessionKeys.RECEIVED]
    return 0

def prepare_file(filepath, offset):
    mode = 'r+b' if os.path.exists(filepath) else 'wb'
    file = open(filepath, mode)
    file.seek(offset)
    return file

def finalize_download(temp_path, final_path):
    os.rename(temp_path, final_path)
    global LAST_UPLOAD_SESSION
    LAST_UPLOAD_SESSION = None

def validate_upload_command(message):
    try:
        parts = shlex.split(message)
        if len(parts) not in (2, 3):
            return None, None, "Неверный формат. Используйте: UPLOAD [имя_файла] \"путь-к-файлу\""
        if len(parts) == 3:
            _, filename, filepath = parts
        else:
            _, filepath = parts
            filename = os.path.basename(filepath.rstrip("/\\"))
        if not os.path.isfile(filepath):
            return None, None, f"Файл по пути '{filepath}' не найден."
        return filename, filepath, None
    except ValueError as e:
        return None, None, f"Ошибка разбора команды: {e}"

def validate_download_command(message):
    parts = shlex.split(message)
    if len(parts) not in (2, 3):
        return None, None, "Неверный формат. Используйте: DOWNLOAD [имя_файла] \"путь-к-файлу-на-сервере\""
    if len(parts) == 3:
        _, filename, filepath = parts
    else:
        _, filepath = parts
        filename = os.path.basename(filepath.rstrip("/\\"))
    create_result = can_create_file(filename)
    if create_result != netstat.OK:
        return None, None, create_result
    return filename, filepath, None

def can_create_file(filename):
    try:
        filepath = os.path.join(FILES_DIR, filename)
        with open(filepath, "x"):
            pass
        os.remove(filepath)
        return netstat.OK
    except FileExistsError:
        return "Файл с таким названием уже существует"
    except PermissionError:
        return "Нет прав для создания файла"
    except OSError as e:
        return f"Невозможно создать файл: {e.strerror}"

def can_open_file(filepath, mode):
    try:
        with open(filepath, mode):
            pass
        return netstat.OK
    except FileExistsError:
        return "Файл с таким названием уже существует"
    except PermissionError:
        return "Нет прав на доступ к файлу"
    except OSError as e:
        return f"Не удалось открыть файл: {e.strerror}"


def handle_sever_download(conn, filepath, use_oob=False):
    if not os.path.dirname(filepath):
        filepath = os.path.join(FILES_DIR, filepath)
    if not os.path.isfile(filepath):
        netstat.send_status(conn, f"Файл по пути '{filepath}' не найден.")
        return
    filename = os.path.basename(filepath)
    status = can_open_file(filepath, "rb")
    netstat.send_status(conn, status)
    if status == netstat.OK:
        return upload(conn, filepath, filename, use_oob=use_oob)


def handle_sever_upload(conn, filename, use_oob=False):
    status = can_create_file(filename)
    netstat.send_status(conn, status)
    if status == netstat.OK:
        return download(conn, filename, use_oob=use_oob)

def handle_client_upload(conn, message, use_oob=False):
    filename, filepath, error = validate_upload_command(message)
    if error:
        cnsl.log(LogTag.ERROR, error)
        raise CommandCancel
    status = can_open_file(filepath, "r+b")
    if status != netstat.OK:
        cnsl.log(LogTag.ERROR, status)
        raise CommandCancel
    cmd = netio.Commands.UPLOAD_OOB if use_oob else netio.Commands.UPLOAD
    netio.w_line(conn, f"{cmd} {filename}")
    status = netstat.get_status(conn)
    if status != netstat.OK:
        if status == netstat.CONNECTION_CLOSED:
            raise ConnectionClosed
        print(f"⏺ Ошибка: {status}")
        raise ServerError
    filename = os.path.basename(filepath.rstrip("/\\"))
    upload(conn, filepath, filename, use_oob=use_oob)

def handle_client_download(conn, message, use_oob=False):
    filename, filepath, error = validate_download_command(message)
    if error:
        cnsl.log(LogTag.ERROR, error)
        raise CommandCancel
    cmd = netio.Commands.DOWNLOAD_OOB if use_oob else netio.Commands.DOWNLOAD
    netio.w_line(conn, f"{cmd} {filepath}")
    status = netstat.get_status(conn)
    if status != netstat.OK:
        if status == netstat.CONNECTION_CLOSED:
            raise ConnectionClosed
        print(f"⏺ Ошибка: {status}")
        raise ServerError
    download(conn, filename, use_oob=use_oob)


def _poll_oob_byte(conn, received, oob_marks):
    prev_timeout = conn.gettimeout()
    try:
        conn.settimeout(0.0)
        urgent = conn.recv(1, socket.MSG_OOB)
    except (BlockingIOError, OSError):
        return False
    finally:
        conn.settimeout(prev_timeout)
    if urgent:
        mark = urgent[0]
        oob_marks.append((mark, received))
        cnsl.log(LogTag.INFO, f"[OOB-RX] Срочный байт: {mark}% | принято обычных байт (без OOB): {received}")
        return True
    return False


def receive_file_chunks_oob(file, conn, total_size, tracker: ProgressTracker):
    bytes_left = total_size - tracker.bytes
    received = tracker.bytes
    oob_marks = []
    timeout = conn.gettimeout() or 30.0
    oob_watch = True
    while bytes_left > 0:
        xlist = [conn] if oob_watch else []
        rready, _, xready = select.select([conn], [], xlist, timeout)
        if not rready and not xready:
            raise socket.timeout("Превышено время ожидания данных (OOB)")
        if xready:
            _poll_oob_byte(conn, received, oob_marks)
            oob_watch = False
        if rready:
            to_read = min(DEFAULT_CHUNK_SIZE, bytes_left)
            chunk = conn.recv(to_read)
            if not chunk:
                return False, oob_marks
            file.write(chunk)
            received += len(chunk)
            bytes_left -= len(chunk)
            LAST_UPLOAD_SESSION[UploadSessionKeys.RECEIVED] = received
            tracker.bytes = received
            oob_watch = True
    try:
        _, _, xready = select.select([], [], [conn], 0.02)
        if xready:
            _poll_oob_byte(conn, received, oob_marks)
    except (OSError, ValueError):
        pass
    return bytes_left == 0, oob_marks


def receive_file_chunks(file, conn, total_size, tracker: ProgressTracker):
    bytes_left = total_size - tracker.bytes
    received = tracker.bytes
    while bytes_left > DEFAULT_CHUNK_SIZE:
        chunk = netio.r_exact(conn, DEFAULT_CHUNK_SIZE)
        if not chunk:
            return False
        file.write(chunk)
        received += len(chunk)
        bytes_left -= len(chunk)
        LAST_UPLOAD_SESSION[UploadSessionKeys.RECEIVED] = received
        tracker.bytes = received

    if 0 < bytes_left <= DEFAULT_CHUNK_SIZE:
        chunk = netio.r_exact(conn, bytes_left)
        if chunk:
            file.write(chunk)
            received += len(chunk)
            bytes_left -= len(chunk)
            LAST_UPLOAD_SESSION[UploadSessionKeys.RECEIVED] = received
            tracker.bytes = received

    return bytes_left == 0

def send_file_chunks(file, conn, chunk_size, file_size, tracker: ProgressTracker, use_oob=False):
    bytes_sent = tracker.bytes
    oob_sent = 0
    next_mark_pct = 20
    while bytes_sent < file_size:
        chunk = file.read(chunk_size)
        if not chunk:
            break
        netio.w_data(conn, chunk)
        bytes_sent += len(chunk)
        tracker.bytes = bytes_sent
        if use_oob and file_size > 0:
            pct = int((bytes_sent * 100) // file_size)
            if pct >= next_mark_pct:
                mark = min(100, max(1, pct))
                try:
                    conn.send(mark.to_bytes(1, "big"), socket.MSG_OOB)
                    oob_sent += 1
                    cnsl.log(LogTag.INFO, f"[OOB-TX] Срочный байт: {mark}% | передано обычных байт (без OOB): {bytes_sent}")
                except OSError:
                    pass
                next_mark_pct += 20

    return bytes_sent >= file_size, oob_sent

def download(conn, filename, use_oob=False):
    netio.w_long(conn, DEFAULT_CHUNK_SIZE)
    file_size = netio.r_long(conn)
    if not file_size:
        msg = "Не удалось получить размер файла"
        cnsl.log(LogTag.INFO, msg)
        return msg
    ip = conn.getpeername()[0]
    received = get_received_size(ip, filename, file_size)
    start_size = received

    if received != 0:
        cnsl.log(LogTag.INFO, f"Возобновление загрузки файла {filename}")
    else:
        clear_last_session()
        start_new_session(ip, filename, file_size)
        cnsl.log(LogTag.INFO, f"Начало загрузки файла {filename}")

    filepath = os.path.join(FILES_DIR, UNCONFIRMED_FILENAME)
    final_path = os.path.join(FILES_DIR, filename)
    start_time = time.time()
    netio.w_long(conn, received)

    tracker = ProgressTracker()
    oob_marks = []
    prepare_load(conn, tracker, received, file_size)
    try:
        with prepare_file(filepath, received) as file:
            if use_oob:
                success, oob_marks = receive_file_chunks_oob(file, conn, file_size, tracker)
            else:
                success = receive_file_chunks(file, conn, file_size, tracker)
    finally:
        end_load(conn, tracker)

    if success:
        finalize_download(filepath, final_path)
        speed = bytes.calculate_speed(start_time, time.time(), file_size - start_size)
        oob_suffix = f" | OOB-меток принято: {len(oob_marks)}" if use_oob else ""
        result_str = f"Файл {filename} успешно загружен. Скорость: {speed}{oob_suffix}"
        cnsl.log(LogTag.SUCCESS, f"{result_str}")
    else:
        result_str = f"Ошибка при загрузке файла."
        cnsl.log(LogTag.ERROR, f"{result_str}")

    return result_str

def upload(conn, filepath, filename, use_oob=False):
    chunk_size = netio.r_long(conn)
    if chunk_size is None:
        msg = f"Не удалось получить размер чанка."
        cnsl.log(LogTag.INFO, msg)
        return msg
    file_size = os.path.getsize(filepath)
    netio.w_long(conn, file_size)
    bytes_sent = netio.r_long(conn)
    if bytes_sent is None:
        msg = f"Не удалось получить количество переданых данных."
        cnsl.log(LogTag.INFO, msg)
        return msg
    cnsl.log(LogTag.INFO, f"Отправка файла '{filename}' ({bytes.human_readable_size(file_size-bytes_sent)})...")
    start_time = time.time()
    start_offset = bytes_sent

    tracker = ProgressTracker()
    oob_sent = 0
    prepare_load(conn, tracker, bytes_sent, file_size)
    try:
        with prepare_file(filepath, start_offset) as file:
            success, oob_sent = send_file_chunks(file, conn, chunk_size, file_size, tracker, use_oob=use_oob)
    finally:
        end_load(conn, tracker)

    if success:
        speed = bytes.calculate_speed(start_time, time.time(), file_size - start_offset)
        oob_suffix = f" | OOB-меток отправлено: {oob_sent}" if use_oob else ""
        result_str = f"Файл {filename} успешно отправлен. Скорость: {speed}{oob_suffix}"
        cnsl.log(LogTag.SUCCESS, f"{result_str}")
    else:
        result_str = f"Не удалось прочитать данные из файла."
        cnsl.log(LogTag.ERROR, f"{result_str}")
    return result_str
