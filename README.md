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
- **Frontend:** React 18, Vite, TypeScript, Vitest, React Testing Library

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
│   └── README.md           # Правила съёмки, разметки и split (70/15/15)
├── docs/                   # Документация проекта и инструкции по релизам
│   └── RELEASES.md         # Инструкция по публикации весов в GitHub Releases
├── frontend/               # Клиентская часть (React + Vite + TypeScript)
│   ├── src/                # Компоненты, API-клиент, утилиты, тесты
│   └── .env.example        # Пример переменных окружения фронтенда
├── scripts/                # Вспомогательные скрипты (validate_dataset.py)
├── AGENTS.md               # Правила разработки и тестирования
├── PLAN.md                 # План реализации по этапам
├── PROGRESS.md             # Журнал прогресса и метрик
└── SPEC.md                 # Спецификация требований и контрактов API
```

## Быстрый старт

### 1. Серверная часть (FastAPI)

Из корня репозитория:
```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Linux / macOS:
# source .venv/bin/activate

pip install -r backend/requirements.txt
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Swagger UI доступен по адресу: `http://localhost:8000/docs`.

**Переменные окружения бэкенда:**
- `DETECTOR=stub|yolo` — режим детектора (`stub` по умолчанию для быстрых тестов и разработки интерфейса; `yolo` для инференса реальной моделью).
- `YOLO_MODEL_PATH` — необязательный путь к весам `.pt` (по умолчанию используется `models/best.pt`, затем `yolo26n.pt`).

### 2. Клиентская часть (React + Vite + TypeScript)

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Приложение откроется на `http://localhost:5173`. Переменная `VITE_API_URL` задаётся в `frontend/.env` (см. `frontend/.env.example`, по умолчанию `http://localhost:8000`).

### 3. Запуск тестов

```bash
# Backend (быстрые тесты без загрузки весов YOLO)
pytest -m "not slow" backend/tests

# Frontend
cd frontend && npm test
```

## Данные и веса модели

- Правила сбора, разметки и структура выборок описаны в [data/README.md](data/README.md). Сами изображения и разметка (`data/images/`, `data/labels/`) не хранятся в Git.
- Обученные веса `models/best.pt` будут опубликованы отдельно в GitHub Releases (тег `v0.1.0-model`). Подробная инструкция — в [docs/RELEASES.md](docs/RELEASES.md).

## Статус проекта

**Готово:**
- Документация (`SPEC.md`, `PLAN.md`, `PROGRESS.md`, `AGENTS.md`) и скрипт валидации датасета `scripts/validate_dataset.py`.
- Модуль расчёта линейных размеров, объёма и MAE (`backend/app/geometry.py`, 30 unit-тестов).
- FastAPI-сервер (`/health`, `/predict`, `/docs`) со стаб- и YOLO-детектором за флагом `DETECTOR=stub|yolo` (48 быстрых тестов + 1 slow-тест `yolo26n.pt`).
- Клиентская часть на React + Vite + TypeScript (загрузка, параметры, наложение рамок `object-fit: contain`, сортируемая таблица, экспорт CSV/JSON, 14 тестов Vitest).

**В работе:**
- Сбор и ручная разметка собственного датасета (60–100 снимков сверху).
- Дообучение `YOLO26n` на локальной CUDA (RTX 3060), оценка `mAP50` и `MAE` на `test`.
- E2E-проверка в браузере (Playwright), подготовка пояснительной записки и деплой (Hugging Face Spaces + Vercel).

## Лицензия

Учебный проект, без лицензии.
