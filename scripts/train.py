"""Скрипт дообучения модели YOLO26n на одноклассном датасете коробок."""

import argparse
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Обучение YOLO26n на датасете коробок (1 класс: box).")
    parser.add_argument("--data", type=Path, default=Path("data/data.yaml"), help="Путь к data.yaml")
    parser.add_argument("--epochs", type=int, default=10, help="Число эпох (по умолчанию: 10)")
    parser.add_argument("--batch", type=int, default=8, help="Размер батча (по умолчанию: 8)")
    parser.add_argument("--device", type=str, default="0", help="Устройство: '0' (GPU) или 'cpu'")
    args = parser.parse_args()

    import torch
    from ultralytics import YOLO

    device = args.device if torch.cuda.is_available() or args.device == "cpu" else "cpu"
    model = YOLO("yolo26n.pt")
    results = model.train(
        data=str(args.data),
        epochs=args.epochs,
        imgsz=640,
        batch=args.batch,
        patience=15,
        seed=42,
        device=device,
        workers=0,
        project="runs/train",
        name="exp",
    )

    save_dir = getattr(results, "save_dir", Path("runs/train/exp"))
    print(f"Обучение завершено. Лучшие веса: {Path(save_dir) / 'weights' / 'best.pt'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
