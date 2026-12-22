# Датасет изображений коробок

Датасет содержит **468 изображений** прямоугольных коробок (вид сверху, top-down view) с разметкой в формате YOLO (1 класс: `0: box`).

- **Структура выборок (70 / 15 / 15):**
  - `train`: 328 изображений (`data/images/train/`, `data/labels/train/`)
  - `val`: 70 изображений (`data/images/val/`, `data/labels/val/`)
  - `test`: 70 изображений (`data/images/test/`, `data/labels/test/`)
- **Формат:** JPEG-изображения `box_001.jpg`..`box_468.jpg` и парные `.txt`-файлы с нормализованными координатами `<class_id> <x_center> <y_center> <width> <height>`.
- **Метаданные:** таблица [data/metadata.csv](../data/metadata.csv).
