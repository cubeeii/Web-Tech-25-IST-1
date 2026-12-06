const BASE_URL = 'https://openlibrary.org';
const BOOKNEST_API_URL = (import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000/api/v1').replace(/\/$/, '');
const ACCESS_TOKEN_KEY = 'booknest_access_token';
const REFRESH_TOKEN_KEY = 'booknest_refresh_token';

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: 'bearer';
}

export function getStoredTokens(): AuthTokens | null {
  if (typeof window === 'undefined') return null;
  const access_token = window.localStorage.getItem(ACCESS_TOKEN_KEY);
  const refresh_token = window.localStorage.getItem(REFRESH_TOKEN_KEY);
  return access_token && refresh_token ? { access_token, refresh_token, token_type: 'bearer' } : null;
}

export function storeTokens(tokens: AuthTokens): void {
  window.localStorage.setItem(ACCESS_TOKEN_KEY, tokens.access_token);
  window.localStorage.setItem(REFRESH_TOKEN_KEY, tokens.refresh_token);
}

export function clearTokens(): void {
  window.localStorage.removeItem(ACCESS_TOKEN_KEY);
  window.localStorage.removeItem(REFRESH_TOKEN_KEY);
}

export class ApiError extends Error {
  constructor(message: string, readonly status: number) {
    super(message);
    this.name = 'ApiError';
  }
}

export async function fetchApi<T>(
  endpoint: string,
  params: Record<string, string | number> = {},
  signal?: AbortSignal
): Promise<T> {
  const url = new URL(endpoint, BASE_URL);
  const query = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => query.set(key, String(value)));
  url.search = query.toString();

  try {
    const response = await fetch(url, { signal });
    if (!response.ok) {
      const message = response.status >= 500
        ? `Open Library временно недоступна (${response.status}).`
        : `Open Library отклонила запрос (${response.status}).`;
      throw new ApiError(message, response.status);
    }
    return await response.json() as T;
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') throw error;
    if (error instanceof ApiError) throw error;
    throw new ApiError('Не удалось подключиться к Open Library.', 0);
  }
}

async function sendBookNestRequest(
  endpoint: string,
  init: RequestInit,
  accessToken: string | null
): Promise<Response> {
  const headers = new Headers(init.headers);
  if (accessToken) headers.set('Authorization', `Bearer ${accessToken}`);
  return fetch(`${BOOKNEST_API_URL}${endpoint.startsWith('/') ? endpoint : `/${endpoint}`}`, {
    ...init,
    headers
  });
}

export async function requestBookNest<T>(endpoint: string, init: RequestInit = {}): Promise<T> {
  const isAuthEndpoint = ['/auth/token', '/auth/refresh', '/auth/register'].some((authPath) =>
    endpoint.endsWith(authPath)
  );
  let tokens = getStoredTokens();
  let response = await sendBookNestRequest(endpoint, init, tokens?.access_token ?? null);

  if (response.status === 401 && tokens && !isAuthEndpoint) {
    const refreshResponse = await sendBookNestRequest('/auth/refresh', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh_token: tokens.refresh_token }),
      signal: init.signal
    }, null);
    if (refreshResponse.ok) {
      tokens = await refreshResponse.json() as AuthTokens;
      storeTokens(tokens);
      response = await sendBookNestRequest(endpoint, init, tokens.access_token);
    } else if (refreshResponse.status === 401) {
      clearTokens();
      tokens = null;
      if (window.location.pathname !== '/login' && window.location.pathname !== '/register') {
        window.location.assign('/login?reason=session-expired');
      }
    } else {
      throw new ApiError('Не удалось обновить сессию. Повторите запрос позже.', refreshResponse.status);
    }
  }

  if (response.status === 401 && !isAuthEndpoint) {
    clearTokens();
    if (window.location.pathname !== '/login' && window.location.pathname !== '/register') {
      window.location.assign('/login?reason=session-expired');
    }
  }

  if (!response.ok) {
    let message = `Запрос BookNest отклонён (${response.status}).`;
    try {
      const body: unknown = await response.json();
      if (body && typeof body === 'object') {
        const record = body as { detail?: unknown; error?: { message?: unknown } };
        const candidate = record.error?.message ?? record.detail;
        if (typeof candidate === 'string') message = candidate;
      }
    } catch {
      // Preserve the status-based message for an empty or non-JSON response.
    }
    throw new ApiError(message, response.status);
  }
  if (response.status === 204) return undefined as T;
  return await response.json() as T;
}
