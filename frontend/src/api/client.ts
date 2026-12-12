import type { ErrorResponse, HealthResponse, PredictResponse } from './types';

const DEFAULT_API_URL = 'http://localhost:8000';
const DEFAULT_TIMEOUT_MS = 30_000;

export function getApiBaseUrl(): string {
  const raw = import.meta.env.VITE_API_URL;
  if (typeof raw === 'string' && raw.trim().length > 0) {
    return raw.trim().replace(/\/+$/, '');
  }
  return DEFAULT_API_URL;
}

export class ApiError extends Error {
  readonly status: number | null;

  constructor(message: string, status: number | null = null) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

function extractErrorMessage(payload: unknown, status: number): string {
  if (payload && typeof payload === 'object' && 'detail' in payload) {
    const detail = (payload as ErrorResponse).detail;
    if (typeof detail === 'string' && detail.trim().length > 0) {
      return detail;
    }
    if (Array.isArray(detail) && detail.length > 0) {
      return detail.map((item) => item.msg).join('; ');
    }
  }
  if (status >= 500) {
    return `Внутренняя ошибка сервера (${status}). Попробуйте позже.`;
  }
  return `Ошибка запроса (${status}).`;
}

async function fetchWithTimeout(
  url: string,
  init: RequestInit,
  timeoutMs: number = DEFAULT_TIMEOUT_MS,
): Promise<Response> {
  const controller = new AbortController();
  const timerId = window.setTimeout(() => controller.abort(), timeoutMs);

  try {
    return await fetch(url, { ...init, signal: controller.signal });
  } catch (err) {
    if (err instanceof DOMException && err.name === 'AbortError') {
      throw new ApiError('Превышено время ожидания ответа от сервера.', null);
    }
    throw new ApiError(
      'Не удалось подключиться к серверу. Проверьте, что API запущен.',
      null,
    );
  } finally {
    window.clearTimeout(timerId);
  }
}

async function parseJsonResponse<T>(response: Response): Promise<T> {
  let data: unknown = null;
  const contentType = response.headers.get('content-type') ?? '';
  if (contentType.includes('application/json')) {
    try {
      data = await response.json();
    } catch {
      data = null;
    }
  }

  if (!response.ok) {
    throw new ApiError(extractErrorMessage(data, response.status), response.status);
  }

  return data as T;
}

export async function health(timeoutMs?: number): Promise<HealthResponse> {
  const response = await fetchWithTimeout(
    `${getApiBaseUrl()}/health`,
    { method: 'GET' },
    timeoutMs,
  );
  return parseJsonResponse<HealthResponse>(response);
}

export async function predict(
  formData: FormData,
  timeoutMs?: number,
): Promise<PredictResponse> {
  const response = await fetchWithTimeout(
    `${getApiBaseUrl()}/predict`,
    { method: 'POST', body: formData },
    timeoutMs,
  );
  return parseJsonResponse<PredictResponse>(response);
}
