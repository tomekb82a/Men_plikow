"""Leniwe miniatury prawdziwej zawartości + cache WebP/SQLite w PLIKI-dane."""
import hashlib
import shutil
import subprocess
import io
import os
import sqlite3
import threading

from core.paths import data_dir, long_path, sub_dir

_LOCK = threading.Lock()
SIZE = 768
BG = (255, 255, 255, 0)  # przezroczyste: sama ikonka, bez ramki
CREAM = (28, 27, 21)
MUTED = (92, 89, 78)
ORANGE = (232, 106, 51)


def _db():
    conn = sqlite3.connect(os.path.join(data_dir(), "cache.sqlite"))
    conn.execute(
        "CREATE TABLE IF NOT EXISTS thumbs (key TEXT PRIMARY KEY, file TEXT)")
    return conn


def cache_key(path: str, size: int, mtime: float) -> str:
    return hashlib.sha1(f"v3-bez-ramki|{path}|{size}|{mtime}".encode()).hexdigest()


def _font(px: int):
    from PIL import ImageFont
    for candidate in ("DejaVuSansMono.ttf", "consola.ttf", "cour.ttf"):
        try:
            return ImageFont.truetype(candidate, px)
        except Exception:
            continue
    return ImageFont.load_default()


def _tile(lines, accent=ORANGE):
    from PIL import Image, ImageDraw
    img = Image.new("RGBA", (SIZE, SIZE), BG)
    d = ImageDraw.Draw(img)
    y = 150
    for i, line in enumerate(lines[:11]):
        d.text((60, y), line[:24], font=_font(72 if i == 0 else 44),
               fill=accent if i == 0 else (CREAM if i < 3 else MUTED))
        y += 110 if i == 0 else 62
    return img


def _generate(entry) -> bytes:
    from PIL import Image
    path, hint = entry.path, entry.preview_hint
    img = None
    try:
        if hint == "image":
            with Image.open(long_path(path)) as src:
                src = src.convert("RGB")
                src.thumbnail((SIZE, SIZE))
                img = Image.new("RGBA", (SIZE, SIZE), BG)
                img.paste(src, ((SIZE - src.width) // 2, (SIZE - src.height) // 2))
        elif hint in ("text", "csv"):
            with open(long_path(path), "rb") as fh:
                raw = fh.read(8192).decode("utf-8", "replace")
            lines = [entry.ext.lstrip(".").upper() or "TEKST"] + \
                    [ln.rstrip() for ln in raw.splitlines() if ln.strip()]
            img = _tile(lines)
        elif hint == "pdf":
            import fitz
            with fitz.open(long_path(path)) as doc:
                page = doc[0]
                pix = page.get_pixmap(matrix=fitz.Matrix(0.6, 0.6))
                src = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
                src.thumbnail((SIZE, SIZE))
                img = Image.new("RGBA", (SIZE, SIZE), BG)
                img.paste(src, ((SIZE - src.width) // 2, (SIZE - src.height) // 2))
        elif hint in ("video", "audio") and shutil.which("ffmpeg"):
            if hint == "video":
                cmd = ["ffmpeg", "-v", "error", "-ss", "1", "-i", long_path(path),
                       "-frames:v", "1", "-vf", f"scale={SIZE}:{SIZE}:force_original_aspect_ratio=increase,crop={SIZE}:{SIZE}",
                       "-f", "image2pipe", "-vcodec", "png", "-"]
            else:
                cmd = ["ffmpeg", "-v", "error", "-i", long_path(path),
                       "-filter_complex",
                       f"showwavespic=s={SIZE}x{SIZE}:colors=0xE86A33",
                       "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"]
            out = subprocess.run(cmd, capture_output=True, timeout=20)
            if out.returncode == 0 and out.stdout:
                img = Image.open(io.BytesIO(out.stdout)).convert("RGB")
                img = img.resize((SIZE, SIZE))
            else:
                img = _tile([hint.upper(), entry.name, entry.snippet])
        elif hint == "dir":
            from PIL import ImageDraw
            img = Image.new("RGBA", (SIZE, SIZE), BG)
            d = ImageDraw.Draw(img)
            # sama ikonka folderu, bez ramki i tla
            d.rounded_rectangle([96, 250, 672, 560], 28, fill=(245, 197, 102),
                                outline=(214, 158, 56), width=6)
            d.rounded_rectangle([96, 196, 360, 286], 24, fill=(245, 197, 102),
                                outline=(214, 158, 56), width=6)
            d.line([96, 330, 672, 330], fill=(214, 158, 56), width=6)
        else:
            label = {"video": "WIDEO", "audio": "AUDIO", "zip": "ZIP"}.get(
                hint, entry.ext.lstrip(".").upper() or "PLIK")
            img = _tile([label, entry.name, entry.snippet])
    except Exception:
        img = _tile([entry.ext.lstrip(".").upper() or "PLIK", entry.name])
    buf = io.BytesIO()
    img.save(buf, "WEBP", quality=90)
    return buf.getvalue()


def thumb_bytes(entry) -> bytes:
    """Miniatura z cache; generuje i zapisuje przy pierwszym użyciu."""
    key = cache_key(entry.path, entry.size, entry.mtime)
    file_path = os.path.join(sub_dir("thumbs"), key + ".webp")
    if os.path.exists(file_path):
        with open(file_path, "rb") as fh:
            return fh.read()
    data = _generate(entry)
    with _LOCK:
        with open(file_path, "wb") as fh:
            fh.write(data)
        with _db() as conn:
            conn.execute("INSERT OR REPLACE INTO thumbs VALUES (?,?)", (key, file_path))
    return data
