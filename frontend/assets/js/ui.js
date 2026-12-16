const SVG_NS = 'http://www.w3.org/2000/svg';
const CSV_DELIMITER = ';';

const TABLE_COLUMNS = [
  { key: 'id', label: 'ID' },
  { key: 'class_name', label: 'Класс' },
  { key: 'confidence', label: 'Confidence' },
  { key: 'width_px', label: 'Ширина (px)' },
  { key: 'length_px', label: 'Длина (px)' },
  { key: 'width_cm', label: 'Ширина (см)' },
  { key: 'length_cm', label: 'Длина (см)' },
  { key: 'volume_cm3', label: 'Объём (см³)' },
];

function formatNumber(value, decimals = 2) {
  if (typeof value !== 'number' || !Number.isFinite(value)) {
    return '—';
  }
  return value.toFixed(decimals);
}

function formatConfidence(confidence) {
  if (typeof confidence !== 'number' || !Number.isFinite(confidence)) {
    return '—';
  }
  return `${(confidence * 100).toFixed(1)}%`;
}

function formatFileSizeMb(bytes) {
  if (typeof bytes !== 'number' || !Number.isFinite(bytes)) {
    return '—';
  }
  return `${(bytes / (1024 * 1024)).toFixed(2)} МБ`;
}

function escapeCsvCell(value) {
  const str = String(value ?? '');
  if (str.includes('"') || str.includes(CSV_DELIMITER) || str.includes('\n') || str.includes('\r')) {
    return `"${str.replace(/"/g, '""')}"`;
  }
  return str;
}

export function buildExportFilename(ext) {
  const date = new Date();
  const pad = (n) => String(n).padStart(2, '0');
  const stamp = [
    date.getFullYear(),
    pad(date.getMonth() + 1),
    pad(date.getDate()),
    '_',
    pad(date.getHours()),
    pad(date.getMinutes()),
    pad(date.getSeconds()),
  ].join('');
  return `predictions_${stamp}.${ext}`;
}

export function buildCsvContent(result) {
  const headers = [
    'ID',
    'Class',
    'Confidence',
    'Width_px',
    'Length_px',
    'Width_cm',
    'Length_cm',
    'Height_cm',
    'Volume_cm3',
  ];

  const rows = (result.detections || []).map((det) => [
    det.id,
    det.class_name,
    typeof det.confidence === 'number' && Number.isFinite(det.confidence)
      ? det.confidence.toFixed(4)
      : '—',
    formatNumber(det.width_px, 2),
    formatNumber(det.length_px, 2),
    formatNumber(det.width_cm, 2),
    formatNumber(det.length_cm, 2),
    formatNumber(result.height_cm, 2),
    formatNumber(det.volume_cm3, 2),
  ]);

  const lines = [headers, ...rows].map((row) => row.map(escapeCsvCell).join(CSV_DELIMITER));
  return `\uFEFF${lines.join('\r\n')}`;
}

export function downloadTextFile(content, filename, mimeType) {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}

function createEl(tag, className, textContent) {
  const el = document.createElement(tag);
  if (className) {
    el.className = className;
  }
  if (textContent !== undefined) {
    el.textContent = textContent;
  }
  return el;
}

export function announceStatus(announcer, message) {
  announcer.textContent = message;
}

export function renderPreview(elements, file, previewUrl) {
  const { dropzoneEmpty, dropzonePreview, previewImg, fileNameEl, fileMetaEl } = elements;
  if (!file || !previewUrl) {
    previewImg.removeAttribute('src');
    fileNameEl.textContent = '';
    fileMetaEl.textContent = '';
    dropzonePreview.hidden = true;
    dropzoneEmpty.hidden = false;
    return;
  }
  previewImg.src = previewUrl;
  fileNameEl.textContent = file.name;
  fileMetaEl.textContent = `${formatFileSizeMb(file.size)} · Нажмите для замены`;
  dropzoneEmpty.hidden = true;
  dropzonePreview.hidden = false;
}

export function renderApiError(errorBox, message) {
  if (!message) {
    errorBox.textContent = '';
    errorBox.hidden = true;
    return;
  }
  errorBox.textContent = `Не удалось получить результат: ${message} Попробуйте ещё раз.`;
  errorBox.hidden = false;
}

export function renderLoadingState(elements, isLoading) {
  elements.loadingCard.hidden = !isLoading;
  if (isLoading) {
    elements.placeholderCard.hidden = true;
    elements.resultsCard.hidden = true;
  }
}

export function renderEmptyPlaceholder(elements, show) {
  elements.placeholderCard.hidden = !show;
  if (show) {
    elements.resultsCard.hidden = true;
  }
}

function buildBboxLabel(det, heightCm, compact) {
  if (compact) {
    return `#${det.id} · ${formatConfidence(det.confidence)}`;
  }
  return `#${det.id} · ${formatConfidence(det.confidence)} · ${formatNumber(
    det.width_cm,
    1,
  )}×${formatNumber(det.length_cm, 1)}×${formatNumber(heightCm, 1)} см · ${formatNumber(
    det.volume_cm3,
    1,
  )} см³`;
}

function renderSvgOverlay(container, result, previewUrl, selectedId, onSelect) {
  container.replaceChildren();

  const stage = createEl('div', 'image-stage');
  const img = createEl('img', 'result-image');
  img.src = previewUrl;
  img.alt = 'Результат детектирования коробок на снимке сверху';

  const svg = document.createElementNS(SVG_NS, 'svg');
  svg.classList.add('bbox-svg');
  svg.setAttribute('viewBox', `0 0 ${result.image_width} ${result.image_height}`);
  svg.setAttribute('preserveAspectRatio', 'xMidYMid meet');
  svg.setAttribute('aria-label', 'Ограничивающие рамки обнаруженных коробок');

  const compactLabels = window.innerWidth < 768 || result.detections.length > 5;
  const minSide = Math.min(result.image_width, result.image_height);
  const labelFontSize = Math.max(12, Math.round(minSide * 0.022));
  const strokeWidth = Math.max(2, Math.round(minSide * 0.004));

  for (const det of result.detections) {
    const [x1, y1, x2, y2] = det.bbox;
    const width = Math.max(0, x2 - x1);
    const height = Math.max(0, y2 - y1);

    const group = document.createElementNS(SVG_NS, 'g');
    group.classList.add('bbox-group');
    if (det.id === selectedId) {
      group.classList.add('is-selected');
    }
    group.dataset.id = String(det.id);
    group.setAttribute('tabindex', '0');
    group.setAttribute('role', 'button');
    group.setAttribute(
      'aria-label',
      `Коробка #${det.id}, объём ${formatNumber(det.volume_cm3)} см³`,
    );

    const rect = document.createElementNS(SVG_NS, 'rect');
    rect.classList.add('bbox-rect');
    rect.setAttribute('x', String(x1));
    rect.setAttribute('y', String(y1));
    rect.setAttribute('width', String(width));
    rect.setAttribute('height', String(height));
    rect.setAttribute('stroke-width', String(strokeWidth));

    const labelText = buildBboxLabel(det, result.height_cm, compactLabels);
    const labelHeight = Math.round(labelFontSize * 1.45);
    const labelWidth = Math.max(labelText.length * labelFontSize * 0.56 + 12, 72);
    const labelY = y1 >= labelHeight + 4 ? y1 - labelHeight : y1;
    const clampedX = Math.max(0, Math.min(x1, Math.max(0, result.image_width - labelWidth)));

    const labelBg = document.createElementNS(SVG_NS, 'rect');
    labelBg.classList.add('bbox-label-bg');
    labelBg.setAttribute('x', String(clampedX));
    labelBg.setAttribute('y', String(labelY));
    labelBg.setAttribute('width', String(labelWidth));
    labelBg.setAttribute('height', String(labelHeight));
    labelBg.setAttribute('rx', '0');

    const text = document.createElementNS(SVG_NS, 'text');
    text.classList.add('bbox-label-text');
    text.setAttribute('x', String(clampedX + 6));
    text.setAttribute('y', String(labelY + labelFontSize * 1.05));
    text.setAttribute('font-size', String(labelFontSize));
    text.textContent = labelText;

    group.append(rect);
    const tickLen = Math.max(8, Math.round(minSide * 0.015));
    const corners = [
      [x1 - tickLen, y1, x1 + tickLen, y1],
      [x1, y1 - tickLen, x1, y1 + tickLen],
      [x2 - tickLen, y2, x2 + tickLen, y2],
      [x2, y2 - tickLen, x2, y2 + tickLen],
    ];
    for (const [cx1, cy1, cx2, cy2] of corners) {
      const tick = document.createElementNS(SVG_NS, 'line');
      tick.classList.add('bbox-tick');
      tick.setAttribute('x1', String(cx1));
      tick.setAttribute('y1', String(cy1));
      tick.setAttribute('x2', String(cx2));
      tick.setAttribute('y2', String(cy2));
      tick.setAttribute('stroke-width', String(Math.max(1.5, strokeWidth * 0.75)));
      group.appendChild(tick);
    }
    group.append(labelBg, text);
    group.addEventListener('click', () => onSelect(det.id));
    group.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        onSelect(det.id);
      }
    });

    svg.appendChild(group);
  }

  stage.append(img, svg);
  container.appendChild(stage);
}

function getTotalVolume(detections) {
  return detections.reduce(
    (sum, item) =>
      sum +
      (typeof item.volume_cm3 === 'number' && Number.isFinite(item.volume_cm3)
        ? item.volume_cm3
        : 0),
    0,
  );
}

function renderMobileCards(container, result, selectedId, onSelect) {
  container.replaceChildren();

  for (const det of result.detections) {
    const card = createEl('button', 'box-card');
    card.type = 'button';
    card.dataset.id = String(det.id);
    if (det.id === selectedId) {
      card.classList.add('is-selected');
    }

    const head = createEl('div', 'box-card-head');
    head.append(
      createEl('span', null, `#${det.id}`),
      createEl('span', null, formatConfidence(det.confidence)),
    );

    const dims = createEl(
      'p',
      'box-card-dims',
      `${formatNumber(det.width_cm, 1)}×${formatNumber(det.length_cm, 1)}×${formatNumber(
        result.height_cm,
        1,
      )} см · ${formatNumber(det.volume_cm3)} см³`,
    );

    card.append(head, dims);
    card.addEventListener('click', () => onSelect(det.id));
    container.appendChild(card);
  }

  const totalBar = createEl('div', 'cards-total');
  totalBar.append(
    createEl('span', null, `Суммарный объём (${result.detections.length} шт.)`),
    createEl('span', null, `${formatNumber(getTotalVolume(result.detections))} см³`),
  );
  container.appendChild(totalBar);
}

function sortDetections(detections, sortKey, sortDir) {
  const copy = [...detections];
  copy.sort((a, b) => {
    const valA = a[sortKey];
    const valB = b[sortKey];
    if (typeof valA === 'number' && typeof valB === 'number') {
      return sortDir === 'asc' ? valA - valB : valB - valA;
    }
    const cmp = String(valA ?? '').localeCompare(String(valB ?? ''), 'ru');
    return sortDir === 'asc' ? cmp : -cmp;
  });
  return copy;
}

function renderTable(container, detections, sortState, selectedId, onSort, onSelect) {
  container.replaceChildren();

  const table = createEl('table', 'results-table');
  const thead = document.createElement('thead');
  const headRow = document.createElement('tr');

  for (const col of TABLE_COLUMNS) {
    const th = document.createElement('th');
    const btn = createEl('button', 'sort-button');
    btn.type = 'button';
    const indicator =
      sortState.key === col.key ? (sortState.dir === 'asc' ? ' ▲' : ' ▼') : '';
    btn.textContent = `${col.label}${indicator}`;
    btn.addEventListener('click', () => onSort(col.key));
    th.appendChild(btn);
    headRow.appendChild(th);
  }
  thead.appendChild(headRow);

  const tbody = document.createElement('tbody');
  const sorted = sortDetections(detections, sortState.key, sortState.dir);

  for (const det of sorted) {
    const tr = document.createElement('tr');
    tr.dataset.id = String(det.id);
    if (det.id === selectedId) {
      tr.classList.add('is-selected');
    }
    tr.tabIndex = 0;
    tr.addEventListener('click', () => onSelect(det.id));
    tr.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        onSelect(det.id);
      }
    });

    const cells = [
      `#${det.id}`,
      det.class_name || '—',
      formatConfidence(det.confidence),
      formatNumber(det.width_px),
      formatNumber(det.length_px),
      formatNumber(det.width_cm),
      formatNumber(det.length_cm),
      formatNumber(det.volume_cm3),
    ];

    cells.forEach((value, idx) => {
      const td = document.createElement('td');
      if (idx === cells.length - 1) {
        td.appendChild(createEl('strong', null, value));
      } else {
        td.textContent = value;
      }
      tr.appendChild(td);
    });

    tbody.appendChild(tr);
  }

  const tfoot = document.createElement('tfoot');
  const footRow = document.createElement('tr');
  const labelCell = document.createElement('td');
  labelCell.colSpan = TABLE_COLUMNS.length - 1;
  labelCell.textContent = `Суммарный объём (${detections.length} шт.)`;

  const totalCell = document.createElement('td');
  totalCell.textContent = `${formatNumber(getTotalVolume(detections))} см³`;

  footRow.append(labelCell, totalCell);
  tfoot.appendChild(footRow);

  table.append(thead, tbody, tfoot);
  container.appendChild(table);
}

export function renderResults(elements, state, handlers) {
  const { result, previewUrl, selectedId, sortState } = state;
  if (!result || !previewUrl) {
    elements.resultsCard.hidden = true;
    return;
  }

  elements.placeholderCard.hidden = true;
  elements.loadingCard.hidden = true;
  elements.resultsCard.hidden = false;
  elements.resultsCard.classList.remove('fade-in');
  void elements.resultsCard.offsetWidth;
  elements.resultsCard.classList.add('fade-in');

  const scaleSource =
    result.px_per_cm_source === 'exif' ? 'из EXIF' : 'введён вручную';
  elements.resultsTitle.textContent = `3. Результаты (${result.count})`;
  elements.resultsMeta.textContent = `Кадр: ${result.image_width}×${result.image_height} px · Высота: ${formatNumber(
    result.height_cm,
  )} см · Масштаб: ${formatNumber(result.px_per_cm)} px/см (${scaleSource})`;

  if (result.count === 0) {
    elements.exportActions.hidden = true;
    elements.emptyResultAlert.hidden = false;
    elements.overlayWrapper.hidden = true;
    elements.cardsWrapper.hidden = true;
    elements.tableWrapper.hidden = true;
    elements.overlayWrapper.replaceChildren();
    elements.cardsWrapper.replaceChildren();
    elements.tableWrapper.replaceChildren();
    return;
  }

  elements.exportActions.hidden = false;
  elements.emptyResultAlert.hidden = true;
  elements.overlayWrapper.hidden = false;
  elements.cardsWrapper.hidden = false;
  elements.tableWrapper.hidden = false;

  renderSvgOverlay(
    elements.overlayWrapper,
    result,
    previewUrl,
    selectedId,
    handlers.onSelectDetection,
  );
  renderMobileCards(elements.cardsWrapper, result, selectedId, handlers.onSelectDetection);
  renderTable(
    elements.tableWrapper,
    result.detections,
    sortState,
    selectedId,
    handlers.onSort,
    handlers.onSelectDetection,
  );
}

export function updateSelectionHighlight(elements, selectedId) {
  for (const group of elements.overlayWrapper.querySelectorAll('.bbox-group')) {
    group.classList.toggle('is-selected', Number(group.dataset.id) === selectedId);
  }
  for (const card of elements.cardsWrapper.querySelectorAll('.box-card')) {
    card.classList.toggle('is-selected', Number(card.dataset.id) === selectedId);
  }
  for (const row of elements.tableWrapper.querySelectorAll('tbody tr')) {
    row.classList.toggle('is-selected', Number(row.dataset.id) === selectedId);
  }
}
