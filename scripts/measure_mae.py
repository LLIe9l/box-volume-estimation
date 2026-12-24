"""Скрипт расчёта MAE ширины и длины (в пикселях) на тестовой выборке."""

import argparse
import csv
import json
from pathlib import Path
from typing import Any

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def yolo_norm_to_xyxy(
    xc: float, yc: float, w: float, h: float, img_w: int, img_h: int
) -> tuple[float, float, float, float]:
    """Переводит нормализованные координаты YOLO (xc, yc, w, h) в пиксели (x1, y1, x2, y2)."""
    half_w = (w * img_w) / 2.0
    half_h = (h * img_h) / 2.0
    cx = xc * img_w
    cy = yc * img_h
    return (cx - half_w, cy - half_h, cx + half_w, cy + half_h)


def calculate_iou(
    box_a: tuple[float, float, float, float],
    box_b: tuple[float, float, float, float],
) -> float:
    """Вычисляет Intersection over Union (IoU) для двух прямоугольных рамок."""
    inter_x1 = max(box_a[0], box_b[0])
    inter_y1 = max(box_a[1], box_b[1])
    inter_x2 = min(box_a[2], box_b[2])
    inter_y2 = min(box_a[3], box_b[3])

    inter_area = max(0.0, inter_x2 - inter_x1) * max(0.0, inter_y2 - inter_y1)
    area_a = max(0.0, box_a[2] - box_a[0]) * max(0.0, box_a[3] - box_a[1])
    area_b = max(0.0, box_b[2] - box_b[0]) * max(0.0, box_b[3] - box_b[1])
    union_area = area_a + area_b - inter_area
    return inter_area / union_area if union_area > 0.0 else 0.0


def match_predictions_to_ground_truth(
    pred_boxes: list[tuple[float, float, float, float]],
    gt_boxes: list[tuple[float, float, float, float]],
    iou_threshold: float = 0.5,
) -> list[tuple[int, int, float]]:
    """Жадно сопоставляет рамки pred и gt по убыванию IoU; возвращает (p_idx, g_idx, iou)."""
    candidates = [
        (calculate_iou(pred, gt), p_idx, g_idx)
        for p_idx, pred in enumerate(pred_boxes)
        for g_idx, gt in enumerate(gt_boxes)
        if calculate_iou(pred, gt) >= iou_threshold
    ]
    candidates.sort(key=lambda item: item[0], reverse=True)

    used_pred: set[int] = set()
    used_gt: set[int] = set()
    matches: list[tuple[int, int, float]] = []
    for iou, p_idx, g_idx in candidates:
        if p_idx not in used_pred and g_idx not in used_gt:
            used_pred.add(p_idx)
            used_gt.add(g_idx)
            matches.append((p_idx, g_idx, iou))
    return matches


def load_yolo_gt_boxes(
    label_path: Path, img_w: int, img_h: int
) -> list[tuple[float, float, float, float]]:
    """Читает файл разметки YOLO (.txt) и переводит рамки в пиксели."""
    if not label_path.is_file():
        return []
    boxes: list[tuple[float, float, float, float]] = []
    for raw_line in label_path.read_text(encoding="utf-8").splitlines():
        parts = raw_line.strip().split()
        if len(parts) == 5:
            _, xc, yc, w, h = parts
            boxes.append(yolo_norm_to_xyxy(float(xc), float(yc), float(w), float(h), img_w, img_h))
    return boxes


def main() -> int:
    parser = argparse.ArgumentParser(description="Расчёт MAE ширины и длины (px) на тестовой выборке.")
    parser.add_argument("--weights", type=Path, default=Path("runs/train/exp/weights/best.pt"))
    parser.add_argument("--images-dir", type=Path, default=Path("data/images/test"))
    parser.add_argument("--labels-dir", type=Path, default=Path("data/labels/test"))
    parser.add_argument("--conf", type=float, default=0.25)
    parser.add_argument("--iou", type=float, default=0.45)
    parser.add_argument("--match-iou", type=float, default=0.5)
    parser.add_argument("--csv-out", type=Path, default=Path("runs/eval/mae.csv"))
    parser.add_argument("--summary-out", type=Path, default=Path("runs/eval/mae_summary.json"))
    args = parser.parse_args()

    from PIL import Image, ImageOps
    from ultralytics import YOLO

    model = YOLO(str(args.weights))
    images = sorted(
        p for p in args.images_dir.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
    )

    rows: list[dict[str, Any]] = []
    total_gt = 0
    total_pred = 0

    for img_path in images:
        with Image.open(img_path) as raw_img:
            img = ImageOps.exif_transpose(raw_img).convert("RGB")
        img_w, img_h = img.size

        gt_boxes = load_yolo_gt_boxes(args.labels_dir / f"{img_path.stem}.txt", img_w, img_h)
        total_gt += len(gt_boxes)

        results = model.predict(source=img, conf=args.conf, iou=args.iou, verbose=False)
        pred_boxes: list[tuple[float, float, float, float]] = []
        if results and results[0].boxes is not None and len(results[0].boxes) > 0:
            for coords in results[0].boxes.xyxy.cpu().tolist():
                x1, y1, x2, y2 = (float(c) for c in coords)
                if x2 > x1 and y2 > y1:
                    pred_boxes.append((x1, y1, x2, y2))
        total_pred += len(pred_boxes)

        for p_idx, g_idx, iou in match_predictions_to_ground_truth(pred_boxes, gt_boxes, args.match_iou):
            px1, py1, px2, py2 = pred_boxes[p_idx]
            gx1, gy1, gx2, gy2 = gt_boxes[g_idx]
            rows.append(
                {
                    "image": img_path.name,
                    "gt_id": g_idx + 1,
                    "pred_id": p_idx + 1,
                    "iou": round(iou, 4),
                    "width_err_px": round(abs((px2 - px1) - (gx2 - gx1)), 4),
                    "length_err_px": round(abs((py2 - py1) - (gy2 - gy1)), 4),
                }
            )

    matched = len(rows)
    summary: dict[str, Any] = {
        "MAE_width_px": round(sum(r["width_err_px"] for r in rows) / matched, 4) if matched else None,
        "MAE_length_px": round(sum(r["length_err_px"] for r in rows) / matched, 4) if matched else None,
        "count_matched": matched,
        "count_gt": total_gt,
        "count_pred": total_pred,
    }

    args.csv_out.parent.mkdir(parents=True, exist_ok=True)
    args.summary_out.parent.mkdir(parents=True, exist_ok=True)
    with args.csv_out.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=["image", "gt_id", "pred_id", "iou", "width_err_px", "length_err_px"]
        )
        writer.writeheader()
        writer.writerows(rows)
    args.summary_out.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"MAE расчёт завершён: {summary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
