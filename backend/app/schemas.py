"""Pydantic-схемы запросов и ответов FastAPI-сервера."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Ответ эндпоинта проверки работоспособности сервиса."""

    status: str = Field(..., examples=["ok"])
    detector: str = Field(..., examples=["stub"])
    model_name: str | None = Field(default=None, examples=["yolo26n.pt"])


class DetectionResult(BaseModel):
    """Измерения и оценка объёма для одной обнаруженной коробки."""

    id: int = Field(..., ge=1)
    class_name: str = Field(..., examples=["box"])
    confidence: float = Field(..., ge=0.0, le=1.0)
    bbox: list[float] = Field(..., min_length=4, max_length=4)
    width_px: float = Field(..., ge=0.0)
    length_px: float = Field(..., ge=0.0)
    width_cm: float = Field(..., ge=0.0)
    length_cm: float = Field(..., ge=0.0)
    volume_cm3: float = Field(..., ge=0.0)


class PredictResponse(BaseModel):
    """Ответ эндпоинта POST /predict согласно SPEC.md."""

    image_width: int = Field(..., gt=0)
    image_height: int = Field(..., gt=0)
    height_cm: float = Field(..., gt=0.0)
    px_per_cm: float = Field(..., gt=0.0)
    px_per_cm_source: Literal["manual", "exif"] = Field(..., examples=["manual"])
    count: int = Field(..., ge=0)
    detections: list[DetectionResult]
