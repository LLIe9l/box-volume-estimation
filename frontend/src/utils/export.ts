import type { PredictResponse } from '../api/types';

export const CSV_DELIMITER = ';';

function escapeCsvCell(value: string | number): string {
  const str = String(value);
  if (str.includes('"') || str.includes(CSV_DELIMITER) || str.includes('\n') || str.includes('\r')) {
    return `"${str.replace(/"/g, '""')}"`;
  }
  return str;
}

export function buildExportFilename(ext: 'csv' | 'json', date: Date = new Date()): string {
  const pad = (n: number) => String(n).padStart(2, '0');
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

export function buildCsvContent(data: PredictResponse): string {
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

  const rows = data.detections.map((det) => [
    det.id,
    det.class_name,
    det.confidence.toFixed(4),
    det.width_px.toFixed(2),
    det.length_px.toFixed(2),
    det.width_cm.toFixed(2),
    det.length_cm.toFixed(2),
    data.height_cm.toFixed(2),
    det.volume_cm3.toFixed(2),
  ]);

  const lines = [headers, ...rows].map((row) => row.map(escapeCsvCell).join(CSV_DELIMITER));
  return `\uFEFF${lines.join('\r\n')}`;
}

export function triggerDownload(content: string, filename: string, mimeType: string): void {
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
