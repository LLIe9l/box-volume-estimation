"""Стаб-детектор для детерминированного тестирования API без загрузки весов."""

from __future__ import annotations

from PIL import Image

from app.detector import Detector, RawDetection

_STUB_FIXTURES: tuple[RawDetection, ...] = (
    RawDetection(
        class_name="box",
        confidence=0.91,
        bbox_xyxy=(120.0, 80.0, 420.0, 280.0),
    ),
    RawDetection(
        class_name="box",
        confidence=0.84,
        bbox_xyxy=(500.0, 300.0, 650.0, 400.0),
    ),
)


class StubDetector(Detector):
    """Заглушка детектора, возвращающая фиксированные рамки из фикстуры."""

    name = "stub"
    model_name = "stub-fixture"

    def predict(self, image: Image.Image, conf_threshold: float = 0.25) -> list[RawDetection]:
        """Фильтрует фиктивные рамки по порогу уверенности и границам изображения."""
        img_w, img_h = image.size
        results: list[RawDetection] = []

        for item in _STUB_FIXTURES:
            if item.confidence < conf_threshold:
                continue
            x1, y1, x2, y2 = item.bbox_xyxy
            clamped_x1 = max(0.0, min(x1, float(img_w)))
            clamped_y1 = max(0.0, min(y1, float(img_h)))
            clamped_x2 = max(0.0, min(x2, float(img_w)))
            clamped_y2 = max(0.0, min(y2, float(img_h)))
            if clamped_x2 > clamped_x1 and clamped_y2 > clamped_y1:
                results.append(
                    RawDetection(
                        class_name=item.class_name,
                        confidence=item.confidence,
                        bbox_xyxy=(clamped_x1, clamped_y1, clamped_x2, clamped_y2),
                    )
                )

        return results
