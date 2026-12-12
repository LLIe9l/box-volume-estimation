"""Скрипт оценки обученных весов YOLO на тестовой выборке (mAP50, Precision, Recall)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def parse_args() -> argparse.Namespace:
    """Разбирает аргументы командной строки для оценки модели."""
    parser = argparse.ArgumentParser(
        description="Оценка дообученной модели YOLO на split='test' и сохранение metrics.json."
    )
    parser.add_argument(
        "--weights",
        type=Path,
        default=Path("runs/train/exp/weights/best.pt"),
        help="Путь к весам best.pt (по умолчанию: runs/train/exp/weights/best.pt)",
    )
    parser.add_argument(
        "--data",
        type=Path,
        default=Path("data/data.yaml"),
        help="Путь к data.yaml (по умолчанию: data/data.yaml)",
    )
    parser.add_argument(
        "--split",
        type=str,
        default="test",
        help="Выборка для оценки (по умолчанию: test)",
    )
    parser.add_argument("--imgsz", type=int, default=640, help="Размер входа (по умолчанию: 640)")
    parser.add_argument("--conf", type=float, default=0.25, help="Порог confidence (0.25)")
    parser.add_argument("--iou", type=float, default=0.45, help="Порог NMS IoU (0.45)")
    parser.add_argument(
        "--project",
        type=str,
        default="runs/eval",
        help="Папка для графиков оценки (по умолчанию: runs/eval)",
    )
    parser.add_argument(
        "--name",
        type=str,
        default="test_eval",
        help="Имя подпапки оценки (по умолчанию: test_eval)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("runs/eval/metrics.json"),
        help="Путь для сохранения metrics.json (по умолчанию: runs/eval/metrics.json)",
    )
    return parser.parse_args()


def main() -> int:
    """Точка входа оценки модели на тестовом наборе."""
    args = parse_args()

    from ultralytics import YOLO

    model = YOLO(str(args.weights))
    metrics = model.val(
        data=str(args.data),
        split=args.split,
        imgsz=args.imgsz,
        conf=args.conf,
        iou=args.iou,
        project=args.project,
        name=args.name,
    )

    save_dir = Path(getattr(metrics, "save_dir", Path(args.project) / args.name))
    box_metrics = metrics.box

    artifacts: dict[str, str | None] = {}
    for key, filename in (
        ("confusion_matrix", "confusion_matrix.png"),
        ("confusion_matrix_normalized", "confusion_matrix_normalized.png"),
        ("pr_curve", "BoxPR_curve.png"),
        ("f1_curve", "BoxF1_curve.png"),
    ):
        candidate = save_dir / filename
        artifacts[key] = str(candidate) if candidate.is_file() else None

    payload = {
        "weights": str(args.weights),
        "split": args.split,
        "conf": args.conf,
        "iou": args.iou,
        "mAP50": float(box_metrics.map50),
        "mAP50-95": float(box_metrics.map),
        "precision": float(box_metrics.mp),
        "recall": float(box_metrics.mr),
        "save_dir": str(save_dir),
        "artifacts": artifacts,
    }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Метрики сохранены в {args.output}: mAP50={payload['mAP50']:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
