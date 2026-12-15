import { ApiError, predict } from './api.js';
import {
  ACCEPTED_EXTENSIONS,
  ACCEPTED_MIME_TYPES,
  DEFAULT_PARAMS,
  MAX_FILE_SIZE_BYTES,
} from './config.js';
import {
  announceStatus,
  buildCsvContent,
  buildExportFilename,
  downloadTextFile,
  renderApiError,
  renderEmptyPlaceholder,
  renderLoadingState,
  renderPreview,
  renderResults,
  updateSelectionHighlight,
} from './ui.js';

function validateImageFile(file) {
  if (!file) {
    return 'Выберите файл изображения.';
  }
  if (file.size === 0) {
    return 'Выбран пустой файл (0 байт).';
  }
  if (file.size > MAX_FILE_SIZE_BYTES) {
    return 'Файл больше 20 МБ.';
  }
  if (file.type && !ACCEPTED_MIME_TYPES.includes(file.type)) {
    return 'Неподдерживаемый формат. Загрузите JPEG, PNG или WEBP.';
  }
  if (!file.type) {
    const ext = file.name.split('.').pop()?.toLowerCase() || '';
    if (!ACCEPTED_EXTENSIONS.includes(ext)) {
      return 'Неподдерживаемый формат. Загрузите JPEG, PNG или WEBP.';
    }
  }
  return null;
}

function parsePositiveNumber(raw) {
  const normalized = raw.trim().replace(',', '.');
  if (!normalized) {
    return null;
  }
  const num = Number(normalized);
  if (!Number.isFinite(num) || num <= 0) {
    return null;
  }
  return num;
}

function parseConfThreshold(raw) {
  const normalized = raw.trim().replace(',', '.');
  if (!normalized) {
    return null;
  }
  const num = Number(normalized);
  if (!Number.isFinite(num) || num < 0.01 || num > 1.0) {
    return null;
  }
  return num;
}

function setFieldError(inputEl, errorEl, message) {
  inputEl.setAttribute('aria-invalid', String(Boolean(message)));
  errorEl.textContent = message;
  errorEl.hidden = !message;
}

function init() {
  const elements = {
    dropzone: document.getElementById('dropzone'),
    dropzoneEmpty: document.getElementById('dropzone-empty'),
    dropzonePreview: document.getElementById('dropzone-preview'),
    previewImg: document.getElementById('preview-image'),
    fileNameEl: document.getElementById('file-name'),
    fileMetaEl: document.getElementById('file-meta'),
    fileInput: document.getElementById('file-input'),
    fileError: document.getElementById('file-error'),

    form: document.getElementById('params-form'),
    heightInput: document.getElementById('height-cm'),
    heightError: document.getElementById('height-error'),
    cameraHeightInput: document.getElementById('camera-height-cm'),
    cameraHeightError: document.getElementById('camera-height-error'),
    pxInput: document.getElementById('px-per-cm'),
    pxError: document.getElementById('px-error'),
    confInput: document.getElementById('conf-threshold'),
    confError: document.getElementById('conf-error'),
    submitBtn: document.getElementById('submit-btn'),

    statusAnnouncer: document.getElementById('status-announcer'),
    apiError: document.getElementById('api-error'),
    loadingCard: document.getElementById('loading-card'),
    placeholderCard: document.getElementById('placeholder-card'),
    resultsCard: document.getElementById('results-card'),
    resultsTitle: document.getElementById('results-title'),
    resultsMeta: document.getElementById('results-meta'),
    exportActions: document.getElementById('export-actions'),
    exportCsvBtn: document.getElementById('export-csv-btn'),
    exportJsonBtn: document.getElementById('export-json-btn'),
    emptyResultAlert: document.getElementById('empty-result-alert'),
    overlayWrapper: document.getElementById('overlay-wrapper'),
    cardsWrapper: document.getElementById('cards-wrapper'),
    tableWrapper: document.getElementById('table-wrapper'),
  };

  elements.heightInput.value = DEFAULT_PARAMS.heightCm;
  elements.pxInput.value = DEFAULT_PARAMS.pxPerCm;
  elements.confInput.value = DEFAULT_PARAMS.confThreshold;

  const state = {
    selectedFile: null,
    previewUrl: null,
    isLoading: false,
    result: null,
    selectedId: null,
    sortState: { key: 'id', dir: 'asc' },
  };

  function revokePreviewUrl() {
    if (state.previewUrl) {
      URL.revokeObjectURL(state.previewUrl);
      state.previewUrl = null;
    }
  }

  function validateParamsAndToggleSubmit() {
    const heightVal = parsePositiveNumber(elements.heightInput.value);
    const cameraHeightRaw = elements.cameraHeightInput.value.trim();
    const cameraHeightVal = cameraHeightRaw ? parsePositiveNumber(cameraHeightRaw) : null;
    const pxRaw = elements.pxInput.value.trim();
    const pxVal = pxRaw ? parsePositiveNumber(pxRaw) : null;
    const confVal = parseConfThreshold(elements.confInput.value);

    const heightErr =
      elements.heightInput.value.trim() && heightVal === null
        ? 'Высота должна быть больше 0.'
        : !elements.heightInput.value.trim()
          ? 'Укажите высоту коробки.'
          : '';
    const cameraHeightErr =
      cameraHeightRaw && cameraHeightVal === null ? 'Высота камеры должна быть больше 0.' : '';

    let pxErr = '';
    if (!cameraHeightRaw) {
      pxErr =
        pxRaw && pxVal === null
          ? 'Масштаб должен быть больше 0.'
          : !pxRaw
            ? 'Укажите масштаб или высоту камеры.'
            : '';
    } else if (pxRaw && pxVal === null) {
      pxErr = 'Масштаб должен быть больше 0.';
    }

    const confErr =
      elements.confInput.value.trim() && confVal === null
        ? 'Допустимо значение от 0.01 до 1.0.'
        : !elements.confInput.value.trim()
          ? 'Укажите порог уверенности.'
          : '';

    setFieldError(elements.heightInput, elements.heightError, heightErr);
    setFieldError(elements.cameraHeightInput, elements.cameraHeightError, cameraHeightErr);
    setFieldError(elements.pxInput, elements.pxError, pxErr);
    setFieldError(elements.confInput, elements.confError, confErr);

    const hasValidScale =
      (cameraHeightVal !== null && (!pxRaw || pxVal !== null)) ||
      (!cameraHeightRaw && pxVal !== null);

    const isValid =
      !state.isLoading &&
      state.selectedFile !== null &&
      heightVal !== null &&
      hasValidScale &&
      confVal !== null;

    elements.submitBtn.disabled = !isValid;
    return { isValid, heightVal, cameraHeightVal, pxVal, confVal };
  }

  function setFormDisabled(disabled) {
    elements.form.setAttribute('aria-busy', String(disabled));
    elements.heightInput.disabled = disabled;
    elements.cameraHeightInput.disabled = disabled;
    elements.pxInput.disabled = disabled;
    elements.confInput.disabled = disabled;
    elements.fileInput.disabled = disabled;
    elements.dropzone.classList.toggle('is-disabled', disabled);
    elements.dropzone.setAttribute('aria-disabled', String(disabled));
    elements.submitBtn.textContent = disabled ? 'Обработка изображения…' : 'Рассчитать объём';
  }

  function redrawResults() {
    renderResults(elements, state, {
      onSort(key) {
        if (state.sortState.key === key) {
          state.sortState.dir = state.sortState.dir === 'asc' ? 'desc' : 'asc';
        } else {
          state.sortState = { key, dir: 'asc' };
        }
        redrawResults();
      },
      onSelectDetection(id) {
        state.selectedId = state.selectedId === id ? null : id;
        updateSelectionHighlight(elements, state.selectedId);
      },
    });
  }

  function handleFileSelected(file) {
    if (!file) {
      return;
    }
    const err = validateImageFile(file);
    renderApiError(elements.apiError, '');
    state.result = null;
    state.selectedId = null;
    revokePreviewUrl();

    if (err) {
      state.selectedFile = null;
      elements.fileError.textContent = err;
      elements.fileError.hidden = false;
      renderPreview(elements, null, null);
      renderEmptyPlaceholder(elements, true);
      validateParamsAndToggleSubmit();
      return;
    }

    elements.fileError.textContent = '';
    elements.fileError.hidden = true;
    state.selectedFile = file;
    state.previewUrl = URL.createObjectURL(file);
    renderPreview(elements, state.selectedFile, state.previewUrl);
    renderEmptyPlaceholder(elements, true);
    validateParamsAndToggleSubmit();
  }

  elements.dropzone.addEventListener('click', () => {
    if (!state.isLoading) {
      elements.fileInput.click();
    }
  });

  elements.dropzone.addEventListener('keydown', (e) => {
    if (!state.isLoading && (e.key === 'Enter' || e.key === ' ')) {
      e.preventDefault();
      elements.fileInput.click();
    }
  });

  elements.dropzone.addEventListener('dragover', (e) => {
    e.preventDefault();
    if (!state.isLoading) {
      elements.dropzone.classList.add('is-dragging');
    }
  });

  elements.dropzone.addEventListener('dragleave', () => {
    elements.dropzone.classList.remove('is-dragging');
  });

  elements.dropzone.addEventListener('drop', (e) => {
    e.preventDefault();
    elements.dropzone.classList.remove('is-dragging');
    if (!state.isLoading) {
      handleFileSelected(e.dataTransfer?.files?.[0]);
    }
  });

  elements.fileInput.addEventListener('change', () => {
    handleFileSelected(elements.fileInput.files?.[0]);
    elements.fileInput.value = '';
  });

  for (const input of [
    elements.heightInput,
    elements.cameraHeightInput,
    elements.pxInput,
    elements.confInput,
  ]) {
    input.addEventListener('input', validateParamsAndToggleSubmit);
  }

  elements.form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const { isValid, heightVal, cameraHeightVal, pxVal, confVal } =
      validateParamsAndToggleSubmit();
    if (!isValid || !state.selectedFile) {
      return;
    }

    state.isLoading = true;
    state.selectedId = null;
    renderApiError(elements.apiError, '');
    announceStatus(elements.statusAnnouncer, 'Обработка изображения…');
    setFormDisabled(true);
    validateParamsAndToggleSubmit();
    renderLoadingState(elements, true);

    const formData = new FormData();
    formData.append('file', state.selectedFile);
    formData.append('height_cm', String(heightVal));
    if (cameraHeightVal !== null) {
      formData.append('camera_height_cm', String(cameraHeightVal));
    } else if (pxVal !== null) {
      formData.append('px_per_cm', String(pxVal));
    }
    formData.append('conf_threshold', String(confVal));

    try {
      const response = await predict(formData);
      state.result = response;
      state.sortState = { key: 'id', dir: 'asc' };
      redrawResults();
      announceStatus(
        elements.statusAnnouncer,
        response.count === 0
          ? 'Объекты не найдены.'
          : `Готово. Обнаружено объектов: ${response.count}.`,
      );
    } catch (err) {
      state.result = null;
      renderLoadingState(elements, false);
      renderEmptyPlaceholder(elements, true);
      const message =
        err instanceof ApiError
          ? err.message
          : 'Произошла непредвиденная ошибка при обработке запроса.';
      renderApiError(elements.apiError, message);
      announceStatus(elements.statusAnnouncer, `Ошибка: ${message}`);
    } finally {
      state.isLoading = false;
      setFormDisabled(false);
      validateParamsAndToggleSubmit();
    }
  });

  elements.exportCsvBtn.addEventListener('click', () => {
    if (!state.result) {
      return;
    }
    const content = buildCsvContent(state.result);
    downloadTextFile(content, buildExportFilename('csv'), 'text/csv;charset=utf-8;');
  });

  elements.exportJsonBtn.addEventListener('click', () => {
    if (!state.result) {
      return;
    }
    const content = JSON.stringify(state.result, null, 2);
    downloadTextFile(content, buildExportFilename('json'), 'application/json;charset=utf-8;');
  });

  window.addEventListener('beforeunload', revokePreviewUrl);
  validateParamsAndToggleSubmit();
}

document.addEventListener('DOMContentLoaded', init);
