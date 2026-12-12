import { describe, expect, it } from 'vitest';
import type { PredictResponse } from '../../api/types';
import { buildCsvContent, buildExportFilename } from '../export';
import {
  formatConfidence,
  formatNumber,
  MAX_FILE_SIZE_BYTES,
  parseConfThreshold,
  parsePositiveNumber,
  validateImageFile,
} from '../format';

describe('formatters and validators', () => {
  it('форматирует числа и confidence', () => {
    expect(formatNumber(12.3456)).toBe('12.35');
    expect(formatNumber(Number.NaN)).toBe('—');
    expect(formatConfidence(0.9123)).toBe('91.2%');
  });

  it('валидирует положительные числа и conf_threshold', () => {
    expect(parsePositiveNumber('20.5')).toBe(20.5);
    expect(parsePositiveNumber('10,5')).toBe(10.5);
    expect(parsePositiveNumber('0')).toBeNull();
    expect(parsePositiveNumber('-3')).toBeNull();
    expect(parsePositiveNumber('')).toBeNull();

    expect(parseConfThreshold('0.25')).toBe(0.25);
    expect(parseConfThreshold('1.0')).toBe(1.0);
    expect(parseConfThreshold('0')).toBeNull();
    expect(parseConfThreshold('1.1')).toBeNull();
  });

  it('валидирует размер и тип файла', () => {
    const empty = new File([], 'empty.png', { type: 'image/png' });
    expect(validateImageFile(empty)).toMatch(/пустой/i);

    const wrongType = new File(['hello'], 'doc.txt', { type: 'text/plain' });
    expect(validateImageFile(wrongType)).toMatch(/формат/i);

    const valid = new File([new Uint8Array(128)], 'box.jpg', { type: 'image/jpeg' });
    expect(validateImageFile(valid)).toBeNull();

    const oversized = {
      name: 'huge.png',
      size: MAX_FILE_SIZE_BYTES + 1,
      type: 'image/png',
    } as File;
    expect(validateImageFile(oversized)).toMatch(/20 МБ/);
  });
});

describe('export utilities', () => {
  it('формирует CSV с UTF-8 BOM, заголовками и экранированием', () => {
    const payload: PredictResponse = {
      image_width: 1280,
      image_height: 720,
      height_cm: 20,
      px_per_cm: 10,
      count: 1,
      detections: [
        {
          id: 1,
          class_name: 'box; "A"',
          confidence: 0.91,
          bbox: [120, 80, 420, 280],
          width_px: 300,
          length_px: 200,
          width_cm: 30,
          length_cm: 20,
          volume_cm3: 12000,
        },
      ],
    };

    const csv = buildCsvContent(payload);
    expect(csv.startsWith('\uFEFF')).toBe(true);
    const lines = csv.slice(1).split('\r\n');
    expect(lines).toHaveLength(2);
    expect(lines[0]).toBe(
      'ID;Class;Confidence;Width_px;Length_px;Width_cm;Length_cm;Height_cm;Volume_cm3',
    );
    expect(lines[1]).toContain('"box; ""A"""');
    expect(lines[1]).toContain('12000.00');
  });

  it('генерирует имя файла с датой и временем', () => {
    const date = new Date(2026, 11, 12, 20, 5, 9);
    expect(buildExportFilename('csv', date)).toBe('predictions_20261212_200509.csv');
    expect(buildExportFilename('json', date)).toBe('predictions_20261212_200509.json');
  });
});
