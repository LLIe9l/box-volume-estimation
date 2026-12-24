"""Детектор объектов на базе Ultralytics YOLO."""

import os
import threading
from pathlib import Path
from typing import Any

from PIL import Image
from ultralytics import YOLO

_DEFAULT_BEST_PATH = Path(__file__).resolve().parents[2] / "models" / "best.pt"


class YoloDetector:
    """Детектор коробок на основе модели Ultralytics YOLO."""

    name = "yolo"

    def __init__(self, model_path: str | None = None) -> None:
        selected = model_path or os.getenv("YOLO_MODEL_PATH") or str(_DEFAULT_BEST_PATH)
        self._model = YOLO(selected)
        self._lock = threading.Lock()
        self.model_name = selected

    def predict(self, image: Image.Image, conf_threshold: float = 0.25) -> list[dict[str, Any]]:
        """Выполняет инференс и возвращает рамки в пикселях исходного кадра."""
        with self._lock:
            results = self._model.predict(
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

        detections: list[dict[str, Any]] = []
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
