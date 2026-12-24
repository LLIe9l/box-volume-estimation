# Детектирование прямоугольных коробок и оценка их объёма по снимку сверху при известной высоте

Курсовой проект: веб-приложение с ML-бэкендом для автоматического обнаружения прямоугольных коробок на снимках сверху (top-down view), измерения их длины и ширины в сантиметрах по известному масштабу и расчёта объёма.

- Репозиторий: [https://github.com/LLIe9l/box-volume-estimation](https://github.com/LLIe9l/box-volume-estimation)
- Скриншоты интерфейса: [docs/screenshots/ui-final/](docs/screenshots/ui-final/)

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
- **Backend:** FastAPI, Uvicorn, Pydantic, Pytest, Ruff
- **Frontend:** Статический HTML + CSS + JavaScript (ES-модули, SVG-оверлей, без сборщиков и внешних библиотек; раздаётся самим FastAPI)

## Структура репозитория

```text
kyrsovaya/
├── backend/                     Серверная часть на FastAPI
│   ├── app/                     Основной код API (main.py, schemas.py, detector*.py, geometry.py, exif.py)
│   ├── tests/                   Модульные и интеграционные тесты pytest (69 тестов)
│   ├── requirements.txt         Зависимости Python (FastAPI, Ultralytics, PyTorch, Pillow, OpenCV)
│   └── pyproject.toml           Конфигурация pytest и линтера ruff
├── frontend/                    Статический веб-интерфейс (без сборщиков и CDN)
│   ├── index.html               Единая HTML5-страница приложения
│   └── assets/                  Ресурсы интерфейса: стили (css/styles.css) и ES-модули (js/{config,api,ui,main}.js)
├── scripts/                     Утилиты ML-пайплайна (train.py, evaluate.py, measure_mae.py, validate_dataset.py)
├── data/                        Конфигурация датасета (data.yaml, README.md; изображения/метки — в .gitignore)
├── docs/                        Документация обучения и датасета (TRAINING.md, DATASET.md, screenshots/dataset/)
├── Dockerfile                   CPU-образ Docker для развёртывания на VPS
├── .dockerignore                Исключения при сборке Docker-образа
├── .gitignore                   Исключения Git (.venv, веса, датасет, кэши)
├── README.md                    Описание проекта, структура и быстрый старт
├── SPEC.md                      Техническая спецификация и контракт API
├── PLAN.md                      Поэтапный план разработки
├── PROGRESS.md                  Журнал прогресса, метрик и коммитов
├── AGENTS.md                    Правила и ограничения для разработки
├── models/                      Обученные веса best.pt (в .gitignore)
└── runs/                        Артефакты обучения и оценки YOLO (в .gitignore)
```

## Быстрый старт

Отдельная сборка или запуск фронтенда не требуются — FastAPI раздаёт интерфейс на `/` и статические файлы на `/assets`.

Из корня репозитория:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt

cd backend
$env:DETECTOR='stub'   # или 'yolo' для инференса моделью
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

После запуска:
- Веб-приложение: `http://127.0.0.1:8000/`
- Swagger UI: `http://127.0.0.1:8000/docs`

**Переменные окружения бэкенда:**
- `DETECTOR=stub|yolo` — режим детектора (`stub` по умолчанию для быстрых тестов и разработки интерфейса; `yolo` для инференса реальной моделью).
- `YOLO_MODEL_PATH` — необязательный путь к весам `.pt` (по умолчанию используется `models/best.pt`, затем `yolo26n.pt`).

### Запуск тестов

```powershell
cd backend
..\.venv\Scripts\python.exe -m pytest -m "not slow"
```

## Данные и веса модели

- В `data/` находится датасет из **468 изображений** коробок сверху (1 класс `box`, сплиты 70/15/15: `train` 328 / `val` 70 / `test` 70) — подробнее в [docs/DATASET.md](docs/DATASET.md).
- Правила съёмки, замера `camera_height_cm` и разметки описаны в [data/README.md](data/README.md).
- Изображения и разметка (`data/images/`, `data/labels/`) не хранятся в Git (исключены в `.gitignore`).
- Обученные веса `models/best.pt` не хранятся в дереве Git (исключены в `.gitignore`).

## Статус проекта

**Готово:**
- Документация (`SPEC.md`, `PLAN.md`, `PROGRESS.md`, `AGENTS.md`) и тренировочный пайплайн `scripts/{validate_dataset,train,evaluate,measure_mae}.py`.
- Модуль расчёта размеров, объёма, масштаба и MAE (`backend/app/geometry.py`) + извлечение EXIF `FocalLengthIn35mmFilm` (`backend/app/exif.py`), 70 быстрых тестов `pytest` + `ruff`.
- FastAPI-сервер (`/`, `/assets`, `/health`, `/predict`, `/docs`) со стаб- и YOLO-детектором за флагом `DETECTOR=stub|yolo` (масштаб `px_per_cm` вычисляется из EXIF `FocalLengthIn35mmFilm` и обязательной высоты `camera_height_cm`).
- Статический адаптивный фронтенд (`frontend/`): mobile-first, дизайн-токены, загрузка, поля высоты/масштаба/высоты камеры, SVG-оверлей bbox, карточки на мобильных / сортируемая таблица на десктопе, экспорт CSV и JSON.
- Репозиторий на GitHub: `https://github.com/LLIe9l/box-volume-estimation`.
- Развёрнутый сервис (VPS Beget, Docker): `http://45.90.32.76/` (`http://45.90.32.76/docs`).

**В работе:**
- Сбор и ручная разметка собственного датасета (60–100 снимков сверху).
- Дообучение `YOLO26n` на локальной CUDA (RTX 3060), оценка `mAP50` и `MAE` на `test`.
- Подготовка пояснительной записки и деплой.

## Лицензия

Учебный проект, без лицензии.
