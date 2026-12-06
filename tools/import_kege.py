"""Импорт реальных заданий КЕГЭ (kompege.ru) в локальный банк.

Скрипт скачивает случайные варианты через публичный API сайта, оставляет
самодостаточные задания (без прикреплённых файлов и подзадач), очищает HTML,
скачивает картинки в public/assets/kege и сохраняет банк в
content/exam_bank.json.

Запуск:
    python tools/import_kege.py --variants 60
    python tools/import_kege.py --variants 10 --fresh
"""
import argparse
import hashlib
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANK_PATH = os.path.join(ROOT, "content", "exam_bank.json")
IMG_DIR = os.path.join(ROOT, "public", "assets", "kege")
API = "https://kompege.ru/api/v1/variant/random?difficult={d}"
SITE = "https://kompege.ru"

# Номера, которые можно решать по тексту без прикреплённых файлов.
ALLOWED = [1, 2, 4, 5, 6, 7, 8, 11, 12, 13, 14, 15, 16, 19, 23, 25]

META = {
    1: ("Графы и пути", "Графы"),
    2: ("Таблицы истинности", "Логика"),
    4: ("Код Хаффмана", "Кодирование"),
    5: ("Системы счисления", "Системы счисления"),
    6: ("Исполнитель", "Алгоритмы"),
    7: ("Кодирование информации", "Кодирование"),
    8: ("Комбинаторика", "Комбинаторика"),
    11: ("Рекурсивная функция", "Алгоритмы"),
    12: ("Алгоритмы и исполнители", "Алгоритмы"),
    13: ("IP-адресация", "Сети"),
    14: ("Системы счисления", "Системы счисления"),
    15: ("Логика с числом A", "Логика"),
    16: ("Двойная рекурсия", "Алгоритмы"),
    19: ("Игровые позиции", "Игры"),
    23: ("Динамическое программирование", "Динамика"),
    25: ("Делители и маски", "Числа"),
}

VOID = {"br", "img", "hr"}
DROP_CONTENT = {"script", "style", "iframe", "object", "embed", "form", "input", "button", "textarea"}
ALLOWED_TAGS = {
    "p", "br", "b", "strong", "i", "em", "u", "s", "sup", "sub", "code", "pre",
    "table", "thead", "tbody", "tfoot", "tr", "td", "th", "ul", "ol", "li",
    "img", "span", "div", "a", "hr", "blockquote", "font",
}
ATTRS = {
    "a": {"href", "title"},
    "img": {"src", "alt", "width", "height"},
    "td": {"colspan", "rowspan", "width", "height", "align", "valign"},
    "th": {"colspan", "rowspan", "width", "height", "align", "valign"},
    "table": {"border", "cellpadding", "cellspacing", "width"},
    "font": {"color", "size"},
}


def log(msg):
    print(msg, flush=True)


def fetch_json(url, tries=4):
    last = None
    for attempt in range(1, tries + 1):
        try:
            req = urllib.request.Request(url, headers={
                "Accept": "application/json",
                "User-Agent": "PythonQuest/1.0 (+educational project)",
            })
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(1.2 * attempt)
    raise RuntimeError(f"Не удалось получить {url}: {last}")


def fetch_bytes(url):
    req = urllib.request.Request(url, headers={"User-Agent": "PythonQuest/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read(), r.headers.get("Content-Type", "")


class Sanitizer(HTMLParser):
    """Оставляет только безопасные теги и атрибуты, переписывает картинки."""

    def __init__(self, image_saver):
        super().__init__(convert_charrefs=False)
        self.image_saver = image_saver
        self.out = []
        self.drop_depth = 0

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in DROP_CONTENT:
            self.drop_depth += 1
            return
        if self.drop_depth or tag not in ALLOWED_TAGS:
            return
        clean = []
        for key, value in attrs:
            key = key.lower()
            if key not in ATTRS.get(tag, set()):
                continue
            if value is None:
                continue
            if tag == "a" and key == "href":
                if not re.match(r"^https?://", value, re.I):
                    continue
                clean.append(("href", value))
                clean.append(("target", "_blank"))
                clean.append(("rel", "noopener noreferrer"))
                continue
            if tag == "img" and key == "src":
                value = self.image_saver(value)
                if not value:
                    continue
                clean.append(("src", value))
                clean.append(("loading", "lazy"))
                continue
            clean.append((key, value))
        self.out.append("<" + tag + "".join(
            f' {k}="{html.escape(str(v), quote=True)}"' for k, v in clean) + ">")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in DROP_CONTENT:
            if self.drop_depth:
                self.drop_depth -= 1
            return
        if self.drop_depth or tag not in ALLOWED_TAGS or tag in VOID:
            return
        self.out.append(f"</{tag}>")

    def handle_data(self, data):
        if not self.drop_depth:
            self.out.append(data)

    def handle_entityref(self, name):
        if not self.drop_depth:
            self.out.append(f"&{name};")

    def handle_charref(self, name):
        if not self.drop_depth:
            self.out.append(f"&#{name};")

    def result(self):
        text = "".join(self.out).strip()
        # Если картинку не удалось скачать, тег остался бы без src — убираем его.
        text = re.sub(r"<img(?![^>]*\bsrc=)[^>]*>", "", text)
        text = re.sub(r'<img[^>]*\bsrc=""[^>]*>', "", text)
        return text.strip()


def sanitize(raw, image_saver):
    parser = Sanitizer(image_saver)
    parser.feed(raw or "")
    parser.close()
    return parser.result()


def answer_kind(answer):
    a = str(answer).strip()
    if re.fullmatch(r"-?\d+", a):
        return "int"
    if "\n" in a or "\\n" in a:
        return "text"
    return "str"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variants", type=int, default=60, help="сколько случайных вариантов скачать")
    ap.add_argument("--fresh", action="store_true", help="не сливать с уже сохранённым банком")
    ap.add_argument("--per-number", type=int, default=40, help="максимум заданий на один номер")
    args = ap.parse_args()

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    os.makedirs(IMG_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(BANK_PATH), exist_ok=True)

    existing = []
    if not args.fresh and os.path.exists(BANK_PATH):
        try:
            with open(BANK_PATH, encoding="utf-8") as f:
                existing = json.load(f).get("tasks", [])
        except Exception:
            existing = []
    by_id = {str(t.get("id")): t for t in existing if t.get("id")}

    image_cache = {}
    counters = {"downloaded": 0, "images": 0}

    def save_image(src):
        src = html.unescape(src.strip())
        full = urllib.parse.urljoin(SITE + "/", src)
        if full in image_cache:
            return image_cache[full]
        parsed = urllib.parse.urlparse(full)
        ext = os.path.splitext(parsed.path)[1].lower() or ".png"
        if ext not in (".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp"):
            ext = ".png"
        digest = hashlib.md5(full.encode("utf-8")).hexdigest()[:12]
        name = f"kege-{digest}{ext}"
        path = os.path.join(IMG_DIR, name)
        try:
            data, ctype = fetch_bytes(full)
            if not data or len(data) > 4_000_000:
                return ""
            with open(path, "wb") as f:
                f.write(data)
            counters["images"] += 1
            rel = f"assets/kege/{name}"
            image_cache[full] = rel
            return rel
        except Exception as e:  # noqa: BLE001
            log(f"  ! картинка не скачалась: {full} ({e})")
            return ""

    per_number = {}
    for task in by_id.values():
        n = int(task.get("number", 0))
        per_number[n] = per_number.get(n, 0) + 1

    for i in range(args.variants):
        diff = i % 3
        try:
            data = fetch_json(API.format(d=diff))
        except Exception as e:  # noqa: BLE001
            log(f"[{i + 1}/{args.variants}] пропуск: {e}")
            continue
        added = 0
        for t in data.get("tasks", []):
            number = int(t.get("number") or 0)
            if number not in ALLOWED:
                continue
            if t.get("files") or (t.get("subTask") and number != 19) or t.get("hide"):
                continue
            key = str(t.get("key") or "").strip()
            if not key or key.lower() in ("-", "—", "none"):
                continue
            task_id = str(t.get("taskId") or t.get("id") or "").strip()
            if not task_id or task_id in by_id:
                continue
            if per_number.get(number, 0) >= args.per_number:
                continue
            text = sanitize(t.get("text") or "", save_image)
            if len(text) < 40:
                continue
            solution = sanitize(t.get("solve_text") or "", save_image)
            title, topic = META.get(number, (f"Задание №{number}", "ЕГЭ"))
            item = {
                "id": task_id,
                "taskId": task_id,
                "number": number,
                "difficulty": int(t.get("difficulty") or 0),
                "title": title,
                "topic": topic,
                "text": text,
                "answer": key,
                "answer_kind": answer_kind(key),
                "solution": solution,
                "source_url": f"{SITE}/task?id={task_id}",
            }
            by_id[task_id] = item
            per_number[number] = per_number.get(number, 0) + 1
            added += 1
        counters["downloaded"] += added
        log(f"[{i + 1}/{args.variants}] +{added} заданий, всего {len(by_id)}")
        time.sleep(0.35)

    tasks = sorted(by_id.values(), key=lambda t: (int(t["number"]), int(t["difficulty"]), str(t["taskId"])))
    payload = {
        "source": SITE,
        "imported_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "note": "Реальные задания с сайта КЕГЭ (kompege.ru). Права принадлежат авторам заданий.",
        "numbers": sorted({int(t["number"]) for t in tasks}),
        "tasks": tasks,
    }
    with open(BANK_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
    log(f"\nГотово: {len(tasks)} заданий, картинок {counters['images']}.")
    log(f"Банк: {BANK_PATH}")
    for n in sorted(per_number):
        log(f"  №{n:<2} — {per_number[n]} заданий")


if __name__ == "__main__":
    main()
