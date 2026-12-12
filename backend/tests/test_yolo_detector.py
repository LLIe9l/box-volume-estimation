"""Медленные интеграционные тесты реального YOLO-детектора (запускать вручную)."""

from __future__ import annotations

import numpy as np
import pytest
from PIL import Image, ImageDraw

from app.detector_yolo import YoloDetector


@pytest.mark.slow
def test_yolo_detector_runs_inference_and_returns_valid_coordinates():
    """Проверяет загрузку YOLO и возврат валидных координат в пределах исходного изображения."""
    width, height = 640, 480
    image = Image.new("RGB", (width, height), color=(220, 220, 220))
    draw = ImageDraw.Draw(image)
    draw.rectangle([160, 120, 480, 360], fill=(160, 110, 70), outline=(40, 25, 15), width=4)

    detector = YoloDetector()
    assert detector.model_name is not None

    # Запускаем инференс; на синтетическом рисунке допускаем >= 0 детекций,
    # но проверяем, что при наличии детекций их координаты строго в пределах исходного кадра.
    detections = detector.predict(image=image, conf_threshold=0.05)
    assert isinstance(detections, list)
    for det in detections:
        x1, y1, x2, y2 = det.bbox_xyxy
        assert 0.0 <= x1 < x2 <= float(width)
        assert 0.0 <= y1 < y2 <= float(height)
        assert 0.0 <= det.confidence <= 1.0
        assert isinstance(np.float32(det.confidence), np.float32)
