# Журнал прогресса (PROGRESS.md)

## Текущий этап
**Этап 6 (E2E против `DETECTOR=stub` + скриншоты UI-скелета) завершён.** Критический путь — **Этап 2 (обучение `YOLO26n` на RTX 3060)**: ожидаем первые 10–15 размеченных фото в `data/images/{train,val,test}` и `data/labels/{train,val,test}` для валидации и smoke-обучения. Docker Desktop на машине не установлен (сборку контейнера перенесли на Этап 8).

---

## Отслеживание разделов пояснительной записки

| Раздел | Название | Статус | Примечание |
| :--- | :--- | :--- | :--- |
| **1.1** | Детектирование объектов на изображениях | ⬜ Не начато | — |
| **1.2** | Детектор YOLO (`YOLO26n`, 1 класс) | ⬜ Не начато | — |
| **1.3** | Определение размеров объекта (px, см, масштаб) | ⬜ Не начато | — |
| **2.1** | Сбор и разметка данных | ⬜ Не начато | — |
| **2.2** | Подготовка данных (`train`/`val`/`test`, YOLO) | ⬜ Не начато | — |
| **2.3** | Дообучение и оценка детектора (`mAP50`, FP/FN) | ⬜ Не начато | — |
| **2.4** | Расчёт и проверка размеров (MAE в px) | ⬜ Не начато | — |
| **3.1** | Серверная часть приложения (FastAPI) | ⬜ Не начато | — |
| **3.2** | Клиентская часть приложения (React) | ⬜ Не начато | — |
| **Заключение** | Итоги, ограничения, развитие | ⬜ Не начато | — |
| **Источники** | Литература, модели, ИИ-агенты | ⬜ Не начато | — |
| **Приложения** | Сайт, GitHub, Swagger, архив, скан, 2 видео/презентация | ⬜ Не начато | — |

---

## Лог событий и коммитов
- **2026-12-12 (`7a9fd56`):** Инициализирован Git-репозиторий в `D:\GOMER\BRAINS\Gemeni_WORK\kyrsovaya`. Созданы `.gitignore`, `SPEC.md`, `PLAN.md`, `PROGRESS.md`, `AGENTS.md`. Проведено стартовое интервью, подтверждён стек (FastAPI + React/Vite/TS, HF Spaces + Vercel), зафиксировано локальное оборудование (NVIDIA GeForce RTX 3060, 12 ГБ).
- **2026-12-12 (Этап 1 + Этап 3):**
  - Создано виртуальное окружение `.venv` (`pytest 9.2.0`, `ruff 0.17.7`).
  - Подготовлены `data/data.yaml`, `data/README.md` и скрипт проверки разметки `scripts/validate_dataset.py`.
  - По TDD реализован модуль расчёта размеров, объёма, IoU и MAE (`backend/app/geometry.py`, `backend/tests/test_geometry.py`).
  - Проведено независимое ревью (`Independent Code Reviewer`): по замечаниям добавлена защита от `NaN`/`±inf` (`math.isfinite`), валидация `iou_threshold` и `yolo_norm_to_xyxy`, поля сумм ошибок для micro-average MAE и расширены тесты (30/30 `PASSED`, `ruff check` — 0 ошибок).
- **2026-12-12 (`a780f81`, Шаг 4.1):** Реализован каркас FastAPI (`main.py`, `schemas.py`, `detector.py`, `detector_stub.py`, `test_api.py`), проверены `/health`, `/predict`, `/docs`, `/openapi.json`.
- **2026-12-12 (`b25e833`, Шаг 4.2):** Установлены `ultralytics 8.4.235`, `torch 2.15.0`, `opencv-python-headless 5.1.0.95`. Проверена загрузка `yolo26n.pt` — веса доступны напрямую (fallback не потребовался). Реализован `detector_yolo.py` за флагом `DETECTOR=stub|yolo`, добавлен `@pytest.mark.slow` тест (`1 passed`).
- **2026-12-12 (Шаг 4.3):** Проведено независимое ревью серверной части (`FastAPI Independent Reviewer`): исправлены `conf_threshold <= 1.0`, `ge=0.0` в `DetectionResult`, проверка `DecompressionBombError`, лимит файла 20 МБ, учёт `EXIF Orientation`, `run_in_threadpool` + `threading.Lock`, `allow_credentials=False`, строгая обработка `YOLO_MODEL_PATH` и `isort` в `pyproject.toml`. Итог: 48/48 быстрых тестов `PASSED`, `ruff check` — 0 ошибок.
- **2026-12-12 (`3bdbb5c`, `096b613`, Шаги 5.1–5.3):** Реализована клиентская часть (`frontend/`): React 18 + Vite + TypeScript (`strict`, `noUncheckedIndexedAccess`), типизированный API-клиент (`src/api/client.ts`, `types.ts`), `UploadZone`, `ParamsForm`, `BboxOverlay` (`mapBboxToDisplay` для `object-fit: contain`), `ResultsTable` (сортировка + суммарный объём), `ExportButtons` (CSV с UTF-8 BOM и `;`, JSON). Пройдены 14/14 тестов Vitest, `tsc --noEmit`, `eslint .` и `vite build`. Ожидания по реальному качеству детекций появятся после дообучения модели на Этапе 2.
- **2026-12-12 (`e0c73f4`, Публикация на GitHub):**
  - Создан публичный репозиторий: `https://github.com/LLIe9l/box-volume-estimation` (ветка `main`, протокол HTTPS).
  - Подготовлены `README.md` и `docs/RELEASES.md` (инструкция для будущего релиза весов `v0.1.0-model`).
  - Из трекинга исключены `.venv/`, `node_modules/`, кэши, `dist/`, `*.pt`/`*.pth`/`*.onnx` (веса будут в GitHub Releases), `data/images/` и `data/labels/` (тяжёлый датасет), `.env` (секреты). Размер репозитория в Git — ~125 KiB.
- **2026-12-12 (Этап 6 — E2E против `DETECTOR=stub`):**
  - Пройден полный сценарий в браузере (загрузка фото → параметры → расчёт объёма → сортировка таблицы → синхронная подсветка рамка ↔ строка → экспорт CSV/JSON → пустой результат при `conf=1.0` → мобильный вид `375×812`).
  - В ходе E2E выявлен и исправлен баг HTML5-валидации в `ParamsForm.tsx` (`min="0.01"` + `step="0.05"` блокировал `0.25` и `1.0` -> исправлено на `step="0.01"` / `step="any"` + `noValidate`).
  - Скриншоты UI-скелета сохранены в `docs/screenshots/ui-skeleton/` (`01-upload.png` .. `05-mobile.png`). Финальные скриншоты для ПЗ будут сделаны после Этапа 2 на реальных детекциях.
  - Проверены `vitest` (14/14), `tsc --noEmit`, `eslint .`, `vite build`. Docker Desktop не установлен — `Dockerfile` перенесён на Этап 8.
- **2026-12-12 (Подготовка Этапа 2 — тренировочный пайплайн):**
  - Созданы `scripts/train.py`, `scripts/evaluate.py`, `scripts/measure_mae.py`, `data/smoke.yaml`, `docs/TRAINING.md`.
  - В `.gitignore` добавлена папка `models/`.
  - Написаны unit-тесты `backend/tests/test_measure_mae.py` (52/52 быстрых тестов `pytest -m "not slow"` `PASSED`, `ruff check` — 0 ошибок). Проверены CLI `--help`. Обучение не запускалось — ожидаем размеченный датасет.
- **2026-12-15 (`226a1c8`, Переделка фронтенда на статический стек + UX-скиллы):**
  - Фронтенд перенесён с React/Vite/TS на чистый статический HTML/CSS/JS (`frontend/index.html`, `frontend/assets/{css/styles.css, js/{config,api,ui,main}.js}`). FastAPI раздаёт его на `/` и `/assets` (`http://127.0.0.1:8000/`).
  - Применены установленные скиллы (`generic-static-ux-designer`, `generic-static-design-system`, `mobile-first-design`, `responsive-web-design`, `interaction-design`, `agent-accessibility-expert`, `design-review`, `generic-static-code-reviewer`): mobile-first (320–1440 px), дизайн-токены, `prefers-color-scheme: dark`, `prefers-reduced-motion`, `tabular-nums`, карточки на `<768px` / таблица на `>=768px`, skeleton, WCAG 2.1 AA.
  - Пройдены 53/53 быстрых теста `pytest` (включая `test_frontend_static_serving`), `ruff check` — 0 ошибок, браузерная проверка на 320/375/768/1280 и сняты 7 скриншотов в `docs/screenshots/ui-final/`.
  - Следующие шаги: сбор и разметка датасета (`data/images/`, `data/labels/`) → обучение `YOLO26n` на RTX 3060 → расчёт `mAP50` и `MAE`.
- **2026-12-15 (`0df3360`, `08fbfac`, `dcd1bfa`, `623e428`, `e30690b`, EXIF-масштаб и ревизия кода):**
  - Проведена ревизия кода на простоту: удалена неиспользуемая `health()` и лишние обёртки в `frontend/assets/js/api.js`, упрощён `config.js` до `API_BASE_URL = ''`, убраны лишние `export` и параметр `date` в `ui.js`.
  - Реализовано извлечение `FocalLengthIn35mmFilm` (`backend/app/exif.py`, Pillow) и `compute_px_per_cm` (`backend/app/geometry.py`).
  - В `POST /predict` добавлено опциональное поле `camera_height_cm` и поле ответа `px_per_cm_source: "manual" | "exif"`; в UI добавлено поле «Высота камеры над коробками (см)» и вывод источника масштаба.
  - Обновлены `data/metadata.csv` и `data/README.md`. Пройдены 70/70 быстрых тестов `pytest`, `ruff check` — 0 ошибок, браузерная проверка EXIF-сценария.
  - Статус данных: собственный датасет ещё не собран (Roboflow не используется), обучение не запускалось. Следующие шаги: сбор и разметка датасета → обучение `YOLO26n` → `mAP50` и `MAE`.
- **2026-12-22:** Скриншоты UI-скелета (`docs/screenshots/ui-skeleton/`) удалены, актуальные — в `docs/screenshots/ui-final/`.
- **2026-12-22 (`692b386`, Smoke-обучение на Roboflow):**
  - Roboflow smoke-набор (468 фото: `train` 431 / `val` 35 / `test` 2, классы `box`+`cuboid` объединены в `0: box`) разложен в `data/`; `validate_dataset.py` — ок (1988 / 170 / 22 рамок).
  - Smoke-обучение 10 эпох (`imgsz=640`, `batch=8`, `seed=42`): `torch.cuda.is_available()=False` (CPU `torch-2.15.0+cpu`, `12th Gen Intel Core i3-12100F`), `best.pt`: `backend/runs/detect/runs/train/smoke_roboflow/weights/best.pt`, `mAP50(val)=0.978` (`mAP50-95=0.932`, `P=0.944`, `R=0.953`).
  - `evaluate.py` на `test` (`runs/eval/metrics.json`): `mAP50=0.9443`, `mAP50-95=0.9108`, `precision=0.9108`, `recall=0.9285`. Графики в `backend/runs/detect/runs/eval/test_eval/`.
  - `DETECTOR=yolo` в UI проверен на `smoke_467.jpg` (15 детекций, экспорт CSV/JSON, скриншоты в `docs/screenshots/smoke-yolo/`). **Метрики — только smoke, не для ПЗ** (эталона размера нет).
