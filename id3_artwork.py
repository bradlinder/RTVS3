"""id3_artwork.py — Automatic ID3 Embedded Cover-Art Optimization.

Shrinks oversized PNG/JPEG cover artwork exclusively for embedded MP3 ID3 `APIC`
frames (target <= 1400x1400 JPEG at ~85% quality, ~150-300 KB) while leaving the
user's original full-resolution image file untouched for WordPress featured images.
"""

from __future__ import annotations

import io
from typing import Tuple

DEFAULT_ID3_ARTWORK_MAX_DIM = 1400
DEFAULT_ID3_ARTWORK_QUALITY = 85
DEFAULT_ID3_ARTWORK_MAX_BYTES = 300 * 1024


def _optimize_with_pillow(
    raw_bytes: bytes,
    raw_mime: str,
    max_dim: int,
    jpeg_quality: int,
    max_bytes: int,
) -> Tuple[bytes, str] | None:
    try:
        from PIL import Image, ImageOps
    except Exception:
        return None
    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            img = ImageOps.exif_transpose(img)
            w, h = img.size
            is_jpeg = (raw_mime or "").lower() in ("image/jpeg", "image/jpg")
            if is_jpeg and max(w, h) <= max_dim and len(raw_bytes) <= max_bytes:
                return (raw_bytes, "image/jpeg")

            if max(w, h) > max_dim:
                resample = getattr(getattr(Image, "Resampling", Image), "LANCZOS", Image.BICUBIC)
                img.thumbnail((max_dim, max_dim), resample)

            # Flatten transparency onto white before JPEG encoding
            if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
                rgba = img.convert("RGBA")
                bg = Image.new("RGB", rgba.size, (255, 255, 255))
                bg.paste(rgba, mask=rgba.split()[-1])
                rgb = bg
            elif img.mode != "RGB":
                rgb = img.convert("RGB")
            else:
                rgb = img

            for q in (int(jpeg_quality), 78, 70):
                buf = io.BytesIO()
                rgb.save(buf, format="JPEG", quality=q, optimize=True, progressive=True)
                candidate = buf.getvalue()
                if len(candidate) <= max_bytes or q == 70:
                    if len(candidate) < len(raw_bytes) or max(w, h) > max_dim:
                        return (candidate, "image/jpeg")
                    return (raw_bytes, raw_mime or "image/jpeg")
    except Exception:
        return None
    return None


def _optimize_with_qimage(
    raw_bytes: bytes,
    raw_mime: str,
    max_dim: int,
    jpeg_quality: int,
    max_bytes: int,
) -> Tuple[bytes, str] | None:
    try:
        from PySide6.QtCore import QBuffer, QByteArray, QIODevice, Qt
        from PySide6.QtGui import QColor, QImage, QPainter
    except Exception:
        return None
    try:
        img = QImage.fromData(QByteArray(raw_bytes))
        if img.isNull():
            return None
        w, h = img.width(), img.height()
        is_jpeg = (raw_mime or "").lower() in ("image/jpeg", "image/jpg")
        if is_jpeg and max(w, h) <= max_dim and len(raw_bytes) <= max_bytes:
            return (raw_bytes, "image/jpeg")
        if max(w, h) > max_dim:
            img = img.scaled(
                max_dim,
                max_dim,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        if img.hasAlphaChannel():
            bg = QImage(img.size(), QImage.Format.Format_RGB32)
            bg.fill(QColor(255, 255, 255))
            painter = QPainter(bg)
            try:
                painter.drawImage(0, 0, img)
            finally:
                painter.end()
            img = bg
        for q in (int(jpeg_quality), 78, 70):
            ba = QByteArray()
            buf = QBuffer(ba)
            buf.open(QIODevice.OpenModeFlag.WriteOnly)
            ok = img.save(buf, "JPG", q)
            buf.close()
            if ok and ba.size() > 0:
                candidate = bytes(ba.data())
                if len(candidate) <= max_bytes or q == 70:
                    if len(candidate) < len(raw_bytes) or max(w, h) > max_dim:
                        return (candidate, "image/jpeg")
                    return (raw_bytes, raw_mime or "image/jpeg")
    except Exception:
        return None
    return None


def optimize_id3_cover_art(
    cover_bytes: bytes,
    cover_mime: str = "image/jpeg",
    *,
    max_dim: int = DEFAULT_ID3_ARTWORK_MAX_DIM,
    jpeg_quality: int = DEFAULT_ID3_ARTWORK_QUALITY,
    max_bytes: int = DEFAULT_ID3_ARTWORK_MAX_BYTES,
) -> Tuple[bytes, str]:
    """Optimize raw image bytes for embedded MP3 ID3 cover art without mutating any file on disk.

    Returns `(optimized_bytes, optimized_mime)`. Small, already-compliant JPEGs are
    returned unchanged; oversized PNG/JPEG images are scaled to `<= max_dim` and
    compressed to podcast-friendly JPEG.
    """
    if not isinstance(cover_bytes, (bytes, bytearray)) or not cover_bytes:
        return (b"", str(cover_mime or "image/jpeg"))
    raw = bytes(cover_bytes)
    mime = str(cover_mime or "image/jpeg").strip() or "image/jpeg"

    res = _optimize_with_pillow(raw, mime, max_dim, jpeg_quality, max_bytes)
    if res is not None:
        return res
    res = _optimize_with_qimage(raw, mime, max_dim, jpeg_quality, max_bytes)
    if res is not None:
        return res
    return (raw, mime)


__all__ = [
    "DEFAULT_ID3_ARTWORK_MAX_DIM",
    "DEFAULT_ID3_ARTWORK_QUALITY",
    "DEFAULT_ID3_ARTWORK_MAX_BYTES",
    "optimize_id3_cover_art",
]
