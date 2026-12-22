"""Unit-тесты модуля расчёта размеров и объёма коробок (TDD)."""

import math

import pytest

from app.geometry import (
    BoxMeasurement,
    calculate_box_measurement,
    calculate_detections_mae,
    calculate_iou,
    compute_px_per_cm,
    yolo_norm_to_xyxy,
)


def test_calculate_box_measurement_basic():
    """Проверка пересчёта пикселей в см и вычисления объёма по формуле."""
    result = calculate_box_measurement(
        bbox_xyxy=(120.0, 80.0, 420.0, 280.0),
        px_per_cm=10.0,
        height_cm=20.0,
    )

    assert isinstance(result, BoxMeasurement)
    assert result.width_px == pytest.approx(300.0)
    assert result.length_px == pytest.approx(200.0)
    assert result.width_cm == pytest.approx(30.0)
    assert result.length_cm == pytest.approx(20.0)
    assert result.volume_cm3 == pytest.approx(12000.0)


def test_calculate_box_measurement_fractional_scale():
    """Проверка дробного масштаба и точности расчётов."""
    result = calculate_box_measurement(
        bbox_xyxy=(0.0, 0.0, 150.0, 75.0),
        px_per_cm=7.5,
        height_cm=10.0,
    )

    assert result.width_px == pytest.approx(150.0)
    assert result.length_px == pytest.approx(75.0)
    assert result.width_cm == pytest.approx(20.0)
    assert result.length_cm == pytest.approx(10.0)
    assert result.volume_cm3 == pytest.approx(2000.0)


@pytest.mark.parametrize("bad_scale", [0.0, -5.0, math.nan, math.inf, -math.inf])
def test_calculate_box_measurement_invalid_scale(bad_scale: float):
    """Некорректный масштаб (<= 0, NaN, inf) должен вызывать ValueError."""
    with pytest.raises(ValueError, match="px_per_cm"):
        calculate_box_measurement(
            bbox_xyxy=(10.0, 10.0, 110.0, 60.0),
            px_per_cm=bad_scale,
            height_cm=15.0,
        )


@pytest.mark.parametrize("bad_height", [0.0, -10.0, math.nan, math.inf, -math.inf])
def test_calculate_box_measurement_invalid_height(bad_height: float):
    """Некорректная высота (<= 0, NaN, inf) должна вызывать ValueError."""
    with pytest.raises(ValueError, match="height_cm"):
        calculate_box_measurement(
            bbox_xyxy=(10.0, 10.0, 110.0, 60.0),
            px_per_cm=10.0,
            height_cm=bad_height,
        )


@pytest.mark.parametrize(
    "bad_bbox",
    [
        (100.0, 10.0, 100.0, 60.0),
        (120.0, 10.0, 100.0, 60.0),
        (10.0, 60.0, 100.0, 60.0),
        (10.0, 70.0, 100.0, 60.0),
        (math.nan, 10.0, 100.0, 60.0),
        (10.0, 10.0, math.inf, 60.0),
        (math.inf, 10.0, math.inf, 60.0),
    ],
)
def test_calculate_box_measurement_invalid_bbox(bad_bbox: tuple[float, float, float, float]):
    """Некорректные или нечисловые координаты рамки должны вызывать ValueError."""
    with pytest.raises(ValueError, match="bbox"):
        calculate_box_measurement(
            bbox_xyxy=bad_bbox,
            px_per_cm=10.0,
            height_cm=15.0,
        )


def test_yolo_norm_to_xyxy():
    """Проверка перевода нормализованных координат YOLO в пиксели [x1, y1, x2, y2]."""
    bbox = yolo_norm_to_xyxy(
        x_center=0.5,
        y_center=0.5,
        width=0.2,
        height=0.4,
        image_width=1000,
        image_height=500,
    )
    assert bbox == pytest.approx((400.0, 150.0, 600.0, 350.0))


@pytest.mark.parametrize(
    "kwargs",
    [
        {
            "x_center": 0.5,
            "y_center": 0.5,
            "width": 0.2,
            "height": 0.2,
            "image_width": 0,
            "image_height": 100,
        },
        {
            "x_center": 0.5,
            "y_center": 0.5,
            "width": 0.0,
            "height": 0.2,
            "image_width": 100,
            "image_height": 100,
        },
        {
            "x_center": math.nan,
            "y_center": 0.5,
            "width": 0.2,
            "height": 0.2,
            "image_width": 100,
            "image_height": 100,
        },
    ],
)
def test_yolo_norm_to_xyxy_invalid(kwargs: dict):
    """Некорректные параметры изображения или рамки YOLO вызывают ValueError."""
    with pytest.raises(ValueError):
        yolo_norm_to_xyxy(**kwargs)


def test_calculate_iou_cases():
    """Проверка IoU: совпадение, частичное пересечение, касание, дизъюнкт и вырождение."""
    box_a = (0.0, 0.0, 100.0, 100.0)
    assert calculate_iou(box_a, box_a) == pytest.approx(1.0)
    assert calculate_iou(box_a, (200.0, 200.0, 300.0, 300.0)) == pytest.approx(0.0)
    # Касание границ -> площадь пересечения 0
    assert calculate_iou(box_a, (100.0, 0.0, 200.0, 100.0)) == pytest.approx(0.0)
    # Частичное пересечение: (50..100) x (0..100) = 5000, union = 10000+10000-5000 = 15000
    assert calculate_iou(box_a, (50.0, 0.0, 150.0, 100.0)) == pytest.approx(1.0 / 3.0)
    # Вырожденный bbox нулевой площади
    assert calculate_iou((10.0, 10.0, 10.0, 10.0), (10.0, 10.0, 10.0, 10.0)) == pytest.approx(0.0)


def test_calculate_detections_mae_empty_and_no_matches():
    """При пустых списках или IoU ниже порога MAE возвращает 0 совпадений."""
    assert calculate_detections_mae(pred_boxes=[], gt_boxes=[]).matched_count == 0
    assert calculate_detections_mae(
        pred_boxes=[(0.0, 0.0, 10.0, 10.0)], gt_boxes=[]
    ).matched_count == 0
    assert calculate_detections_mae(
        pred_boxes=[], gt_boxes=[(0.0, 0.0, 10.0, 10.0)]
    ).matched_count == 0

    no_match = calculate_detections_mae(
        pred_boxes=[(0.0, 0.0, 10.0, 10.0)],
        gt_boxes=[(100.0, 100.0, 120.0, 120.0)],
        iou_threshold=0.5,
    )
    assert no_match.matched_count == 0
    assert no_match.mae_width_px is None
    assert no_match.mae_length_px is None


@pytest.mark.parametrize("bad_iou", [0.0, -0.1, 1.5, math.nan])
def test_calculate_detections_mae_invalid_iou_threshold(bad_iou: float):
    """Некорректный порог IoU должен вызывать ValueError."""
    with pytest.raises(ValueError, match="iou_threshold"):
        calculate_detections_mae(pred_boxes=[], gt_boxes=[], iou_threshold=bad_iou)


def test_calculate_detections_mae_greedy_matching_and_reordered():
    """Проверка 1-to-1 жадного матчинга, произвольного порядка и сумм ошибок."""
    gt_boxes = [
        (100.0, 100.0, 300.0, 200.0),  # w=200, l=100
        (400.0, 400.0, 500.0, 550.0),  # w=100, l=150
    ]
    # Второй и первый боксы переставлены + добавлен лишний кандидат на первый gt
    pred_boxes = [
        (400.0, 400.0, 498.0, 552.0),  # матчится со 2-м gt: err_w=2, err_l=2
        (110.0, 105.0, 290.0, 195.0),  # хуже IoU с 1-м gt, не должен забрать его
        (102.0, 100.0, 306.0, 204.0),  # лучше IoU с 1-м gt: err_w=4, err_l=4
    ]

    report = calculate_detections_mae(pred_boxes=pred_boxes, gt_boxes=gt_boxes, iou_threshold=0.5)
    assert report.matched_count == 2
    assert report.total_width_err_px == pytest.approx(6.0)
    assert report.total_length_err_px == pytest.approx(6.0)
    assert report.mae_width_px == pytest.approx(3.0)
    assert report.mae_length_px == pytest.approx(3.0)


def test_compute_px_per_cm_landscape_and_portrait_equal():
    """Ландшафт (4000x3000) и портрет (3000x4000) дают одинаковый масштаб по длинной стороне."""
    landscape = compute_px_per_cm(
        f_35mm=26.0, image_long_side_px=max(4000, 3000), camera_height_cm=50.0
    )
    portrait = compute_px_per_cm(
        f_35mm=26.0, image_long_side_px=max(3000, 4000), camera_height_cm=50.0
    )
    assert landscape == pytest.approx(57.777777, rel=1e-4)
    assert portrait == pytest.approx(landscape, rel=1e-6)


def test_compute_px_per_cm_square():
    """Квадратный кадр (3000x3000) использует сторону 3000."""
    px_per_cm = compute_px_per_cm(
        f_35mm=26.0, image_long_side_px=max(3000, 3000), camera_height_cm=50.0
    )
    assert px_per_cm == pytest.approx(43.333333, rel=1e-4)


@pytest.mark.parametrize("bad_height", [0.0, -10.0, math.nan])
def test_compute_px_per_cm_invalid_height(bad_height: float):
    """Некорректная высота камеры вызывает ValueError."""
    with pytest.raises(ValueError, match="camera_height_cm"):
        compute_px_per_cm(f_35mm=26.0, image_long_side_px=4000, camera_height_cm=bad_height)


@pytest.mark.parametrize("bad_focal", [0.0, -26.0, math.nan])
def test_compute_px_per_cm_invalid_focal(bad_focal: float):
    """Некорректное фокусное расстояние вызывает ValueError."""
    with pytest.raises(ValueError, match="f_35mm"):
        compute_px_per_cm(f_35mm=bad_focal, image_long_side_px=4000, camera_height_cm=50.0)


@pytest.mark.parametrize("bad_width", [0, -100])
def test_compute_px_per_cm_invalid_width(bad_width: int):
    """Некорректная длинная сторона изображения вызывает ValueError."""
    with pytest.raises(ValueError, match="image_long_side_px"):
        compute_px_per_cm(f_35mm=26.0, image_long_side_px=bad_width, camera_height_cm=50.0)
