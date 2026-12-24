"""Скрипт оценки обученных весов YOLO на тестовой выборке (mAP50, Precision, Recall)."""

import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Оценка модели YOLO на тестовой выборке.")
    parser.add_argument(
        "--weights",
        type=Path,
        default=Path("runs/train/exp/weights/best.pt"),
        help="Путь к весам best.pt",
    )
    parser.add_argument("--data", type=Path, default=Path("data/data.yaml"), help="Путь к data.yaml")
    parser.add_argument("--split", type=str, default="test", help="Выборка: val или test")
    args = parser.parse_args()

    from ultralytics import YOLO

    metrics = YOLO(str(args.weights)).val(
        data=str(args.data),
        split=args.split,
        imgsz=640,
        conf=0.25,
        iou=0.45,
        project="runs/eval",
        name="test_eval",
    )

    box = metrics.box
    payload = {
        "weights": str(args.weights),
        "split": args.split,
        "mAP50": float(box.map50),
        "mAP50-95": float(box.map),
        "precision": float(box.mp),
        "recall": float(box.mr),
    }

    out_path = Path("runs/eval/metrics.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Метрики ({args.split}): mAP50={payload['mAP50']:.4f}, mAP50-95={payload['mAP50-95']:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
