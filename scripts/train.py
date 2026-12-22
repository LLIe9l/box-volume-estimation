"""Скрипт дообучения модели YOLO26n на одноклассном датасете коробок."""

from __future__ import annotations

import argparse
from pathlib import Path


def parse_args() -> argparse.Namespace:
    """Разбирает аргументы командной строки для обучения."""
    parser = argparse.ArgumentParser(
        description="Fine-tuning YOLO26n для детектирования прямоугольных коробок (1 класс: box)."
    )
    parser.add_argument(
        "--data",
        type=Path,
        default=Path("data/data.yaml"),
        help="Путь к конфигурации датасета (по умолчанию: data/data.yaml)",
    )
    parser.add_argument(
        "--model",
        type=str,
        default="yolo26n.pt",
        help="Путь к предобученным весам (по умолчанию: yolo26n.pt)",
    )
    parser.add_argument("--epochs", type=int, default=50, help="Число эпох (по умолчанию: 50)")
    parser.add_argument("--imgsz", type=int, default=640, help="Размер входа (по умолчанию: 640)")
    parser.add_argument("--batch", type=int, default=16, help="Размер батча (по умолчанию: 16)")
    parser.add_argument(
        "--patience",
        type=int,
        default=15,
        help="Early stopping patience (по умолчанию: 15)",
    )
    parser.add_argument("--seed", type=int, default=42, help="Seed (по умолчанию: 42)")
    parser.add_argument(
        "--device",
        type=str,
        default="0",
        help="Устройство обучения: '0' для CUDA GPU или 'cpu' (по умолчанию: '0')",
    )
    parser.add_argument(
        "--project",
        type=str,
        default="runs/train",
        help="Корневая папка для результатов обучения (по умолчанию: runs/train)",
    )
    parser.add_argument(
        "--name",
        type=str,
        default="exp",
        help="Имя эксперимента (по умолчанию: exp)",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=0,
        help="Количество воркеров DataLoader (по умолчанию: 0 для стабильности на Windows)",
    )
    return parser.parse_args()


def main() -> int:
    """Точка входа обучения модели."""
    args = parse_args()

    import torch
    from ultralytics import YOLO

    cuda_available = torch.cuda.is_available()
    print(f"torch.cuda.is_available(): {cuda_available}")
    if cuda_available:
        print(f"torch.cuda.get_device_name(0): {torch.cuda.get_device_name(0)}")
    else:
        print("ВНИМАНИЕ: CUDA недоступна, переключение на CPU может занять больше времени.")

    device = args.device if cuda_available or args.device == "cpu" else "cpu"

    model = YOLO(args.model)
    results = model.train(
        data=str(args.data),
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        patience=args.patience,
        seed=args.seed,
        device=device,
        workers=args.workers,
        project=args.project,
        name=args.name,
    )

    save_dir = getattr(results, "save_dir", Path(args.project) / args.name)
    print(f"Обучение завершено. Артефакты сохранены в: {save_dir}")
    print(f"Лучшие веса: {Path(save_dir) / 'weights' / 'best.pt'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
