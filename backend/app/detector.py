"""Базовая абстракция детектора коробок."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from PIL import Image

from app.geometry import BBoxXYXY


@dataclass(frozen=True)
class RawDetection:
    """Сырое предсказание детектора до пересчёта в физические единицы."""

    class_name: str
    confidence: float
    bbox_xyxy: BBoxXYXY


class Detector(ABC):
    """Интерфейс детектора объектов на изображении."""

    name: str = "base"
    model_name: str | None = None

    @abstractmethod
    def predict(self, image: Image.Image, conf_threshold: float = 0.25) -> list[RawDetection]:
        """Возвращает список обнаруженных объектов в пикселях исходного изображения."""
