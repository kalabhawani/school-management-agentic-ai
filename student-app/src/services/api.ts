
import { API_CONFIG } from '@/constants/config';

interface ApiOptions {
  method?: 'GET' | 'POST' | 'PATCH' | 'DELETE';
  token?: string;
  body?: unknown;
}

export async function studentApi<T>(
  endpoint: string,
  options: ApiOptions = {},
): Promise<T> {
  const controller = new AbortController();
  const timeout = setTimeout(
    () => controller.abort(),
    API_CONFIG.TIMEOUT,
  );

  try {
    const response = await fetch(
      `${API_CONFIG.BASE_URL}${endpoint}`,
      {
        method: options.method ?? 'GET',
        headers: {
          Accept: 'application/json',
          ...(options.body !== undefined
            ? { 'Content-Type': 'application/json' }
            : {}),
          ...(options.token
            ? { Authorization: `Bearer ${options.token}` }
            : {}),
        },
        credentials: 'include',
        body:
          options.body !== undefined
            ? JSON.stringify(options.body)
            : undefined,
        signal: controller.signal,
      },
    );

    const data = await response.json().catch(() => null);

    if (!response.ok) {
      throw new Error(
        data?.detail ?? `API request failed (${response.status})`,
      );
    }

    return data as T;
  } finally {
    clearTimeout(timeout);
  }
}
