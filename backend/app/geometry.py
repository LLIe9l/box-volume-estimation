"""Модуль расчёта линейных размеров, объёма и метрик MAE по ограничивающим рамкам."""

from __future__ import annotations

import math
from dataclasses import dataclass

BBoxXYXY = tuple[float, float, float, float]


@dataclass(frozen=True)
class BoxMeasurement:
    """Результаты измерения одной обнаруженной коробки."""

    width_px: float
    length_px: float
    width_cm: float
    length_cm: float
    volume_cm3: float


@dataclass(frozen=True)
class MAEReport:
    """Отчёт по средней абсолютной ошибке (MAE) ширины и длины в пикселях."""

    matched_count: int
    mae_width_px: float | None
    mae_length_px: float | None
    total_width_err_px: float = 0.0
    total_length_err_px: float = 0.0


def _ensure_finite(value: float, name: str) -> None:
    """Проверяет, что число конечно (не NaN и не ±inf)."""
    if not math.isfinite(value):
        raise ValueError(f"Параметр {name} должен быть конечным числом.")


def calculate_box_measurement(
    bbox_xyxy: BBoxXYXY,
    px_per_cm: float,
    height_cm: float,
) -> BoxMeasurement:
    """Вычисляет размеры в пикселях, сантиметрах и объём по известной высоте.

    Аргументы:
        bbox_xyxy: координаты рамки (x1, y1, x2, y2) в пикселях исходного изображения.
        px_per_cm: масштаб изображения (пикселей на сантиметр), строго > 0.
        height_cm: известная высота коробки в сантиметрах, строго > 0.
    """
    _ensure_finite(px_per_cm, "px_per_cm")
    if px_per_cm <= 0:
        raise ValueError("Параметр px_per_cm должен быть строго больше 0.")

    _ensure_finite(height_cm, "height_cm")
    if height_cm <= 0:
        raise ValueError("Параметр height_cm должен быть строго больше 0.")

    x1, y1, x2, y2 = bbox_xyxy
    for coord in (x1, y1, x2, y2):
        if not math.isfinite(coord):
            raise ValueError("Координаты bbox должны быть конечными числами.")

    width_px = float(x2 - x1)
    length_px = float(y2 - y1)

    if width_px <= 0 or length_px <= 0:
        raise ValueError(
            "Координаты bbox должны удовлетворять условиям x2 > x1 и y2 > y1."
        )

    width_cm = width_px / px_per_cm
    length_cm = length_px / px_per_cm
    volume_cm3 = width_cm * length_cm * height_cm

    if not (
        math.isfinite(width_cm)
        and math.isfinite(length_cm)
        and math.isfinite(volume_cm3)
    ):
        raise ValueError("Переполнение при расчёте размеров или объёма.")

    return BoxMeasurement(
        width_px=width_px,
        length_px=length_px,
        width_cm=width_cm,
        length_cm=length_cm,
        volume_cm3=volume_cm3,
    )


def yolo_norm_to_xyxy(
    x_center: float,
    y_center: float,
    width: float,
    height: float,
    image_width: int,
    image_height: int,
) -> BBoxXYXY:
    """Переводит нормализованные координаты YOLO (xc, yc, w, h) в пиксели (x1, y1, x2, y2)."""
    if image_width <= 0 or image_height <= 0:
        raise ValueError("Размеры изображения должны быть положительными.")

    for val, name in (
        (x_center, "x_center"),
        (y_center, "y_center"),
        (width, "width"),
        (height, "height"),
    ):
        _ensure_finite(val, name)

    if width <= 0 or height <= 0:
        raise ValueError("Нормализованные width и height должны быть строго больше 0.")

    half_w = (width * image_width) / 2.0
    half_h = (height * image_height) / 2.0
    cx = x_center * image_width
    cy = y_center * image_height

    return (cx - half_w, cy - half_h, cx + half_w, cy + half_h)


def calculate_iou(box_a: BBoxXYXY, box_b: BBoxXYXY) -> float:
    """Вычисляет Intersection over Union (IoU) для двух прямоугольных рамок."""
    ax1, ay1, ax2, ay2 = box_a
    bx1, by1, bx2, by2 = box_b

    inter_x1 = max(ax1, bx1)
    inter_y1 = max(ay1, by1)
    inter_x2 = min(ax2, bx2)
    inter_y2 = min(ay2, by2)

    inter_w = max(0.0, inter_x2 - inter_x1)
    inter_h = max(0.0, inter_y2 - inter_y1)
    inter_area = inter_w * inter_h

    area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
    union_area = area_a + area_b - inter_area

    if union_area <= 0.0:
        return 0.0
    return inter_area / union_area


def match_predictions_to_ground_truth(
    pred_boxes: list[BBoxXYXY],
    gt_boxes: list[BBoxXYXY],
    iou_threshold: float = 0.5,
) -> list[tuple[int, int, float]]:
    """Жадно сопоставляет рамки pred и gt по убыванию IoU; возвращает (p_idx, g_idx, iou)."""
    _ensure_finite(iou_threshold, "iou_threshold")
    if not (0.0 < iou_threshold <= 1.0):
        raise ValueError("Параметр iou_threshold должен находиться в диапазоне (0.0, 1.0].")

    if not pred_boxes or not gt_boxes:
        return []

    candidates: list[tuple[float, int, int]] = []
    for p_idx, pred in enumerate(pred_boxes):
        for g_idx, gt in enumerate(gt_boxes):
            iou = calculate_iou(pred, gt)
            if iou >= iou_threshold:
                candidates.append((iou, p_idx, g_idx))

    candidates.sort(key=lambda item: item[0], reverse=True)

    used_pred: set[int] = set()
    used_gt: set[int] = set()
    matches: list[tuple[int, int, float]] = []

    for iou, p_idx, g_idx in candidates:
        if p_idx in used_pred or g_idx in used_gt:
            continue
        used_pred.add(p_idx)
        used_gt.add(g_idx)
        matches.append((p_idx, g_idx, iou))

    return matches


def calculate_detections_mae(
    pred_boxes: list[BBoxXYXY],
    gt_boxes: list[BBoxXYXY],
    iou_threshold: float = 0.5,
) -> MAEReport:
    """Сопоставляет предсказания с эталонной разметкой по IoU и считает MAE ширины и длины (px)."""
    matches = match_predictions_to_ground_truth(pred_boxes, gt_boxes, iou_threshold)
    if not matches:
        return MAEReport(matched_count=0, mae_width_px=None, mae_length_px=None)

    width_errors: list[float] = []
    length_errors: list[float] = []
    for p_idx, g_idx, _ in matches:
        px1, py1, px2, py2 = pred_boxes[p_idx]
        gx1, gy1, gx2, gy2 = gt_boxes[g_idx]
        width_errors.append(abs((px2 - px1) - (gx2 - gx1)))
        length_errors.append(abs((py2 - py1) - (gy2 - gy1)))

    matched = len(width_errors)
    total_w = sum(width_errors)
    total_l = sum(length_errors)
    return MAEReport(
        matched_count=matched,
        mae_width_px=total_w / matched,
        mae_length_px=total_l / matched,
        total_width_err_px=total_w,
        total_length_err_px=total_l,
    )


def compute_px_per_cm(
    f_35mm: float,
    image_long_side_px: int,
    camera_height_cm: float,
) -> float:
    """Вычисляет масштаб: px_per_cm = (f_35mm * image_long_side_px / 36) / camera_height_cm."""
    _ensure_finite(f_35mm, "f_35mm")
    if f_35mm <= 0:
        raise ValueError("Параметр f_35mm должен быть строго больше 0.")
    if image_long_side_px <= 0:
        raise ValueError("Параметр image_long_side_px должен быть строго больше 0.")
    _ensure_finite(camera_height_cm, "camera_height_cm")
    if camera_height_cm <= 0:
        raise ValueError("Параметр camera_height_cm должен быть строго больше 0.")

    # 36 мм — длинная сторона 35-мм кадра; используем длинную сторону (портрет с Orientation=6/8).
    f_px = f_35mm * image_long_side_px / 36.0
    return f_px / camera_height_cm
