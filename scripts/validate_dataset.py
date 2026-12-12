"""Скрипт проверки целостности YOLO-датасета для классов коробок."""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from pathlib import Path

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
SPLITS = ("train", "val", "test")


@dataclass
class SplitReport:
    """Результат проверки одной выборки (train/val/test)."""

    split: str
    image_count: int = 0
    label_count: int = 0
    box_count: int = 0
    errors: list[str] = field(default_factory=list)


def validate_label_file(label_path: Path, expected_class_id: int = 0) -> tuple[int, list[str]]:
    """Проверяет один файл разметки YOLO. Возвращает число рамок и список ошибок."""
    errors: list[str] = []
    box_count = 0

    lines = label_path.read_text(encoding="utf-8").splitlines()
    for line_num, raw_line in enumerate(lines, start=1):
        line = raw_line.strip()
        if not line:
            continue

        parts = line.split()
        if len(parts) != 5:
            errors.append(
                f"{label_path.name}:{line_num}: ожидалось 5 значений, получено {len(parts)}"
            )
            continue

        try:
            class_id = int(parts[0])
            coords = [float(value) for value in parts[1:]]
        except ValueError:
            errors.append(f"{label_path.name}:{line_num}: некорректный формат чисел")
            continue

        if class_id != expected_class_id:
            errors.append(
                f"{label_path.name}:{line_num}: class_id={class_id}, ожидался {expected_class_id}"
            )

        xc, yc, w, h = coords
        if not (0.0 <= xc <= 1.0 and 0.0 <= yc <= 1.0):
            errors.append(
                f"{label_path.name}:{line_num}: центр ({xc}, {yc}) вне диапазона [0, 1]"
            )
        if not (0.0 < w <= 1.0 and 0.0 < h <= 1.0):
            errors.append(
                f"{label_path.name}:{line_num}: ширина/высота ({w}, {h}) должны быть в (0, 1]"
            )

        box_count += 1

    return box_count, errors


def validate_dataset(data_dir: Path) -> list[SplitReport]:
    """Проверяет выборки train, val, test в каталоге data_dir."""
    reports: list[SplitReport] = []

    for split in SPLITS:
        report = SplitReport(split=split)
        images_dir = data_dir / "images" / split
        labels_dir = data_dir / "labels" / split

        if not images_dir.exists() or not labels_dir.exists():
            report.errors.append(
                f"Отсутствует каталог {images_dir} или {labels_dir}"
            )
            reports.append(report)
            continue

        images = {
            p.stem: p
            for p in images_dir.iterdir()
            if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
        }
        labels = {
            p.stem: p
            for p in labels_dir.iterdir()
            if p.is_file() and p.suffix.lower() == ".txt"
        }

        report.image_count = len(images)
        report.label_count = len(labels)

        for stem in sorted(set(images) - set(labels)):
            report.errors.append(f"Нет файла разметки для изображения: {images[stem].name}")

        for stem in sorted(set(labels) - set(images)):
            report.errors.append(f"Лишний файл разметки без изображения: {labels[stem].name}")

        for stem in sorted(set(images) & set(labels)):
            boxes, file_errors = validate_label_file(labels[stem])
            report.box_count += boxes
            report.errors.extend(file_errors)

        reports.append(report)

    return reports


def main() -> int:
    """Точка входа CLI для проверки датасета."""
    parser = argparse.ArgumentParser(description="Проверка целостности YOLO-датасета.")
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=Path("data"),
        help="Путь к корневой папке датасета (по умолчанию: data)",
    )
    args = parser.parse_args()

    reports = validate_dataset(args.data_dir)
    has_errors = False

    for report in reports:
        print(
            f"[{report.split}] изображений: {report.image_count}, "
            f"разметки: {report.label_count}, рамок: {report.box_count}"
        )
        for err in report.errors:
            has_errors = True
            print(f"  ERROR: {err}")

    return 1 if has_errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
