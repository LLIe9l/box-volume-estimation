"""Unit-тесты извлечения FocalLengthIn35mmFilm из EXIF (TDD)."""

from __future__ import annotations

import io

from PIL import Image
from PIL.ExifTags import IFD

from app.exif import read_focal_length_35mm


def _make_jpeg_with_exif(focal_35mm: int | None) -> bytes:
    """Создаёт JPEG в памяти с указанным FocalLengthIn35mmFilm (или без EXIF)."""
    img = Image.new("RGB", (100, 80), color=(200, 200, 200))
    buf = io.BytesIO()
    if focal_35mm is not None:
        exif = Image.Exif()
        exif[IFD.Exif] = {0xA405: focal_35mm}
        img.save(buf, format="JPEG", exif=exif)
    else:
        img.save(buf, format="JPEG")
    return buf.getvalue()


def test_read_focal_length_35mm_present():
    """Извлекает FocalLengthIn35mmFilm (0xA405) из EXIF IFD."""
    data = _make_jpeg_with_exif(26)
    assert read_focal_length_35mm(data) == 26.0


def test_read_focal_length_35mm_missing_exif():
    """При отсутствии EXIF возвращает None без исключения."""
    data = _make_jpeg_with_exif(None)
    assert read_focal_length_35mm(data) is None


def test_read_focal_length_35mm_zero_returns_none():
    """Нулевое значение тега считается отсутствующим и возвращает None."""
    data = _make_jpeg_with_exif(0)
    assert read_focal_length_35mm(data) is None


def test_read_focal_length_35mm_corrupted_bytes():
    """Битые байты не вызывают исключение и возвращают None."""
    assert read_focal_length_35mm(b"not-an-image") is None
    assert read_focal_length_35mm(b"") is None
