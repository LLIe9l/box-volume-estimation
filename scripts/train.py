"""Скрипт дообучения модели YOLO26n на одноклассном датасете коробок."""

from pathlib import Path

import torch
from ultralytics import YOLO

# Параметры запуска (задаются здесь)
DATA = "data/data.yaml"
EPOCHS = 10
BATCH = 8
DEVICE = "0"
IMGSZ = 640
WORKERS = 0

device = DEVICE if torch.cuda.is_available() or DEVICE == "cpu" else "cpu"
model = YOLO("yolo26n.pt")
results = model.train(
    data=DATA,
    epochs=EPOCHS,
    imgsz=IMGSZ,
    batch=BATCH,
    patience=15,
    seed=42,
    device=device,
    workers=WORKERS,
    project="runs/train",
    name="exp",
)

save_dir = getattr(results, "save_dir", Path("runs/train/exp"))
print(f"Обучение завершено. Лучшие веса: {Path(save_dir) / 'weights' / 'best.pt'}")
