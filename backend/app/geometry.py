"""Модуль расчёта линейных размеров и объёма коробок."""

import math


def calculate_box_measurement(
    bbox_xyxy: tuple[float, float, float, float],
    px_per_cm: float,
    height_cm: float,
) -> dict[str, float]:
    """Вычисляет размеры в пикселях, сантиметрах и объём по известной высоте."""
    if px_per_cm <= 0:
        raise ValueError("Параметр px_per_cm должен быть строго больше 0.")
    if height_cm <= 0:
        raise ValueError("Параметр height_cm должен быть строго больше 0.")

    x1, y1, x2, y2 = bbox_xyxy
    width_px = float(x2 - x1)
    length_px = float(y2 - y1)
    if width_px <= 0 or length_px <= 0:
        raise ValueError("Координаты bbox должны удовлетворять условиям x2 > x1 и y2 > y1.")

    width_cm = width_px / px_per_cm
    length_cm = length_px / px_per_cm
    return {
        "width_px": width_px,
        "length_px": length_px,
        "width_cm": width_cm,
        "length_cm": length_cm,
        "volume_cm3": width_cm * length_cm * height_cm,
    }


def compute_px_per_cm(
    f_35mm: float,
    image_long_side_px: int,
    camera_height_cm: float,
) -> float:
    """Вычисляет масштаб: px_per_cm = (f_35mm * image_long_side_px / 36) / camera_height_cm."""
    if not math.isfinite(f_35mm) or f_35mm <= 0:
        raise ValueError("Параметр f_35mm должен быть строго больше 0.")
    if image_long_side_px <= 0:
        raise ValueError("Параметр image_long_side_px должен быть строго больше 0.")
    if not math.isfinite(camera_height_cm) or camera_height_cm <= 0:
        raise ValueError("Параметр camera_height_cm должен быть строго больше 0.")

    # 36 мм — длинная сторона 35-мм кадра; используем длинную сторону (портрет с Orientation=6/8).
    f_px = f_35mm * image_long_side_px / 36.0
    return f_px / camera_height_cm
