export const MAX_FILE_SIZE_BYTES = 20 * 1024 * 1024; // 20 МБ
export const ACCEPTED_IMAGE_TYPES = ['image/jpeg', 'image/png', 'image/webp'] as const;

export function formatNumber(value: number, decimals: number = 2): string {
  if (!Number.isFinite(value)) {
    return '—';
  }
  return value.toFixed(decimals);
}

export function formatConfidence(confidence: number): string {
  if (!Number.isFinite(confidence)) {
    return '—';
  }
  return `${(confidence * 100).toFixed(1)}%`;
}

export function validateImageFile(file: File): string | null {
  if (file.size === 0) {
    return 'Выбран пустой файл (0 байт).';
  }
  if (file.size > MAX_FILE_SIZE_BYTES) {
    return 'Размер файла превышает максимально допустимые 20 МБ.';
  }
  const allowed: readonly string[] = ACCEPTED_IMAGE_TYPES;
  if (file.type && !allowed.includes(file.type)) {
    return 'Неподдерживаемый формат. Загрузите JPEG, PNG или WEBP.';
  }
  if (!file.type) {
    const ext = file.name.split('.').pop()?.toLowerCase() ?? '';
    if (!['jpg', 'jpeg', 'png', 'webp'].includes(ext)) {
      return 'Неподдерживаемый формат. Загрузите JPEG, PNG или WEBP.';
    }
  }
  return null;
}

export function parsePositiveNumber(raw: string): number | null {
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

export function parseConfThreshold(raw: string): number | null {
  const normalized = raw.trim().replace(',', '.');
  if (!normalized) {
    return null;
  }
  const num = Number(normalized);
  if (!Number.isFinite(num) || num <= 0 || num > 1) {
    return null;
  }
  return num;
}
