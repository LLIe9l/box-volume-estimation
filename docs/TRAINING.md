# Обучение и оценка модели YOLO26n (Этап 2)

## 1. Выбор модели и гиперпараметров
- **Базовая модель:** `yolo26n.pt` (Ultralytics nano-детектор), предобученные веса COCO с автоматической заменой классификационной головы на 1 класс (`box`).
- **Разрешение входа (`imgsz=640`):** оптимальный баланс скорости обучения/инференса и точности локализации границ коробок. На GPU NVIDIA GeForce RTX 3060 (12 ГБ VRAM) при необходимости допускается увеличение до `imgsz=1024` с `batch=8`.
- **Размер батча (`batch=16`):** уверенно помещается в 12 ГБ VRAM при `imgsz=640`.
- **Количество эпох и ранняя остановка (`epochs=50`, `patience=15`, `seed=42`):** предотвращает переобучение на компактном датасете (60–100 снимков) и обеспечивает воспроизводимость.
- **Требование к окружению:** `torch` с поддержкой CUDA (`cu126`), иначе обучение автоматически переключится на CPU.
- **Фактические параметры GPU-обучения:** `epochs=10`, `batch=8`, `device=0`, `imgsz=640`, `seed=42`, `workers=0`.
- **Путь к обученным весам:** `backend/runs/detect/runs/train/yolo26n_gpu_v2/weights/best.pt` (метрики `val` и `test` зафиксированы в [PROGRESS.md](../PROGRESS.md)).

## 2. Чек-лист перед запуском обучения
1. Снимки и `.txt`-метки разложены по `data/images/{train,val,test}` и `data/labels/{train,val,test}`.
2. Выполнена проверка целостности разметки без ошибок:
   ```bash
   python scripts/validate_dataset.py --data-dir data
   ```
3. Проверено, что в `test` находятся только собственные снимки с известным масштабом.

## 3. Команды запуска

### Обучение на GPU
```bash
python scripts/train.py --data data/data.yaml --epochs 10 --imgsz 640 --batch 8 --device 0 --workers 0 --name yolo26n_gpu_v2
```
Результаты обучения (`args.yaml`, `results.csv`, `weights/best.pt`) сохраняются в `runs/train/<name>/`.

### Оценка на `test` (`mAP50`, Precision, Recall)
```bash
python scripts/evaluate.py --weights runs/train/yolo26n_boxes/weights/best.pt --data data/data.yaml
```
Метрики и пути к `confusion_matrix.png` / `BoxPR_curve.png` сохраняются в `runs/eval/metrics.json`.

### Расчёт MAE размеров и объёма
```bash
python scripts/measure_mae.py --weights runs/train/yolo26n_boxes/weights/best.pt --px-per-cm 10.0 --height-cm 20.0
```
*(Для разных масштабов на фото можно передать `--scales-json path/to/scales.json`.)*
Детальная таблица сохраняется в `runs/eval/mae.csv`, сводка — в `runs/eval/mae_summary.json`.

## 4. Публикация `best.pt`
1. Скопируйте лучшие веса в `models/best.pt` (папка `models/` исключена из Git).
2. Проверьте работу API в реальном режиме: `DETECTOR=yolo uvicorn app.main:app --reload`.
3. При необходимости сохраните `models/best.pt` локально (в Git не коммитится).
