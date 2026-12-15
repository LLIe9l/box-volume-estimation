import { DEFAULT_TIMEOUT_MS, getApiBaseUrl } from './config.js';

export class ApiError extends Error {
  constructor(message, status = null) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

function extractErrorMessage(payload, status) {
  if (payload && typeof payload === 'object' && 'detail' in payload) {
    const { detail } = payload;
    if (typeof detail === 'string' && detail.trim().length > 0) {
      return detail;
    }
    if (Array.isArray(detail) && detail.length > 0) {
      const messages = detail
        .map((item) => (item && typeof item.msg === 'string' ? item.msg : ''))
        .filter(Boolean);
      if (messages.length > 0) {
        return messages.join('; ');
      }
    }
  }
  if (status >= 500) {
    return `Внутренняя ошибка сервера (${status}). Попробуйте позже.`;
  }
  return `Ошибка запроса (${status}).`;
}

async function fetchWithTimeout(url, init, timeoutMs = DEFAULT_TIMEOUT_MS) {
  const controller = new AbortController();
  const timerId = window.setTimeout(() => controller.abort(), timeoutMs);

  try {
    return await fetch(url, { ...init, signal: controller.signal });
  } catch (err) {
    if (err instanceof DOMException && err.name === 'AbortError') {
      throw new ApiError('Превышено время ожидания ответа от сервера.', null);
    }
    throw new ApiError('Не удалось подключиться к серверу. Проверьте, что backend запущен.', null);
  } finally {
    window.clearTimeout(timerId);
  }
}

async function parseJsonResponse(response) {
  let data = null;
  const contentType = response.headers.get('content-type') || '';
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

  return data;
}

export async function health(timeoutMs = DEFAULT_TIMEOUT_MS) {
  const response = await fetchWithTimeout(`${getApiBaseUrl()}/health`, { method: 'GET' }, timeoutMs);
  return parseJsonResponse(response);
}

export async function predict(formData, timeoutMs = DEFAULT_TIMEOUT_MS) {
  const response = await fetchWithTimeout(
    `${getApiBaseUrl()}/predict`,
    { method: 'POST', body: formData },
    timeoutMs,
  );
  return parseJsonResponse(response);
}
