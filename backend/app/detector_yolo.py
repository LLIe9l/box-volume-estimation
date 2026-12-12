"""Реальный детектор объектов на базе Ultralytics YOLO."""

from __future__ import annotations

import logging
import os
import threading
from pathlib import Path
from typing import Any

from PIL import Image

from app.detector import Detector, RawDetection

logger = logging.getLogger(__name__)

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_DEFAULT_BEST_PATH = _PROJECT_ROOT / "models" / "best.pt"
_DEFAULT_WEIGHTS_CANDIDATES: tuple[str, ...] = (
    "yolo26n.pt",
    "yolo11n.pt",
    "yolov8n.pt",
)


def resolve_model_candidates(custom_path: str | None = None) -> list[str]:
    """Формирует упорядоченный список кандидатов весов модели."""
    if custom_path:
        return [custom_path]

    candidates: list[str] = []
    if _DEFAULT_BEST_PATH.is_file():
        candidates.append(str(_DEFAULT_BEST_PATH))

    for candidate in _DEFAULT_WEIGHTS_CANDIDATES:
        if candidate not in candidates:
            candidates.append(candidate)

    return candidates


class YoloDetector(Detector):
    """Детектор коробок на основе модели Ultralytics YOLO."""

    name = "yolo"

    def __init__(
        self,
        model_path: str | None = None,
        iou_threshold: float = 0.45,
    ) -> None:
        from ultralytics import YOLO

        self.iou_threshold = iou_threshold
        env_model = model_path or os.getenv("YOLO_MODEL_PATH")
        candidates = resolve_model_candidates(env_model)

        last_exc: Exception | None = None
        loaded_model: Any = None
        selected_name: str | None = None

        for candidate in candidates:
            try:
                loaded_model = YOLO(candidate)
                selected_name = candidate
                logger.info("Загружена модель YOLO: %s", candidate)
                break
            except Exception as exc:  # noqa: BLE001
                logger.warning("Не удалось загрузить %s: %s", candidate, exc)
                last_exc = exc

        if loaded_model is None or selected_name is None:
            raise RuntimeError(
                f"Не удалось загрузить ни одну модель YOLO из {candidates}"
            ) from last_exc

        self._model = loaded_model
        self._lock = threading.Lock()
        self.model_name = selected_name

    def predict(self, image: Image.Image, conf_threshold: float = 0.25) -> list[RawDetection]:
        """Выполняет инференс на изображении и возвращает рамки в пикселях исходного кадра."""
        with self._lock:
            results = self._model.predict(
                source=image,
                conf=conf_threshold,
                iou=self.iou_threshold,
                verbose=False,
            )
        if not results:
            return []

        result = results[0]
        boxes = result.boxes
        if boxes is None or len(boxes) == 0:
            return []

        xyxy_list = boxes.xyxy.cpu().tolist()
        conf_list = boxes.conf.cpu().tolist()
        cls_list = boxes.cls.cpu().tolist()
        names = getattr(result, "names", None) or {}

        detections: list[RawDetection] = []
        for coords, conf, cls_idx in zip(xyxy_list, conf_list, cls_list, strict=True):
            x1, y1, x2, y2 = (float(c) for c in coords)
            if x2 <= x1 or y2 <= y1:
                continue
            cls_int = int(cls_idx)
            class_name = str(names.get(cls_int, "box")) if len(names) > 1 else "box"
            detections.append(
                RawDetection(
                    class_name=class_name,
                    confidence=float(conf),
                    bbox_xyxy=(x1, y1, x2, y2),
                )
            )

        return detections
