"""Серверная часть приложения (FastAPI) для детектирования коробок и оценки объёма."""

from __future__ import annotations

import io
import math
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image, UnidentifiedImageError

from app.detector import Detector
from app.detector_stub import StubDetector
from app.geometry import calculate_box_measurement
from app.schemas import DetectionResult, HealthResponse, PredictResponse


def _build_detector() -> Detector:
    """Создаёт экземпляр детектора согласно переменной окружения DETECTOR."""
    mode = os.getenv("DETECTOR", "stub").strip().lower()
    if mode == "stub":
        return StubDetector()
    if mode == "yolo":
        from app.detector_yolo import YoloDetector

        return YoloDetector()
    raise RuntimeError(f"Неизвестный режим DETECTOR={mode!r}. Ожидается 'stub' или 'yolo'.")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Загружает детектор один раз при старте приложения."""
    app.state.detector = _build_detector()
    yield


def create_app() -> FastAPI:
    """Фабрика FastAPI-приложения."""
    app = FastAPI(
        title="Box Volume Estimator API",
        description=(
            "API для детектирования прямоугольных коробок на снимке сверху "
            "и оценки их линейных размеров и объёма при известной высоте."
        ),
        version="0.1.0",
        lifespan=lifespan,
    )

    cors_raw = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
    allow_origins = [origin.strip() for origin in cors_raw.split(",") if origin.strip()]

    app.add_middleware(
        CORSMiddleware,
        allow_origins=allow_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health", response_model=HealthResponse, tags=["system"])
    def health_check(request: Request) -> HealthResponse:
        detector: Detector = request.app.state.detector
        return HealthResponse(
            status="ok",
            detector=detector.name,
            model_name=detector.model_name,
        )

    @app.post("/predict", response_model=PredictResponse, tags=["inference"])
    async def predict(
        request: Request,
        file: UploadFile = File(..., description="Изображение со снимком сверху"),  # noqa: B008
        height_cm: float = Form(..., gt=0.0, description="Известная высота коробки (см)"),
        px_per_cm: float = Form(..., gt=0.0, description="Масштаб изображения (px/cm)"),
        conf_threshold: float = Form(
            0.25, gt=0.0, lt=1.0, description="Порог уверенности детекции"
        ),
    ) -> PredictResponse:
        for val, name in (
            (height_cm, "height_cm"),
            (px_per_cm, "px_per_cm"),
            (conf_threshold, "conf_threshold"),
        ):
            if not math.isfinite(val):
                raise HTTPException(
                    status_code=422,
                    detail=f"Параметр {name} должен быть конечным числом.",
                )

        raw_bytes = await file.read()
        if not raw_bytes:
            raise HTTPException(status_code=422, detail="Загружен пустой файл.")

        try:
            with Image.open(io.BytesIO(raw_bytes)) as img:
                image = img.convert("RGB")
        except (UnidentifiedImageError, OSError, ValueError) as exc:
            raise HTTPException(
                status_code=422,
                detail="Файл не является корректным изображением.",
            ) from exc

        img_w, img_h = image.size
        if img_w <= 0 or img_h <= 0:
            raise HTTPException(
                status_code=422,
                detail="Размеры изображения должны быть положительными.",
            )

        detector: Detector = request.app.state.detector
        raw_detections = detector.predict(image=image, conf_threshold=conf_threshold)

        detections: list[DetectionResult] = []
        for idx, raw in enumerate(raw_detections, start=1):
            measurement = calculate_box_measurement(
                bbox_xyxy=raw.bbox_xyxy,
                px_per_cm=px_per_cm,
                height_cm=height_cm,
            )
            detections.append(
                DetectionResult(
                    id=idx,
                    class_name=raw.class_name,
                    confidence=round(float(raw.confidence), 4),
                    bbox=[round(float(c), 2) for c in raw.bbox_xyxy],
                    width_px=round(measurement.width_px, 2),
                    length_px=round(measurement.length_px, 2),
                    width_cm=round(measurement.width_cm, 2),
                    length_cm=round(measurement.length_cm, 2),
                    volume_cm3=round(measurement.volume_cm3, 2),
                )
            )

        return PredictResponse(
            image_width=img_w,
            image_height=img_h,
            height_cm=height_cm,
            px_per_cm=px_per_cm,
            count=len(detections),
            detections=detections,
        )

    return app


app = create_app()
