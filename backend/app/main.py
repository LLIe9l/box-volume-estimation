"""Серверная часть приложения (FastAPI) для детектирования коробок и оценки объёма."""

import io
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageOps, UnidentifiedImageError

from app.detector_yolo import YoloDetector
from app.exif import read_focal_length_35mm
from app.geometry import calculate_box_measurement, compute_px_per_cm
from app.schemas import DetectionResult, HealthResponse, PredictResponse

MAX_IMAGE_SIZE_BYTES = 20 * 1024 * 1024  # 20 МБ
_FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"
_FRONTEND_ASSETS_DIR = _FRONTEND_DIR / "assets"

app = FastAPI(
    title="Box Volume Estimator API",
    description=(
        "API для детектирования прямоугольных коробок на снимке сверху "
        "и оценки их линейных размеров и объёма при известной высоте."
    ),
    version="0.1.0",
)

detector = YoloDetector()

if _FRONTEND_ASSETS_DIR.is_dir():
    app.mount("/assets", StaticFiles(directory=str(_FRONTEND_ASSETS_DIR)), name="assets")


@app.get("/", include_in_schema=False)
def serve_frontend() -> FileResponse:
    index_path = _FRONTEND_DIR / "index.html"
    if not index_path.is_file():
        raise HTTPException(status_code=404, detail="Frontend index.html не найден.")
    return FileResponse(index_path)


@app.get("/health", response_model=HealthResponse, tags=["system"])
def health_check() -> HealthResponse:
    return HealthResponse(status="ok", detector=detector.name, model_name=detector.model_name)


@app.post("/predict", response_model=PredictResponse, tags=["inference"])
def predict(
    file: UploadFile = File(..., description="Изображение со снимком сверху"),  # noqa: B008
    height_cm: float = Form(..., gt=0.0, description="Известная высота коробки (см)"),
    camera_height_cm: float = Form(
        ...,
        gt=0.0,
        description="Физическая высота камеры над плоскостью коробок (см)",
    ),
    conf_threshold: float = Form(0.25, gt=0.0, le=1.0, description="Порог уверенности детекции"),
) -> PredictResponse:
    raw_bytes = file.file.read(MAX_IMAGE_SIZE_BYTES + 1)
    if not raw_bytes:
        raise HTTPException(status_code=422, detail="Загружен пустой файл.")
    if len(raw_bytes) > MAX_IMAGE_SIZE_BYTES:
        raise HTTPException(
            status_code=422,
            detail="Размер файла превышает максимально допустимые 20 МБ.",
        )

    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            image = ImageOps.exif_transpose(img).convert("RGB")
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError) as exc:
        raise HTTPException(
            status_code=422,
            detail="Файл не является корректным изображением или превышает допустимый размер.",
        ) from exc

    img_w, img_h = image.size
    f_35mm = read_focal_length_35mm(raw_bytes)
    if f_35mm is None:
        raise HTTPException(
            status_code=422,
            detail="В EXIF изображения нет FocalLengthIn35mmFilm; масштаб не может быть вычислен",
        )
    effective_px_per_cm = compute_px_per_cm(f_35mm, max(img_w, img_h), camera_height_cm)

    raw_detections = detector.predict(image, conf_threshold)
    detections: list[DetectionResult] = []
    for idx, raw in enumerate(raw_detections, start=1):
        m = calculate_box_measurement(
            bbox_xyxy=raw["bbox_xyxy"],
            px_per_cm=effective_px_per_cm,
            height_cm=height_cm,
        )
        detections.append(
            DetectionResult(
                id=idx,
                class_name=raw["class_name"],
                confidence=round(float(raw["confidence"]), 4),
                bbox=[round(float(c), 2) for c in raw["bbox_xyxy"]],
                width_px=round(m["width_px"], 2),
                length_px=round(m["length_px"], 2),
                width_cm=round(m["width_cm"], 2),
                length_cm=round(m["length_cm"], 2),
                volume_cm3=round(m["volume_cm3"], 2),
            )
        )

    return PredictResponse(
        image_width=img_w,
        image_height=img_h,
        height_cm=height_cm,
        px_per_cm=round(effective_px_per_cm, 4),
        count=len(detections),
        detections=detections,
    )
