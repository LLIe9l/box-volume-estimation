"""Скрипт расчёта MAE ширины, длины и объёма на тестовой выборке относительно ручной разметки."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

# Добавляем backend/ в sys.path, чтобы скрипт запускался напрямую из корня проекта.
_BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from app.geometry import (  # noqa: E402
    BBoxXYXY,
    calculate_box_measurement,
    calculate_iou,
    yolo_norm_to_xyxy,
)

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


@dataclass(frozen=True)
class MatchedPairRow:
    """Строка отчёта mae.csv для одной сопоставленной пары GT ↔ Pred."""

    image: str
    gt_id: int
    pred_id: int
    iou: float
    width_err_px: float
    length_err_px: float
    width_err_cm: float
    length_err_cm: float
    volume_err_cm3: float


def load_yolo_gt_boxes(
    label_path: Path,
    image_width: int,
    image_height: int,
) -> list[BBoxXYXY]:
    """Читает файл разметки YOLO (.txt) и переводит рамки в пиксели (x1, y1, x2, y2)."""
    if not label_path.is_file():
        return []

    boxes: list[BBoxXYXY] = []
    for raw_line in label_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) != 5:
            continue
        _, xc, yc, w, h = parts
        boxes.append(
            yolo_norm_to_xyxy(
                x_center=float(xc),
                y_center=float(yc),
                width=float(w),
                height=float(h),
                image_width=image_width,
                image_height=image_height,
            )
        )
    return boxes


def evaluate_image_boxes(
    image_name: str,
    gt_boxes: list[BBoxXYXY],
    pred_boxes: list[BBoxXYXY],
    px_per_cm: float,
    height_cm: float,
    iou_threshold: float = 0.5,
) -> list[MatchedPairRow]:
    """Сопоставляет рамки GT и предсказания по IoU >= iou_threshold и считает ошибки."""
    if not gt_boxes or not pred_boxes:
        return []

    candidates: list[tuple[float, int, int]] = []
    for g_idx, gt in enumerate(gt_boxes):
        for p_idx, pred in enumerate(pred_boxes):
            iou = calculate_iou(gt, pred)
            if iou >= iou_threshold:
                candidates.append((iou, g_idx, p_idx))

    candidates.sort(key=lambda item: item[0], reverse=True)

    used_gt: set[int] = set()
    used_pred: set[int] = set()
    rows: list[MatchedPairRow] = []

    for iou, g_idx, p_idx in candidates:
        if g_idx in used_gt or p_idx in used_pred:
            continue
        used_gt.add(g_idx)
        used_pred.add(p_idx)

        gt_m = calculate_box_measurement(gt_boxes[g_idx], px_per_cm=px_per_cm, height_cm=height_cm)
        pred_m = calculate_box_measurement(
            pred_boxes[p_idx], px_per_cm=px_per_cm, height_cm=height_cm
        )

        rows.append(
            MatchedPairRow(
                image=image_name,
                gt_id=g_idx + 1,
                pred_id=p_idx + 1,
                iou=round(iou, 4),
                width_err_px=round(abs(pred_m.width_px - gt_m.width_px), 4),
                length_err_px=round(abs(pred_m.length_px - gt_m.length_px), 4),
                width_err_cm=round(abs(pred_m.width_cm - gt_m.width_cm), 4),
                length_err_cm=round(abs(pred_m.length_cm - gt_m.length_cm), 4),
                volume_err_cm3=round(abs(pred_m.volume_cm3 - gt_m.volume_cm3), 4),
            )
        )

    return rows


def summarize_mae_rows(
    rows: list[MatchedPairRow],
    count_gt: int,
    count_pred: int,
) -> dict[str, Any]:
    """Агрегирует micro-average MAE по всем совпавшим объектам."""
    matched = len(rows)
    if matched == 0:
        return {
            "MAE_width_px": None,
            "MAE_length_px": None,
            "MAE_width_cm": None,
            "MAE_length_cm": None,
            "count_matched": 0,
            "count_gt": count_gt,
            "count_pred": count_pred,
        }

    return {
        "MAE_width_px": round(sum(r.width_err_px for r in rows) / matched, 4),
        "MAE_length_px": round(sum(r.length_err_px for r in rows) / matched, 4),
        "MAE_width_cm": round(sum(r.width_err_cm for r in rows) / matched, 4),
        "MAE_length_cm": round(sum(r.length_err_cm for r in rows) / matched, 4),
        "count_matched": matched,
        "count_gt": count_gt,
        "count_pred": count_pred,
    }


def write_mae_outputs(
    rows: list[MatchedPairRow],
    summary: dict[str, Any],
    csv_path: Path,
    summary_path: Path,
) -> None:
    """Сохраняет детальный отчёт mae.csv и сводку mae_summary.json."""
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "image",
        "gt_id",
        "pred_id",
        "iou",
        "width_err_px",
        "length_err_px",
        "width_err_cm",
        "length_err_cm",
        "volume_err_cm3",
    ]
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(asdict(row))

    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    """Разбирает аргументы командной строки."""
    parser = argparse.ArgumentParser(
        description="Расчёт MAE размеров и объёма на тестовой выборке."
    )
    parser.add_argument(
        "--weights",
        type=Path,
        default=Path("runs/train/exp/weights/best.pt"),
        help="Путь к весам best.pt",
    )
    parser.add_argument(
        "--images-dir",
        type=Path,
        default=Path("data/images/test"),
        help="Папка с тестовыми изображениями",
    )
    parser.add_argument(
        "--labels-dir",
        type=Path,
        default=Path("data/labels/test"),
        help="Папка с эталонной YOLO-разметкой",
    )
    parser.add_argument("--px-per-cm", type=float, default=10.0, help="Масштаб по умолчанию")
    parser.add_argument("--height-cm", type=float, default=20.0, help="Высота по умолчанию (см)")
    parser.add_argument(
        "--scales-json",
        type=Path,
        default=None,
        help="Опциональный JSON {filename: {px_per_cm, height_cm}} для каждого фото",
    )
    parser.add_argument("--conf", type=float, default=0.25, help="Порог confidence (0.25)")
    parser.add_argument("--iou", type=float, default=0.45, help="Порог NMS IoU (0.45)")
    parser.add_argument(
        "--match-iou",
        type=float,
        default=0.5,
        help="Порог IoU для сопоставления GT и предсказаний (0.5)",
    )
    parser.add_argument(
        "--csv-out",
        type=Path,
        default=Path("runs/eval/mae.csv"),
        help="Путь для сохранения mae.csv",
    )
    parser.add_argument(
        "--summary-out",
        type=Path,
        default=Path("runs/eval/mae_summary.json"),
        help="Путь для сохранения mae_summary.json",
    )
    return parser.parse_args()


def main() -> int:
    """Точка входа расчёта MAE на тестовых фото."""
    args = parse_args()

    from PIL import Image, ImageOps
    from ultralytics import YOLO

    scales_map: dict[str, dict[str, float]] = {}
    if args.scales_json and args.scales_json.is_file():
        scales_map = json.loads(args.scales_json.read_text(encoding="utf-8"))

    model = YOLO(str(args.weights))
    images = sorted(
        p
        for p in args.images_dir.iterdir()
        if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
    )

    all_rows: list[MatchedPairRow] = []
    total_gt = 0
    total_pred = 0

    for img_path in images:
        with Image.open(img_path) as raw_img:
            img = ImageOps.exif_transpose(raw_img).convert("RGB")
        img_w, img_h = img.size

        gt_boxes = load_yolo_gt_boxes(
            args.labels_dir / f"{img_path.stem}.txt",
            image_width=img_w,
            image_height=img_h,
        )
        total_gt += len(gt_boxes)

        results = model.predict(source=img, conf=args.conf, iou=args.iou, verbose=False)
        pred_boxes: list[BBoxXYXY] = []
        if results and results[0].boxes is not None and len(results[0].boxes) > 0:
            for coords in results[0].boxes.xyxy.cpu().tolist():
                x1, y1, x2, y2 = (float(c) for c in coords)
                if x2 > x1 and y2 > y1:
                    pred_boxes.append((x1, y1, x2, y2))
        total_pred += len(pred_boxes)

        meta = scales_map.get(img_path.name, {})
        px_per_cm = float(meta.get("px_per_cm", args.px_per_cm))
        height_cm = float(meta.get("height_cm", args.height_cm))

        all_rows.extend(
            evaluate_image_boxes(
                image_name=img_path.name,
                gt_boxes=gt_boxes,
                pred_boxes=pred_boxes,
                px_per_cm=px_per_cm,
                height_cm=height_cm,
                iou_threshold=args.match_iou,
            )
        )

    summary = summarize_mae_rows(all_rows, count_gt=total_gt, count_pred=total_pred)
    write_mae_outputs(all_rows, summary, args.csv_out, args.summary_out)
    print(f"MAE расчёт завершён: {summary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
