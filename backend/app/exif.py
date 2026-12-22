"""Извлечение фокусного расстояния в 35-мм эквиваленте из EXIF-метаданных."""

from __future__ import annotations

import io
import math

from PIL import Image
from PIL.ExifTags import IFD

_TAG_FOCAL_LENGTH_35MM = 0xA405


def read_focal_length_35mm(image_bytes: bytes) -> float | None:
    """Вернуть FocalLengthIn35mmFilm из EXIF или None, если тега нет."""
    if not image_bytes:
        return None

    try:
        with Image.open(io.BytesIO(image_bytes)) as img:
            exif = img.getexif()
            if not exif:
                return None

            # 0 невозможен для этого тега; or безопасен.
            raw_value = (
                exif.get_ifd(IFD.Exif).get(_TAG_FOCAL_LENGTH_35MM)
                or exif.get(_TAG_FOCAL_LENGTH_35MM)
            )
            if raw_value is None:
                return None

            focal = float(raw_value)
    except Exception:  # noqa: BLE001
        return None

    if not math.isfinite(focal) or focal <= 0.0:
        return None
    return focal
