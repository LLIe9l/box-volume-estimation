"""Интеграционные тесты FastAPI-приложения (TDD для Шага 4.1)."""

from __future__ import annotations

import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from PIL.ExifTags import IFD

from app.main import create_app


def _make_png_bytes(width: int = 1280, height: int = 720) -> bytes:
    """Создаёт валидное PNG-изображение в памяти для тестов."""
    img = Image.new("RGB", (width, height), color=(240, 240, 240))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture()
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """Тестовый клиент FastAPI со стаб-детектором."""
    monkeypatch.setenv("DETECTOR", "stub")
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client


def test_health_check(client: TestClient):
    """Проверка эндпоинта GET /health."""
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["detector"] == "stub"


def test_docs_and_openapi(client: TestClient):
    """Проверка доступности Swagger UI и OpenAPI-схемы."""
    docs_resp = client.get("/docs")
    assert docs_resp.status_code == 200

    openapi_resp = client.get("/openapi.json")
    assert openapi_resp.status_code == 200
    schema = openapi_resp.json()
    assert "/predict" in schema["paths"]


def test_predict_success(client: TestClient):
    """Успешный сценарий POST /predict со стаб-детектором."""
    img_bytes = _make_png_bytes(1280, 720)
    resp = client.post(
        "/predict",
        files={"file": ("boxes.png", img_bytes, "image/png")},
        data={"height_cm": "20.0", "px_per_cm": "10.0", "conf_threshold": "0.25"},
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["image_width"] == 1280
    assert body["image_height"] == 720
    assert body["height_cm"] == pytest.approx(20.0)
    assert body["px_per_cm"] == pytest.approx(10.0)
    assert body["px_per_cm_source"] == "manual"
    assert body["count"] == 2
    assert len(body["detections"]) == 2

    first = body["detections"][0]
    assert first["id"] == 1
    assert first["class_name"] == "box"
    assert first["confidence"] == pytest.approx(0.91)
    assert first["bbox"] == pytest.approx([120.0, 80.0, 420.0, 280.0])
    assert first["width_px"] == pytest.approx(300.0)
    assert first["length_px"] == pytest.approx(200.0)
    assert first["width_cm"] == pytest.approx(30.0)
    assert first["length_cm"] == pytest.approx(20.0)
    assert first["volume_cm3"] == pytest.approx(12000.0)


def test_predict_empty_detections_when_high_conf(client: TestClient):
    """При высоком пороге уверенности список детекций пуст, но ответ 200 OK."""
    img_bytes = _make_png_bytes(800, 600)
    resp = client.post(
        "/predict",
        files={"file": ("empty.png", img_bytes, "image/png")},
        data={"height_cm": "15.0", "px_per_cm": "10.0", "conf_threshold": "0.99"},
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["count"] == 0
    assert body["detections"] == []


@pytest.mark.parametrize(
    ("height_cm", "px_per_cm", "conf_threshold"),
    [
        ("0", "10", "0.25"),
        ("-5", "10", "0.25"),
        ("10", "0", "0.25"),
        ("10", "-2", "0.25"),
        ("10", "10", "0.0"),
        ("10", "10", "-0.1"),
        ("10", "10", "1.5"),
        ("nan", "10", "0.25"),
        ("10", "inf", "0.25"),
    ],
)
def test_predict_invalid_numeric_params(
    client: TestClient,
    height_cm: str,
    px_per_cm: str,
    conf_threshold: str,
):
    """Некорректные числовые параметры должны возвращать 422."""
    img_bytes = _make_png_bytes(640, 480)
    resp = client.post(
        "/predict",
        files={"file": ("test.png", img_bytes, "image/png")},
        data={
            "height_cm": height_cm,
            "px_per_cm": px_per_cm,
            "conf_threshold": conf_threshold,
        },
    )
    assert resp.status_code == 422


def test_predict_conf_threshold_one_allowed(client: TestClient):
    """Граничное значение conf_threshold=1.0 допустимо по SPEC.md."""
    img_bytes = _make_png_bytes(800, 600)
    resp = client.post(
        "/predict",
        files={"file": ("test.png", img_bytes, "image/png")},
        data={"height_cm": "15.0", "px_per_cm": "10.0", "conf_threshold": "1.0"},
    )
    assert resp.status_code == 200
    assert resp.json()["count"] == 0


def test_predict_default_conf_threshold(client: TestClient):
    """Параметр conf_threshold необязателен и по умолчанию равен 0.25."""
    img_bytes = _make_png_bytes(1280, 720)
    resp = client.post(
        "/predict",
        files={"file": ("test.png", img_bytes, "image/png")},
        data={"height_cm": "20.0", "px_per_cm": "10.0"},
    )
    assert resp.status_code == 200
    assert resp.json()["count"] == 2


def test_predict_decompression_bomb_returns_422(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
):
    """DecompressionBombError должен возвращать 422, а не 500."""
    def _raise_bomb(*_args, **_kwargs):
        raise Image.DecompressionBombError("bomb")

    monkeypatch.setattr(Image, "open", _raise_bomb)
    img_bytes = _make_png_bytes(64, 64)
    resp = client.post(
        "/predict",
        files={"file": ("bomb.png", img_bytes, "image/png")},
        data={"height_cm": "10.0", "px_per_cm": "10.0"},
    )
    assert resp.status_code == 422


def test_frontend_static_serving(client: TestClient):
    """Проверка раздачи статического фронтенда на / и /assets/*."""
    index_resp = client.get("/")
    assert index_resp.status_code == 200
    assert "text/html" in index_resp.headers.get("content-type", "")
    assert "assets/js/main.js" in index_resp.text

    css_resp = client.get("/assets/css/styles.css")
    assert css_resp.status_code == 200

    js_resp = client.get("/assets/js/main.js")
    assert js_resp.status_code == 200


def _make_jpeg_with_focal(width: int, height: int, focal_35mm: int) -> bytes:
    """Создаёт JPEG с тегом FocalLengthIn35mmFilm в EXIF."""
    img = Image.new("RGB", (width, height), color=(230, 230, 230))
    exif = Image.Exif()
    exif[IFD.Exif] = {0xA405: focal_35mm}
    buf = io.BytesIO()
    img.save(buf, format="JPEG", exif=exif)
    return buf.getvalue()


def test_predict_auto_px_per_cm_from_exif(client: TestClient):
    """При переданном camera_height_cm и наличии EXIF масштаб вычисляется автоматически."""
    img_bytes = _make_jpeg_with_focal(1280, 720, focal_35mm=26)
    resp = client.post(
        "/predict",
        files={"file": ("poco.jpg", img_bytes, "image/jpeg")},
        data={"height_cm": "20.0", "camera_height_cm": "50.0"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["px_per_cm_source"] == "exif"
    # (26 * 1280 / 36) / 50 = 18.4889
    assert body["px_per_cm"] == pytest.approx(18.4889, rel=1e-3)
    assert body["count"] == 2


def test_predict_auto_px_per_cm_portrait_matches_landscape(client: TestClient):
    """Портретный кадр (720x1280) даёт тот же px_per_cm, что и ландшафтный (1280x720)."""
    landscape = _make_jpeg_with_focal(1280, 720, focal_35mm=26)
    portrait = _make_jpeg_with_focal(720, 1280, focal_35mm=26)

    resp_l = client.post(
        "/predict",
        files={"file": ("land.jpg", landscape, "image/jpeg")},
        data={"height_cm": "20.0", "camera_height_cm": "50.0"},
    )
    resp_p = client.post(
        "/predict",
        files={"file": ("port.jpg", portrait, "image/jpeg")},
        data={"height_cm": "20.0", "camera_height_cm": "50.0"},
    )
    assert resp_l.status_code == 200
    assert resp_p.status_code == 200
    assert resp_p.json()["px_per_cm"] == pytest.approx(resp_l.json()["px_per_cm"], rel=1e-4)


def test_predict_camera_height_without_exif_returns_422(client: TestClient):
    """Если задан camera_height_cm, но EXIF-тега нет, возвращается 422."""
    img_bytes = _make_png_bytes(800, 600)
    resp = client.post(
        "/predict",
        files={"file": ("no_exif.png", img_bytes, "image/png")},
        data={"height_cm": "20.0", "camera_height_cm": "50.0"},
    )
    assert resp.status_code == 422
    assert "FocalLengthIn35mmFilm" in resp.json()["detail"]


def test_predict_missing_both_scale_params_returns_422(client: TestClient):
    """Если не переданы ни px_per_cm, ни camera_height_cm, возвращается 422."""
    img_bytes = _make_png_bytes(800, 600)
    resp = client.post(
        "/predict",
        files={"file": ("test.png", img_bytes, "image/png")},
        data={"height_cm": "20.0"},
    )
    assert resp.status_code == 422


def test_predict_invalid_camera_height_returns_422(client: TestClient):
    """Отрицательная или нулевая camera_height_cm возвращает 422."""
    img_bytes = _make_png_bytes(800, 600)
    resp = client.post(
        "/predict",
        files={"file": ("test.png", img_bytes, "image/png")},
        data={"height_cm": "20.0", "camera_height_cm": "0"},
    )
    assert resp.status_code == 422


@pytest.mark.parametrize(
    ("filename", "payload", "content_type"),
    [
        ("empty.png", b"", "image/png"),
        ("broken.png", b"not-an-image-bytes", "image/png"),
    ],
)
def test_predict_invalid_or_empty_file(
    client: TestClient,
    filename: str,
    payload: bytes,
    content_type: str,
):
    """Пустой или повреждённый файл должен возвращать 422, а не 500."""
    resp = client.post(
        "/predict",
        files={"file": (filename, payload, content_type)},
        data={"height_cm": "20.0", "px_per_cm": "10.0"},
    )
    assert resp.status_code == 422
