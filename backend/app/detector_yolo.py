"""Детектор объектов на базе Ultralytics YOLO."""

import os
import threading
from pathlib import Path

from ultralytics import YOLO

_DEFAULT_BEST_PATH = Path(__file__).resolve().parents[2] / "models" / "best.pt"
_model = None
_model_name = None
_lock = threading.Lock()


# Загружает веса YOLO один раз и возвращает имя модели.
def load_model(model_path=None):
    global _model, _model_name
    selected = model_path or os.getenv("YOLO_MODEL_PATH") or str(_DEFAULT_BEST_PATH)
    _model = YOLO(selected)
    _model_name = selected
    return _model_name


# Выполняет инференс и возвращает рамки в пикселях исходного кадра.
def predict(image, conf_threshold=0.25):
    if _model is None:
        load_model()

    with _lock:
        results = _model.predict(
            source=image,
            conf=conf_threshold,
            iou=0.45,
            verbose=False,
        )
    if not results:
        return []

    boxes = results[0].boxes
    if boxes is None or len(boxes) == 0:
        return []

    xyxy_list = boxes.xyxy.cpu().tolist()
    conf_list = boxes.conf.cpu().tolist()

    detections = []
    for coords, conf in zip(xyxy_list, conf_list, strict=True):
        x1, y1, x2, y2 = (float(c) for c in coords)
        if x2 > x1 and y2 > y1:
            detections.append(
                {
                    "class_name": "box",
                    "confidence": float(conf),
                    "bbox_xyxy": (x1, y1, x2, y2),
                }
            )
    return detections
