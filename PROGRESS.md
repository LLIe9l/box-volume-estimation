# Журнал прогресса (PROGRESS.md)

## Текущий этап
**Проект завершён и развёрнут** — модель `YOLO26n` обучена на GPU (468 фото, 70/15/15), код упрощён под итоговую архитектуру, сервис работает по HTTPS на VPS Beget (`https://algobg.ru/`).

---

## Отслеживание разделов пояснительной записки

| Раздел | Название | Статус | Примечание |
| :--- | :--- | :--- | :--- |
| **1.1** | Детектирование объектов на изображениях | ✅ Готово | Описаны класс, bbox, confidence, IoU, mAP |
| **1.2** | Детектор YOLO (`YOLO26n`, 1 класс) | ✅ Готово | Вход/выход, перенос обучения, `yolo26n.pt` |
| **1.3** | Определение размеров объекта (px, см, масштаб) | ✅ Готово | Формулы (1)–(5), EXIF `FocalLengthIn35mmFilm` |
| **2.1** | Сбор и разметка данных | ✅ Готово | 468 фото, 1 класс `box`, примеры разметки |
| **2.2** | Подготовка данных (`train`/`val`/`test`, YOLO) | ✅ Готово | Сплиты 70/15/15 (`328 / 70 / 70`), таблица 1 |
| **2.3** | Дообучение и оценка детектора (`mAP50`, FP/FN) | ✅ Готово | GPU RTX 3060, `mAP50=0.9849`, графики, FP-пример |
| **2.4** | Расчёт и проверка размеров (MAE в px) | ✅ Готово | `MAE_width_px=2.0761`, `MAE_length_px=2.2438` |
| **3.1** | Серверная часть приложения (FastAPI) | ✅ Готово | `/`, `/health`, `/predict`, `/docs`, Docker на Beget |
| **3.2** | Клиентская часть приложения (статический UI) | ✅ Готово | HTML/CSS/JS, SVG-рамки, экспорт CSV/JSON, скриншоты |
| **Заключение** | Итоги, ограничения, развитие | ✅ Готово | Выводы, ошибки, направления развития |
| **Источники** | Литература, модели, ИИ-агенты | ✅ Готово | Документация, модель, ИИ-ассистенты |
| **Приложения** | Сайт, GitHub, Swagger, архив, скан, видео | 🔄 В работе | Сайт, GitHub, Swagger готовы; упаковка ПЗ и видео |

---

## Лог событий и коммитов
- **2026-12-12 (`7a9fd56`):** Инициализирован Git-репозиторий в `D:\GOMER\BRAINS\Gemeni_WORK\kyrsovaya`. Созданы `.gitignore`, `SPEC.md`, `PLAN.md`, `PROGRESS.md`, `AGENTS.md`, зафиксировано локальное оборудование (NVIDIA GeForce RTX 3060, 12 ГБ).
- **2026-12-12 (Этап 1 + Этап 3):**
  - Создано виртуальное окружение `.venv`, подготовлены `data/data.yaml`, `data/README.md`, реализован модуль геометрии `backend/app/geometry.py`.
- **2026-12-12 (`a780f81`, `b25e833`, Этап 4):** Реализована серверная часть на FastAPI (`main.py`, `schemas.py`, `detector_yolo.py`), установлены `ultralytics 8.4.235`, `torch`, `opencv-python-headless`, добавлена проверка `DecompressionBombError`, лимит файла 20 МБ и учёт `EXIF Orientation`.
- **2026-12-12 (`e0c73f4`, Публикация на GitHub):** Создан публичный репозиторий `https://github.com/LLIe9l/box-volume-estimation` (ветка `main`), в `.gitignore` исключены `.venv/`, кэши, `*.pt`, `data/images/`, `data/labels/`.
- **2026-12-12 (Подготовка Этапа 2):** Созданы `scripts/train.py`, `scripts/evaluate.py`, `scripts/measure_mae.py`, `docs/TRAINING.md`.
- **2026-12-15 (`226a1c8`, Статический фронтенд + UX):** Реализован чистый статический веб-интерфейс (`frontend/index.html`, `frontend/assets/{css/styles.css, js/{config,api,ui,main}.js}`) с раздачей через FastAPI (`/` и `/assets`): mobile-first (320–1440 px), дизайн-токены, тёмная тема, SVG-оверлей, карточки на `<768px` / таблица на `>=768px`, экспорт CSV/JSON.
- **2026-12-15 (`0df3360`..`e30690b`, EXIF-масштаб):** Реализовано извлечение `FocalLengthIn35mmFilm` (`backend/app/exif.py`, Pillow) и `compute_px_per_cm` (`backend/app/geometry.py`), в `POST /predict` и UI добавлена высота камеры `camera_height_cm`.
- **2026-12-22 (`692b386`, Первый прогон обучения на CPU):** Датасет (468 фото, класс `0: box`) разложен в `data/`; пробное обучение 10 эпох на CPU дало `mAP50(test)=0.9443`.
- **2026-12-22 (GPU, EXIF-only, перебалансировка 70/15/15, переобучение):**
  - GPU: `torch 2.14.1+cu126`, `CUDA 12.6`, `NVIDIA GeForce RTX 3060`.
  - Оставлен только EXIF-расчёт масштаба (`camera_height_cm` + `FocalLengthIn35mmFilm`), убран ручной ввод масштаба.
  - Сплиты перебалансированы 70/15/15 (`train` 328 / `val` 70 / `test` 70).
  - Обучение на GPU (`epochs=10`, `batch=8`, `device=0`, `workers=0`): `backend/runs/detect/runs/train/yolo26n_gpu_v2/weights/best.pt`, `mAP50(val)=0.982`, `mAP50-95(val)=0.933`.
  - `evaluate.py` на `test`: `mAP50=0.9849`, `mAP50-95=0.9219`, `precision=0.9323`, `recall=0.9833`.
  - Метрики MAE в пикселях (`scripts/measure_mae.py` на `test`, `308` GT): `MAE_width_px = 2.0761`, `MAE_length_px = 2.2438`, `count_matched = 308`, `count_gt = 308`, `count_pred = 342`.
- **2026-12-22 (Проверка инференса на реальных фото из `test`):** Инференс с GPU-весами `yolo26n_gpu_v2` проверен на копиях `box_027.jpg` (`count = 5`, `27246.02 см³`) и `box_032.jpg` (`count = 4`, `20936.56 см³`) с добавленным EXIF `FocalLengthIn35mmFilm=26` (`camera_height_cm=50`, `height_cm=20`, `px_per_cm=9.24`). Скриншоты сохранены в `docs/screenshots/dataset/`.
- **2026-12-22 (Деплой на VPS Beget):** Приложение развёрнуто в Docker-контейнере (`Dockerfile`, CPU `torch` + `best.pt`) на VPS Beget (`Ubuntu 24.04`, `https://algobg.ru/`, Swagger: `https://algobg.ru/docs`, HTTPS / Let's Encrypt).
- **2026-12-26 (`529929e`, `9b15fa9`, Финальное упрощение кода):**
  - В `backend/app/detector_yolo.py` оставлены простые функции `load_model` и `predict`; в `main.py`, `geometry.py`, `exif.py` убраны лишние обёртки и аннотации типов; в `scripts/{train,evaluate,measure_mae}.py` все импорты перенесены наверх, убраны `argparse` и обёртки запуска (параметры вынесены в константы в начале файлов).
