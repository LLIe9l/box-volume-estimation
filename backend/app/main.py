"""Серверная часть приложения (FastAPI) для детектирования коробок и оценки объёма."""

from __future__ import annotations

import io
import math
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageOps, UnidentifiedImageError

from app.detector import Detector
from app.detector_stub import StubDetector
from app.exif import read_focal_length_35mm
from app.geometry import calculate_box_measurement, compute_px_per_cm
from app.schemas import DetectionResult, HealthResponse, PredictResponse

MAX_IMAGE_SIZE_BYTES = 20 * 1024 * 1024  # 20 МБ
_FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"
_FRONTEND_ASSETS_DIR = _FRONTEND_DIR / "assets"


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
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    if _FRONTEND_ASSETS_DIR.is_dir():
        app.mount(
            "/assets",
            StaticFiles(directory=str(_FRONTEND_ASSETS_DIR)),
            name="assets",
        )

    @app.get("/", include_in_schema=False)
    def serve_frontend() -> FileResponse:
        index_path = _FRONTEND_DIR / "index.html"
        if not index_path.is_file():
            raise HTTPException(status_code=404, detail="Frontend index.html не найден.")
        return FileResponse(index_path)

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
        px_per_cm: float | None = Form(
            default=None, gt=0.0, description="Масштаб изображения (px/cm)"
        ),
        camera_height_cm: float | None = Form(
            default=None,
            gt=0.0,
            description="Физическая высота камеры над плоскостью коробок (см)",
        ),
        conf_threshold: float = Form(
            0.25, gt=0.0, le=1.0, description="Порог уверенности детекции"
        ),
    ) -> PredictResponse:
        for val, name in (
            (height_cm, "height_cm"),
            (px_per_cm, "px_per_cm"),
            (camera_height_cm, "camera_height_cm"),
            (conf_threshold, "conf_threshold"),
        ):
            if val is not None and not math.isfinite(val):
                raise HTTPException(
                    status_code=422,
                    detail=f"Параметр {name} должен быть конечным числом.",
                )

        if camera_height_cm is None and px_per_cm is None:
            raise HTTPException(
                status_code=422,
                detail="Укажите px_per_cm или camera_height_cm.",
            )

        raw_bytes = await file.read(MAX_IMAGE_SIZE_BYTES + 1)
        if not raw_bytes:
            raise HTTPException(status_code=422, detail="Загружен пустой файл.")
        if len(raw_bytes) > MAX_IMAGE_SIZE_BYTES:
            raise HTTPException(
                status_code=422,
                detail="Размер файла превышает максимально допустимые 20 МБ.",
            )

        try:
            with Image.open(io.BytesIO(raw_bytes)) as img:
                transposed = ImageOps.exif_transpose(img)
                image = transposed.convert("RGB")
        except (
            UnidentifiedImageError,
            Image.DecompressionBombError,
            OSError,
            ValueError,
        ) as exc:
            raise HTTPException(
                status_code=422,
                detail="Файл не является корректным изображением или превышает допустимый размер.",
            ) from exc

        img_w, img_h = image.size
        if img_w <= 0 or img_h <= 0:
            raise HTTPException(
                status_code=422,
                detail="Размеры изображения должны быть положительными.",
            )

        if camera_height_cm is not None:
            f_35mm = read_focal_length_35mm(raw_bytes)
            if f_35mm is None:
                raise HTTPException(
                    status_code=422,
                    detail=(
                        "В EXIF изображения нет FocalLengthIn35mmFilm; "
                        "введите px_per_cm вручную"
                    ),
                )
            effective_px_per_cm = compute_px_per_cm(f_35mm, max(img_w, img_h), camera_height_cm)
            px_per_cm_source = "exif"
        else:
            assert px_per_cm is not None
            effective_px_per_cm = px_per_cm
            px_per_cm_source = "manual"

        detector: Detector = request.app.state.detector
        raw_detections = await run_in_threadpool(detector.predict, image, conf_threshold)

        detections: list[DetectionResult] = []
        for idx, raw in enumerate(raw_detections, start=1):
            try:
                measurement = calculate_box_measurement(
                    bbox_xyxy=raw.bbox_xyxy,
                    px_per_cm=effective_px_per_cm,
                    height_cm=height_cm,
                )
            except ValueError as exc:
                raise HTTPException(status_code=422, detail=str(exc)) from exc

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
            px_per_cm=round(effective_px_per_cm, 4),
            px_per_cm_source=px_per_cm_source,
            count=len(detections),
            detections=detections,
        )

    return app


app = create_app()
