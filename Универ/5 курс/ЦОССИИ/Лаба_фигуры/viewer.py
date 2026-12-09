"""Локальный веб-просмотрщик «До / После» для лабораторной по распознаванию фигур.

Запуск из PyCharm (конфигурация viewer) или терминала:
    python viewer.py

Сервер слушает только 127.0.0.1 и использует исключительно стандартную библиотеку Python
плюс существующий конвейер shapes/*. Результаты в папке results/ не перезаписываются.
"""
import argparse
import atexit
from collections import OrderedDict
from email.parser import BytesParser
from email.policy import default as email_policy
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import os
import shutil
import socket
import sys
import tempfile
import threading
import urllib.parse
import uuid
import webbrowser

import cv2
import matplotlib
import numpy as np

matplotlib.use("Agg")

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from shapes import baseline  # noqa: E402
from shapes import config as C  # noqa: E402
from shapes import visualization as V  # noqa: E402
from shapes.classifier import classify  # noqa: E402
from shapes.pipeline import detect  # noqa: E402

DATA_DIR = os.path.realpath(os.path.join(ROOT, "..", "датасет"))
RESULTS_DIR = os.path.realpath(os.path.join(ROOT, "results"))
LABELS_PATH = os.path.join(ROOT, "labels.json")
RESULTS_JSON = os.path.join(RESULTS_DIR, "results.json")
UI_INDEX = os.path.join(ROOT, "ui", "index.html")

ALLOWED_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
MAX_UPLOAD_BYTES = 30 * 1024 * 1024
MAX_SAVED_RUNS = 10

RUN_LOCK = threading.Lock()
RUNS_BASE = os.path.realpath(tempfile.mkdtemp(prefix="shapes_viewer_"))
RUNS: OrderedDict[str, dict] = OrderedDict()
atexit.register(lambda: shutil.rmtree(RUNS_BASE, ignore_errors=True))

RUN_FILES = {
    "original": "original.jpg",
    "annotated": "annotated.jpg",
    "no_bg": "no_bg.jpg",
    "debug": "debug.png",
    "spectra": "spectra.png",
}


def _safe_child(base_dir: str, rel_path: str) -> str | None:
    """Возвращает реальный путь внутри base_dir или None при попытке выйти за её пределы."""
    rel = urllib.parse.unquote(rel_path).lstrip("/")
    if not rel or "\x00" in rel or "\\" in rel:
        return None
    candidate = os.path.realpath(os.path.join(base_dir, rel))
    try:
        if os.path.commonpath([base_dir, candidate]) != base_dir:
            return None
    except ValueError:
        return None
    if candidate == base_dir or not os.path.isfile(candidate):
        return None
    return candidate


def _save_jpg(path: str, bgr: np.ndarray, quality: int = 92) -> None:
    ok, buf = cv2.imencode(".jpg", bgr, [cv2.IMWRITE_JPEG_QUALITY, quality])
    if not ok:
        raise RuntimeError("Не удалось закодировать изображение в JPEG.")
    with open(path, "wb") as f:
        f.write(buf.tobytes())


def _load_duplicates() -> dict[str, str]:
    if not os.path.isfile(LABELS_PATH):
        return {}
    try:
        with open(LABELS_PATH, encoding="utf-8") as f:
            return dict(json.load(f).get("_duplicates", {}))
    except (OSError, json.JSONDecodeError):
        return {}


def _load_cached_results() -> dict[str, list[dict]]:
    if not os.path.isfile(RESULTS_JSON):
        return {}
    try:
        with open(RESULTS_JSON, encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _list_dataset_names() -> list[str]:
    if not os.path.isdir(DATA_DIR):
        return []
    names = []
    for entry in sorted(os.listdir(DATA_DIR)):
        ext = os.path.splitext(entry)[1].lower()
        if ext in ALLOWED_EXTS and os.path.isfile(os.path.join(DATA_DIR, entry)):
            names.append(entry)
    return names


def _count_classes(figures: list[dict]) -> dict[str, int]:
    counts = {"total": len(figures), "circle": 0, "square": 0, "hexagon": 0, "other": 0}
    for item in figures:
        cls = item.get("cls")
        if cls in ("circle", "square", "hexagon"):
            counts[cls] += 1
        else:
            counts["other"] += 1
    return counts


def _media_url(prefix: str, *parts: str) -> str:
    encoded = "/".join(urllib.parse.quote(p, safe="") for p in parts)
    return f"/media/{prefix}/{encoded}"


def _build_dataset_list() -> list[dict]:
    duplicates = _load_duplicates()
    cached = _load_cached_results()
    items = []
    for name in _list_dataset_names():
        figs = cached.get(name, [])
        has_cache = name in cached and os.path.isfile(os.path.join(RESULTS_DIR, name))
        items.append({
            "name": name,
            "duplicate_of": duplicates.get(name),
            "has_cache": has_cache,
            "counts": _count_classes(figs) if has_cache else None,
        })
    return items


def _build_cached_detail(name: str) -> dict | None:
    if name not in _list_dataset_names():
        return None
    duplicates = _load_duplicates()
    canonical = duplicates.get(name, name)
    stem = os.path.splitext(canonical)[0]
    cached = _load_cached_results()
    figures = cached.get(name)

    annotated_exists = os.path.isfile(os.path.join(RESULTS_DIR, name))
    no_bg_exists = os.path.isfile(os.path.join(RESULTS_DIR, "no_bg", name))
    debug_rel = f"debug/{stem}_этапы.png"
    spectra_rel = f"debug/{stem}_спектры.png"
    debug_exists = os.path.isfile(os.path.join(RESULTS_DIR, debug_rel))
    spectra_exists = os.path.isfile(os.path.join(RESULTS_DIR, spectra_rel))

    if figures is None or not annotated_exists:
        return None

    return {
        "name": name,
        "dataset_file": name,
        "duplicate_of": duplicates.get(name),
        "source": "cache",
        "grayscale": False,
        "seconds": None,
        "n_hypotheses": None,
        "counts": _count_classes(figures),
        "figures": figures,
        "images": {
            "original": _media_url("dataset", name),
            "annotated": _media_url("results", name),
            "no_bg": _media_url("results", "no_bg", name) if no_bg_exists else None,
            "debug": _media_url("results", "debug", f"{stem}_этапы.png") if debug_exists else None,
            "spectra": _media_url("results", "debug", f"{stem}_спектры.png") if spectra_exists else None,
        },
    }


def _decode_bgr(raw: bytes) -> np.ndarray | None:
    if not raw:
        return None
    arr = np.frombuffer(raw, dtype=np.uint8)
    bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if bgr is None or bgr.size == 0:
        return None
    return bgr


def _serialize_figures(det, labels: list[str]) -> list[dict]:
    rows = []
    for r, lab in zip(det.figures, labels):
        cx, cy = r.centroid()
        s = r.info["shape"]
        rows.append({
            "cls": lab,
            "cls_ru": C.CLASS_NAMES_RU.get(lab, lab),
            "center_original_px": [round(cx / det.prepared.scale, 1), round(cy / det.prepared.scale, 1)],
            "S4": round(float(s.S[3]), 3),
            "S6": round(float(s.S[5]), 3),
            "template_iou": round(float(s.q), 3),
            "template": s.best,
            "model_support": round(float(r.info["model_support"]), 3),
            "found_in_pass": r.info.get("pass"),
            "baseline_approxPolyDP": baseline.classify_mask(r.mask),
        })
    return rows


def _run_pipeline(bgr: np.ndarray, display_name: str, dataset_file: str | None, grayscale: bool) -> dict:
    if grayscale:
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        bgr = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)

    run_id = uuid.uuid4().hex[:12]
    run_dir = os.path.join(RUNS_BASE, run_id)
    os.makedirs(run_dir, exist_ok=True)
    input_path = os.path.join(run_dir, "input.png")

    try:
        ok, encoded = cv2.imencode(".png", bgr)
        if not ok:
            raise ValueError("Не удалось подготовить входное изображение.")
        with open(input_path, "wb") as f:
            f.write(encoded.tobytes())

        with RUN_LOCK:
            det = detect(input_path, keep_maps=True)
            labels = classify(det.figures).labels if det.figures else []
            figures = _serialize_figures(det, labels)

            orig_path = os.path.join(run_dir, RUN_FILES["original"])
            ann_path = os.path.join(run_dir, RUN_FILES["annotated"])
            nobg_path = os.path.join(run_dir, RUN_FILES["no_bg"])
            dbg_path = os.path.join(run_dir, RUN_FILES["debug"])
            spec_path = os.path.join(run_dir, RUN_FILES["spectra"])

            _save_jpg(orig_path, det.prepared.bgr)
            _save_jpg(ann_path, V.annotate(det.prepared.bgr, det.figures, labels))
            _save_jpg(nobg_path, V.remove_background(det.prepared.bgr, det.figures, labels))
            V.debug_panel(det, labels, dbg_path)
            V.spectra_panel(det, labels, spec_path)

            RUNS[run_id] = {"dir": run_dir}
            while len(RUNS) > MAX_SAVED_RUNS:
                _, evicted = RUNS.popitem(last=False)
                shutil.rmtree(evicted["dir"], ignore_errors=True)
    except Exception:
        shutil.rmtree(run_dir, ignore_errors=True)
        raise
    finally:
        if os.path.exists(input_path):
            os.remove(input_path)

    images = {
        "original": _media_url("run", run_id, "original"),
        "annotated": _media_url("run", run_id, "annotated"),
        "no_bg": _media_url("run", run_id, "no_bg"),
        "debug": _media_url("run", run_id, "debug") if os.path.isfile(dbg_path) else None,
        "spectra": _media_url("run", run_id, "spectra") if os.path.isfile(spec_path) else None,
    }
    return {
        "run_id": run_id,
        "name": display_name,
        "dataset_file": dataset_file,
        "duplicate_of": _load_duplicates().get(dataset_file) if dataset_file else None,
        "source": "live",
        "grayscale": grayscale,
        "seconds": round(float(det.seconds), 2),
        "n_hypotheses": int(det.n_hypotheses),
        "counts": _count_classes(figures),
        "figures": figures,
        "images": images,
    }


def _parse_multipart(content_type: str, body: bytes) -> tuple[bytes | None, str, bool]:
    header = f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode("utf-8", errors="replace")
    msg = BytesParser(policy=email_policy).parsebytes(header + body)
    if not msg.is_multipart():
        return None, "upload.jpg", False
    file_bytes = None
    filename = "upload.jpg"
    grayscale = False
    for part in msg.iter_parts():
        field = part.get_param("name", header="content-disposition")
        if field == "file":
            file_bytes = part.get_payload(decode=True)
            part_name = part.get_filename()
            if part_name:
                filename = os.path.basename(part_name)
        elif field == "grayscale":
            val = (part.get_content() or "").strip().lower()
            grayscale = val in ("1", "true", "yes", "on")
    return file_bytes, filename, grayscale


class ViewerHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args) -> None:
        sys.stderr.write(f"[viewer] {fmt % args}\n")

    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, path: str, content_type: str | None = None) -> None:
        try:
            with open(path, "rb") as f:
                data = f.read()
        except OSError:
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Файл не найден."})
            return
        ctype = content_type or mimetypes.guess_type(path)[0] or "application/octet-stream"
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        parsed = urllib.parse.urlsplit(self.path)
        path = parsed.path

        if path in ("/", "/index.html"):
            self._send_file(UI_INDEX, "text/html; charset=utf-8")
            return

        if path == "/api/dataset":
            self._send_json(HTTPStatus.OK, {"items": _build_dataset_list()})
            return

        if path.startswith("/api/dataset/"):
            name = urllib.parse.unquote(path[len("/api/dataset/"):])
            if "/" in name or name not in _list_dataset_names():
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Кадр не найден в папке датасета."})
                return
            detail = _build_cached_detail(name)
            if detail is None:
                self._send_json(
                    HTTPStatus.NOT_FOUND,
                    {
                        "error": "Готовый результат в папке results/ отсутствует. Нажмите «Пересчитать вживую».",
                        "dataset_file": name,
                        "original": _media_url("dataset", name),
                    },
                )
                return
            self._send_json(HTTPStatus.OK, detail)
            return

        if path.startswith("/media/dataset/"):
            rel = path[len("/media/dataset/"):]
            full = _safe_child(DATA_DIR, rel)
            if not full:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Изображение не найдено."})
                return
            self._send_file(full)
            return

        if path.startswith("/media/results/"):
            rel = path[len("/media/results/"):]
            full = _safe_child(RESULTS_DIR, rel)
            if not full:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Результат не найден."})
                return
            self._send_file(full)
            return

        if path.startswith("/media/run/"):
            parts = [p for p in path[len("/media/run/"):].split("/") if p]
            if len(parts) != 2:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Некорректный путь к файлу запуска."})
                return
            run_id, kind = parts
            fname = RUN_FILES.get(kind)
            with RUN_LOCK:
                meta = RUNS.get(run_id)
            if not fname or not meta:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Временный результат запуска не найден или устарел."})
                return
            full = _safe_child(meta["dir"], fname)
            if not full:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Изображение для этой вкладки отсутствует."})
                return
            self._send_file(full)
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Маршрут не найден."})

    def do_POST(self) -> None:
        parsed = urllib.parse.urlsplit(self.path)
        if parsed.path != "/api/run":
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Маршрут не найден."})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Некорректный заголовок Content-Length."})
            return
        if length <= 0:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Пустой запрос: выберите кадр или файл."})
            return
        if length > MAX_UPLOAD_BYTES:
            self._send_json(
                HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
                {"error": f"Файл слишком большой (максимум {MAX_UPLOAD_BYTES // (1024 * 1024)} МБ)."},
            )
            return

        body = self.rfile.read(length)
        content_type = self.headers.get("Content-Type", "")
        ctype_main = content_type.split(";", 1)[0].strip().lower()

        dataset_file = None
        display_name = "upload.jpg"
        grayscale = False
        bgr = None

        if ctype_main == "application/json":
            try:
                payload = json.loads(body.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Некорректный JSON в запросе."})
                return
            name = str(payload.get("dataset_file", ""))
            grayscale = bool(payload.get("grayscale", False))
            full = _safe_child(DATA_DIR, name)
            if not full or "/" in name:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Указанный кадр не найден в датасете."})
                return
            try:
                with open(full, "rb") as f:
                    bgr = _decode_bgr(f.read())
            except OSError:
                bgr = None
            dataset_file = name
            display_name = name
        elif ctype_main == "multipart/form-data":
            raw, display_name, grayscale = _parse_multipart(content_type, body)
            ext = os.path.splitext(display_name)[1].lower()
            if ext and ext not in ALLOWED_EXTS:
                self._send_json(
                    HTTPStatus.BAD_REQUEST,
                    {"error": f"Формат «{ext}» не поддерживается. Нужен JPG, PNG, WebP или BMP."},
                )
                return
            bgr = _decode_bgr(raw or b"")
        else:
            qs = urllib.parse.parse_qs(parsed.query)
            raw_name = qs.get("filename", ["upload.jpg"])[0]
            display_name = os.path.basename(urllib.parse.unquote(raw_name)) or "upload.jpg"
            grayscale = qs.get("grayscale", ["0"])[0].lower() in ("1", "true", "yes", "on")
            ext = os.path.splitext(display_name)[1].lower()
            if ext and ext not in ALLOWED_EXTS:
                self._send_json(
                    HTTPStatus.BAD_REQUEST,
                    {"error": f"Формат «{ext}» не поддерживается. Нужен JPG, PNG, WebP или BMP."},
                )
                return
            bgr = _decode_bgr(body)

        if bgr is None:
            self._send_json(
                HTTPStatus.BAD_REQUEST,
                {"error": "Не удалось прочитать изображение. Проверьте, что это неповреждённый JPG, PNG, WebP или BMP."},
            )
            return

        try:
            result = _run_pipeline(bgr, display_name, dataset_file, grayscale)
        except Exception as exc:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": f"Ошибка обработки кадра: {exc}"})
            return

        self._send_json(HTTPStatus.OK, result)


def _bind_server(host: str, preferred_port: int) -> ThreadingHTTPServer:
    for port in range(preferred_port, preferred_port + 50):
        try:
            return ThreadingHTTPServer((host, port), ViewerHandler)
        except OSError as exc:
            if exc.errno != socket.errno.EADDRINUSE:
                raise
    return ThreadingHTTPServer((host, 0), ViewerHandler)


def main() -> None:
    parser = argparse.ArgumentParser(description="Локальный просмотрщик «До / После» для Лаба_фигуры.")
    parser.add_argument("--port", type=int, default=8765, help="предпочитаемый локальный порт (по умолчанию 8765)")
    parser.add_argument("--no-browser", action="store_true", help="не открывать браузер автоматически")
    args = parser.parse_args()

    server = _bind_server("127.0.0.1", args.port)
    port = server.server_address[1]
    url = f"http://127.0.0.1:{port}"
    print(f"Просмотрщик запущен: {url}", flush=True)
    print("Для остановки нажмите Stop в PyCharm или Ctrl+C.", flush=True)
    if not args.no_browser:
        threading.Timer(0.35, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nОстановлено.", flush=True)
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
