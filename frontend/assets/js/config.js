export const DEFAULT_TIMEOUT_MS = 30_000;
export const MAX_FILE_SIZE_BYTES = 20 * 1024 * 1024; // 20 МБ

export const ACCEPTED_MIME_TYPES = ['image/jpeg', 'image/png', 'image/webp'];
export const ACCEPTED_EXTENSIONS = ['jpg', 'jpeg', 'png', 'webp'];

export const DEFAULT_PARAMS = {
  heightCm: '20',
  pxPerCm: '10',
  confThreshold: '0.25',
};

export function getApiBaseUrl() {
  if (typeof window !== 'undefined') {
    const params = new URLSearchParams(window.location.search);
    const fromQuery = params.get('api');
    if (fromQuery && fromQuery.trim()) {
      return fromQuery.trim().replace(/\/+$/, '');
    }
    if (typeof window.APP_API_BASE_URL === 'string' && window.APP_API_BASE_URL.trim()) {
      return window.APP_API_BASE_URL.trim().replace(/\/+$/, '');
    }
  }
  return '';
}
