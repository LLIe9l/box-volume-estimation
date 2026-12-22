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

Поддерживаются два способа задания масштаба в `POST /predict` и веб-интерфейсе:
1. **Вручную (`px_per_cm`):** пользователь вводит количество пикселей на 1 сантиметр сцены (`px_per_cm_source: "manual"`).
2. **Автоматически из EXIF (`camera_height_cm`):** если пользователь указывает физическую высоту камеры над плоскостью коробок (`camera_height_cm` в см), сервер извлекает из EXIF тег `FocalLengthIn35mmFilm` (`f_35mm`) и вычисляет масштаб по формуле:
   ```text
   f_px      = f_35mm * image_width_px / 36
   px_per_cm = f_px / camera_height_cm
   ```
   *(Ограничения: формула верна для строго вертикальной съёмки; `FocalLengthIn35mmFilm` может быть округлён производителем камеры; `camera_height_cm` измеряется физически, так как EXIF его не содержит.)*

## Технологический стек

- **ML / CV:** Ultralytics `YOLO26n`, PyTorch, OpenCV, Pillow, NumPy
- **Backend:** FastAPI, Uvicorn, Pydantic, Pytest, Ruff
- **Frontend:** Статический HTML + CSS + JavaScript (ES-модули, SVG-оверлей, без сборщиков и внешних библиотек; раздаётся самим FastAPI)

## Структура репозитория

```text
kyrsovaya/
├── backend/
│   ├── app/           main.py, schemas.py, detector*.py, geometry.py, exif.py
│   ├── tests/         pytest-тесты (TDD)
│   └── requirements.txt, pyproject.toml
├── frontend/
│   ├── index.html
│   └── assets/{css/styles.css, js/{config,api,ui,main}.js}
├── scripts/           train.py, evaluate.py, measure_mae.py, validate_dataset.py
├── data/              data.yaml, README.md, metadata.csv (изображения/метки — в .gitignore)
├── docs/              TRAINING.md, RELEASES.md, screenshots/{ui-skeleton,ui-final}/
├── README.md, SPEC.md, PLAN.md, PROGRESS.md, AGENTS.md
├── .gitignore
├── models/            (в .gitignore)
└── runs/              (в .gitignore)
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

- В `data/` разложен **smoke-набор** (468 фото из Roboflow) для проверки пайплайна обучения и инференса — см. [docs/SMOKE_DATASET.md](docs/SMOKE_DATASET.md). Собственный датасет с эталоном для итоговых метрик ПЗ находится в работе.
- Правила съёмки, замера `camera_height_cm`, разметки и шаблон `metadata.csv` описаны в [data/README.md](data/README.md).
- Изображения и разметка (`data/images/`, `data/labels/`) не хранятся в Git (исключены в `.gitignore`).
- Обученные веса `models/best.pt` будут опубликованы отдельно в GitHub Releases (тег `v0.1.0-model`). Подробная инструкция — в [docs/RELEASES.md](docs/RELEASES.md).

## Статус проекта

**Готово:**
- Документация (`SPEC.md`, `PLAN.md`, `PROGRESS.md`, `AGENTS.md`) и тренировочный пайплайн `scripts/{validate_dataset,train,evaluate,measure_mae}.py`.
- Модуль расчёта размеров, объёма, масштаба и MAE (`backend/app/geometry.py`) + извлечение EXIF `FocalLengthIn35mmFilm` (`backend/app/exif.py`), 70 быстрых тестов `pytest` + `ruff`.
- FastAPI-сервер (`/`, `/assets`, `/health`, `/predict`, `/docs`) со стаб- и YOLO-детектором за флагом `DETECTOR=stub|yolo` и поддержкой `camera_height_cm` / `px_per_cm_source`.
- Статический адаптивный фронтенд (`frontend/`): mobile-first, дизайн-токены, загрузка, поля высоты/масштаба/высоты камеры, SVG-оверлей bbox, карточки на мобильных / сортируемая таблица на десктопе, экспорт CSV и JSON.
- Репозиторий на GitHub: `https://github.com/LLIe9l/box-volume-estimation`.

**В работе:**
- Сбор и ручная разметка собственного датасета (60–100 снимков сверху).
- Дообучение `YOLO26n` на локальной CUDA (RTX 3060), оценка `mAP50` и `MAE` на `test`.
- Подготовка пояснительной записки и деплой.

## Лицензия

Учебный проект, без лицензии.
