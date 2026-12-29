import { AUTH_ENDPOINTS, API_CONFIG } from '@/constants/config';
import { tokenService } from '@/services/token.service';
import { catalogCacheService } from '@/services/catalog-cache.service';

interface ApiOptions {
  method?: 'GET' | 'POST' | 'PATCH' | 'DELETE';
  token?: string;
  body?: unknown;
  // Set false for requests that must prove live server availability.
  cache?: boolean;
}

interface RefreshResponse {
  access_token: string;
}

export class StudentApiError extends Error {
  readonly status: number;
  constructor(status: number, message: string) {
    super(message);
    this.name = 'StudentApiError';
    this.status = status;
  }
}

export function isConnectivityError(error: unknown): boolean {
  if (error instanceof StudentApiError) return [502, 503, 504].includes(error.status);
  if (error instanceof TypeError) return true;
  if (error instanceof Error) {
    if (error.name === 'AbortError') return true;
    const message = error.message.toLowerCase();
    return [
      'network request failed',
      'fetch failed',
      'unable to resolve host',
      'unknownhostexception',
      'failed to connect',
      'connection refused',
      'connection reset',
      'timed out',
      'timeout',
    ].some((fragment) => message.includes(fragment));
  }
  return false;
}

let refreshInFlight: Promise<string | null> | null = null;

async function refreshStudentAccessToken(): Promise<string | null> {
  if (!refreshInFlight) {
    refreshInFlight = (async () => {
      try {
        const response = await fetch(`${API_CONFIG.BASE_URL}${AUTH_ENDPOINTS.REFRESH}`, {
          method: 'POST',
          headers: { Accept: 'application/json' },
          credentials: 'include',
        });
        const data = await response.json().catch(() => null) as RefreshResponse | null;
        if (!response.ok || !data?.access_token) {
          if (response.status === 401 || response.status === 403) {
            await tokenService.removeAccessToken();
          }
          return null;
        }
        await tokenService.setAccessToken(data.access_token);
        return data.access_token;
      } catch {
        return null;
      } finally {
        refreshInFlight = null;
      }
    })();
  }
  return refreshInFlight;
}

async function sendRequest<T>(
  endpoint: string,
  options: ApiOptions,
  token?: string,
): Promise<{ response: Response; data: T | null }> {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), API_CONFIG.TIMEOUT);
  try {
    const response = await fetch(`${API_CONFIG.BASE_URL}${endpoint}`, {
      method: options.method ?? 'GET',
      headers: {
        Accept: 'application/json',
        ...(options.body !== undefined ? { 'Content-Type': 'application/json' } : {}),
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      credentials: 'include',
      body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
      signal: controller.signal,
    });
    const data = await response.json().catch(() => null) as T | null;
    return { response, data };
  } finally {
    clearTimeout(timeout);
  }
}

function canUseCachedResponse(error: unknown): boolean {
  if (isConnectivityError(error)) return true;
  return error instanceof StudentApiError && error.status >= 500;
}

function shouldCacheGet(endpoint: string, options: ApiOptions): boolean {
  if (options.method && options.method !== 'GET') return false;
  if (options.cache === false) return false;
  // These responses contain authentication or short-lived content credentials,
  // or are used to prove that the server is currently reachable.
  if (endpoint.startsWith('/api/student/auth/')) return false;
  if (endpoint === '/api/student/courses/catalog/version') return false;
  if (endpoint.includes('/materials/') && endpoint.endsWith('/content')) return false;
  return true;
}

export async function studentApi<T>(
  endpoint: string,
  options: ApiOptions = {},
): Promise<T> {
  const useCache = shouldCacheGet(endpoint, options);
  const cacheKey = `api-response-${endpoint}`;
  const cached = useCache
    ? await catalogCacheService.read<T>(cacheKey)
    : null;
  let token = options.token;

  try {
    let result = await sendRequest<T>(endpoint, options, token);
    const isAuthEndpoint = endpoint.startsWith('/api/student/auth/');
    if (result.response.status === 401 && token && !isAuthEndpoint) {
      const refreshedToken = await refreshStudentAccessToken();
      if (refreshedToken) {
        token = refreshedToken;
        result = await sendRequest<T>(endpoint, options, token);
      }
    }

    if (!result.response.ok) {
      if (result.response.status === 401 && token && !isAuthEndpoint) {
        await tokenService.removeAccessToken();
      }
      const detail = (result.data as { detail?: string } | null)?.detail;
      throw new StudentApiError(result.response.status, detail ?? `API request failed (${result.response.status})`);
    }

    const data = result.data as T;
    if (useCache && data !== null && data !== undefined) {
      // A cache-storage failure must not turn a successful server response
      // into a failed screen load.
      try {
        await catalogCacheService.write(cacheKey, {
          version: 'api-response',
          data,
          savedAt: Date.now(),
        });
      } catch {
        // Keep the live response usable even if local storage is unavailable.
      }
    }
    return data;
  } catch (error) {
    if (useCache && cached && canUseCachedResponse(error)) return cached.data;
    throw error;
  }
}
