# Детектирование прямоугольных коробок и оценка их объёма по снимку сверху при известной высоте

Курсовой проект: веб-приложение с ML-бэкендом для автоматического обнаружения прямоугольных коробок на снимках сверху (top-down view), измерения их длины и ширины в сантиметрах по известному масштабу и расчёта объёма.

- Репозиторий: [https://github.com/LLIe9l/box-volume-estimation](https://github.com/LLIe9l/box-volume-estimation)
- Развёрнутый сервис (VPS Beget, Docker, HTTPS / Let's Encrypt): `https://algobg.ru/` (`https://algobg.ru/health`, Swagger: `https://algobg.ru/docs`)
- Скриншоты интерфейса: [docs/screenshots/dataset/](docs/screenshots/dataset/)

## Подход

1. Модель **YOLO26n** (один класс `box`) детектирует прямоугольные коробки на снимке сверху и возвращает ограничивающие рамки (`bbox`).
2. По координатам рамки вычисляются ширина и длина в пикселях исходного изображения, которые переводятся в сантиметры через масштаб `px_per_cm`.
3. Объём каждой коробки рассчитывается по подходу **Use a Known Height**:
   `V = width_cm × length_cm × height_cm`, где `height_cm` задаётся пользователем.

## Масштаб изображения

Масштаб `px_per_cm` вычисляется автоматически из EXIF-метаданных и физической высоты камеры:
- Пользователь указывает высоту камеры над плоскостью коробок (`camera_height_cm` в см).
- Сервер извлекает из EXIF тег `FocalLengthIn35mmFilm` (`f_35mm`) и вычисляет масштаб по формуле:
  ```text
  f_px      = f_35mm * max(image_width_px, image_height_px) / 36
  px_per_cm = f_px / camera_height_cm
  ```
- Если тег `FocalLengthIn35mmFilm` отсутствует в EXIF, сервер возвращает `422`.
*(Ограничения: формула верна для строго вертикальной съёмки; `FocalLengthIn35mmFilm` может быть округлён производителем камеры; `camera_height_cm` измеряется физически, так как EXIF его не содержит.)*

## Технологический стек

- **ML / CV:** Ultralytics `YOLO26n`, PyTorch, OpenCV, Pillow, NumPy
- **Backend:** FastAPI, Uvicorn, Pydantic
- **Frontend:** Статический HTML + CSS + JavaScript (ES-модули, SVG-оверлей, без сборщиков и внешних библиотек; раздаётся самим FastAPI)

## Структура репозитория

```text
kyrsovaya/
├── backend/                     Серверная часть на FastAPI
│   ├── app/                     Основной код API: маршруты (main.py), схемы (schemas.py), детектор (detector_yolo.py), геометрия (geometry.py), EXIF (exif.py)
│   └── requirements.txt         Зависимости Python (FastAPI, Ultralytics, PyTorch, Pillow, OpenCV)
├── frontend/                    Статический веб-интерфейс (без сборщиков и CDN)
│   ├── index.html               Единая HTML5-страница приложения
│   └── assets/                  Статические ресурсы интерфейса
│       ├── css/                 Стили (styles.css): дизайн-токены, адаптивная вёрстка (mobile-first), тёмная тема
│       └── js/                  ES-модули: константы (config.js), HTTP-клиент (api.js), рендер и экспорт (ui.js), события и валидация (main.js)
├── scripts/                     Утилиты ML-пайплайна (train.py, evaluate.py, measure_mae.py)
├── data/                        Данные и конфигурация датасета
│   ├── images/                  Изображения коробок, разбитые на train/val/test (в .gitignore)
│   │   ├── train/               Обучающая выборка (328 фото)
│   │   ├── val/                 Валидационная выборка для выбора лучших весов (70 фото)
│   │   └── test/                Тестовая выборка для финальной оценки метрик (70 фото)
│   ├── labels/                  Файлы разметки формата YOLO (.txt) для train/val/test (в .gitignore)
│   ├── data.yaml                Конфигурация путей датасета и класса (0: box) для Ultralytics
│   └── README.md                Правила съёмки, замера camera_height_cm и разметки
├── docs/                        Документация и визуальные материалы
│   ├── screenshots/             Скриншоты работы интерфейса
│   │   └── dataset/             Актуальные скриншоты инференса с реальными детекциями (desktop, tablet, mobile)
│   ├── TRAINING.md              Параметры и команды обучения/оценки модели на GPU
│   └── DATASET.md               Описание структуры и разбиения датасета (468 фото, 70/15/15)
├── Dockerfile                   CPU-образ Docker для развёртывания на VPS
├── .dockerignore                Исключения при сборке Docker-образа
├── .gitignore                   Исключения Git (.venv, веса, датасет, кэши)
├── README.md                    Описание проекта, структура и быстрый старт
├── SPEC.md                      Техническая спецификация и контракт API
├── PLAN.md                      Поэтапный план разработки
├── PROGRESS.md                  Журнал прогресса, метрик и коммитов
├── AGENTS.md                    Правила и ограничения для разработки
├── models/                      Обученные веса best.pt для инференса (в .gitignore)
└── runs/                        Артефакты обучения и оценки YOLO: графики, матрицы, веса (в .gitignore)
```

## Быстрый старт

Отдельная сборка или запуск фронтенда не требуются — FastAPI раздаёт интерфейс на `/` и статические файлы на `/assets`.

Из корня репозитория:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt

cd backend
$env:DETECTOR='yolo'
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

После запуска:
- Веб-приложение: `http://127.0.0.1:8000/`
- Swagger UI: `http://127.0.0.1:8000/docs`

**Переменные окружения бэкенда:**
- `DETECTOR=yolo` — режим детектора (по умолчанию `yolo`, поддерживается только `yolo`).
- `YOLO_MODEL_PATH` — необязательный путь к весам `.pt` (по умолчанию используется `models/best.pt`, затем `yolo26n.pt`).

## Данные и веса модели

- В `data/` находится датасет из **468 изображений** коробок сверху (1 класс `box`, сплиты 70/15/15: `train` 328 / `val` 70 / `test` 70) — подробнее в [docs/DATASET.md](docs/DATASET.md).
- Правила съёмки, замера `camera_height_cm` и разметки описаны в [data/README.md](data/README.md).
- Изображения и разметка (`data/images/`, `data/labels/`) не хранятся в Git (исключены в `.gitignore`).
- Обученные веса `models/best.pt` не хранятся в дереве Git (исключены в `.gitignore`).

## Статус проекта

**Готово:**
- Документация (`SPEC.md`, `PLAN.md`, `PROGRESS.md`, `AGENTS.md`) и тренировочный пайплайн `scripts/{train,evaluate,measure_mae}.py`.
- Модуль расчёта размеров, объёма, масштаба и MAE (`backend/app/geometry.py`) + извлечение EXIF `FocalLengthIn35mmFilm` (`backend/app/exif.py`).
- FastAPI-сервер (`/`, `/assets`, `/health`, `/predict`, `/docs`) с детектором `YOLO26n` (`DETECTOR=yolo`, масштаб `px_per_cm` вычисляется из EXIF `FocalLengthIn35mmFilm` и обязательной высоты `camera_height_cm`).
- Статический адаптивный фронтенд (`frontend/`): mobile-first, дизайн-токены, загрузка, поля высоты коробки/камеры/порога уверенности, SVG-оверлей bbox, карточки на мобильных / сортируемая таблица на десктопе, экспорт CSV и JSON.
- Обучение на GPU (`NVIDIA GeForce RTX 3060`, `torch 2.14.1+cu126`, `CUDA 12.6`, `epochs=10`, `batch=8`, `imgsz=640`): `val` `mAP50 = 0.982`, `mAP50-95 = 0.933`; `test` `mAP50 = 0.9849`, `mAP50-95 = 0.9219`, `precision = 0.9323`, `recall = 0.9833`; `MAE_width_px = 2.0761`, `MAE_length_px = 2.2438` (`308/308` GT).
- Репозиторий на GitHub: `https://github.com/LLIe9l/box-volume-estimation`.
- Развёрнутый сервис (VPS Beget, Docker, HTTPS / Let's Encrypt): `https://algobg.ru/` (`https://algobg.ru/health`, Swagger: `https://algobg.ru/docs`).

**Ограничение метода (EXIF):**
- Расчёт масштаба требует наличия в файле тега `FocalLengthIn35mmFilm` и ориентирован на оригинальные снимки с камеры или смартфона. Скриншоты, скачанные из мессенджеров/интернета и отредактированные изображения не содержат EXIF и не поддерживаются.
- Подготовка пояснительной записки и деплой.

## Лицензия

Учебный проект, без лицензии.
