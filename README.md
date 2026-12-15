# Детектирование прямоугольных коробок и оценка их объёма по снимку сверху при известной высоте

Курсовой проект: веб-приложение с ML-бэкендом для автоматического обнаружения прямоугольных коробок на снимках сверху (top-down view), измерения их длины и ширины в сантиметрах по известному масштабу и расчёта объёма.

## Подход

1. Модель **YOLO26n** (один класс `box`) детектирует прямоугольные коробки на снимке сверху и возвращает ограничивающие рамки (`bbox`).
2. По координатам рамки вычисляются ширина и длина в пикселях исходного изображения, которые переводятся в сантиметры через заданный масштаб `px_per_cm`.
3. Объём каждой коробки рассчитывается по подходу **Use a Known Height**:
   `V = width_cm × length_cm × height_cm`, где `height_cm` задаётся пользователем.

## Технологический стек

- **ML / CV:** Ultralytics `YOLO26n`, PyTorch, OpenCV, Pillow, NumPy
- **Backend:** FastAPI, Uvicorn, Pydantic, Pytest, Ruff
- **Frontend:** Статический HTML + CSS + JavaScript (ES-модули, SVG-оверлей, без сборщиков и внешних библиотек; раздаётся самим FastAPI)

## Структура репозитория

```text
.
├── backend/                # Серверная часть (FastAPI + детектор + геометрия)
│   ├── app/                # main.py, schemas.py, geometry.py, detector*.py
│   ├── tests/              # Unit- и API-тесты (pytest)
│   ├── pyproject.toml      # Настройки pytest и ruff
│   └── requirements.txt    # Зафиксированные зависимости Python
├── data/                   # Конфигурация и инструкция по подготовке датасета
│   ├── data.yaml           # Конфигурация YOLO (1 класс: box)
│   ├── smoke.yaml          # Конфиг для smoke-обучения
│   └── README.md           # Правила съёмки, разметки и split (70/15/15)
├── docs/                   # Документация проекта и инструкции по релизам
│   ├── RELEASES.md         # Инструкция по публикации весов в GitHub Releases
│   └── TRAINING.md         # Документация по обучению и оценке модели
├── frontend/               # Статическая клиентская часть (HTML + CSS + JS)
│   ├── index.html          # Разметка страницы
│   └── assets/             # css/styles.css и js/{config,api,ui,main}.js
├── scripts/                # Скрипты валидации, обучения и оценки MAE
├── AGENTS.md               # Правила разработки и тестирования
├── PLAN.md                 # План реализации по этапам
├── PROGRESS.md             # Журнал прогресса и метрик
└── SPEC.md                 # Спецификация требований и контрактов API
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
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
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

- Правила сбора, разметки и структура выборок описаны в [data/README.md](data/README.md). Сами изображения и разметка (`data/images/`, `data/labels/`) не хранятся в Git.
- Обученные веса `models/best.pt` будут опубликованы отдельно в GitHub Releases (тег `v0.1.0-model`). Подробная инструкция — в [docs/RELEASES.md](docs/RELEASES.md).

## Статус проекта

**Готово:**
- Документация (`SPEC.md`, `PLAN.md`, `PROGRESS.md`, `AGENTS.md`) и скрипты `scripts/{validate_dataset,train,evaluate,measure_mae}.py`.
- Модуль расчёта линейных размеров, объёма и MAE (`backend/app/geometry.py`).
- FastAPI-сервер (`/`, `/assets`, `/health`, `/predict`, `/docs`) со стаб- и YOLO-детектором за флагом `DETECTOR=stub|yolo`.
- Статический фронтенд (`frontend/`): загрузка (клик + drag-and-drop), параметры с валидацией, SVG-оверлей bbox поверх фото, сортируемая таблица с суммарным объёмом, экспорт CSV (UTF-8 BOM, `;`, CRLF) и JSON.

**В работе:**
- Сбор и ручная разметка собственного датасета (60–100 снимков сверху).
- Дообучение `YOLO26n` на локальной CUDA (RTX 3060), оценка `mAP50` и `MAE` на `test`.
- Подготовка пояснительной записки и деплой.

## Лицензия

Учебный проект, без лицензии.
