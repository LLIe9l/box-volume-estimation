"""Скрипт оценки обученных весов YOLO на тестовой выборке (mAP50, Precision, Recall)."""

import json
from pathlib import Path

from ultralytics import YOLO

# Параметры запуска (задаются здесь)
WEIGHTS = "models/best.pt"
DATA = "data/data.yaml"
SPLIT = "test"
IMGSZ = 640
CONF = 0.25
IOU = 0.45
WORKERS = 0

metrics = YOLO(WEIGHTS).val(
    data=DATA,
    split=SPLIT,
    imgsz=IMGSZ,
    conf=CONF,
    iou=IOU,
    workers=WORKERS,
    project="runs/eval",
    name="test_eval",
)

box = metrics.box
payload = {
    "weights": WEIGHTS,
    "split": SPLIT,
    "mAP50": float(box.map50),
    "mAP50-95": float(box.map),
    "precision": float(box.mp),
    "recall": float(box.mr),
}

out_path = Path("runs/eval/metrics.json")
out_path.parent.mkdir(parents=True, exist_ok=True)
out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"Метрики ({SPLIT}): mAP50={payload['mAP50']:.4f}, mAP50-95={payload['mAP50-95']:.4f}")
