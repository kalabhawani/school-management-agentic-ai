const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ||
  "http://localhost:8000";

let accessToken: string | null = null;

let refreshPromise: Promise<boolean> | null = null;

export function setAccessToken(token: string | null) {
  accessToken = token;
}

export function getAccessToken() {
  return accessToken;
}

async function refreshAccessToken(): Promise<boolean> {
  if (refreshPromise) {
    return refreshPromise;
  }

  refreshPromise = (async () => {
    try {
      const response = await fetch(
        `${API_BASE_URL}/api/auth/refresh`,
        {
          method: "POST",
          credentials: "include",
        }
      );

      if (!response.ok) {
        accessToken = null;
        return false;
      }

      const data = await response.json();

      accessToken = data.access_token;

      return true;
    } catch {
      accessToken = null;
      return false;
    }
  })();

  try {
    return await refreshPromise;
  } finally {
    refreshPromise = null;
  }
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const isAuthEndpoint =
    path === "/api/auth/login" ||
    path === "/api/auth/refresh" ||
    path === "/api/auth/logout";

  const executeRequest = () => {
    const headers = new Headers(options.headers);

    if (options.body && !headers.has("Content-Type")) {
      headers.set("Content-Type", "application/json");
    }

    if (accessToken && !isAuthEndpoint) {
      headers.set(
        "Authorization",
        `Bearer ${accessToken}`
      );
    }

    return fetch(`${API_BASE_URL}${path}`, {
      ...options,
      headers,
      credentials: "include",
    });
  };

  let response = await executeRequest();

  if (response.status === 401 && !isAuthEndpoint) {
    const refreshed = await refreshAccessToken();

    if (refreshed) {
      response = await executeRequest();
    }
  }

  if (!response.ok) {
    const error = await response.json().catch(() => ({}));

    throw new Error(
      error.detail || `API error: ${response.status}`
    );
  }

  return response.json() as Promise<T>;
}