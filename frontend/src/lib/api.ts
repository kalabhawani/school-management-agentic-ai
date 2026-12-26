
const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

type AuthContext = "admin" | "reviewer" | "faculty";

let adminAccessToken: string | null = null;
let reviewerAccessToken: string | null = null;
let facultyAccessToken: string | null = null;

let adminRefreshPromise: Promise<boolean> | null = null;
let reviewerRefreshPromise: Promise<boolean> | null = null;
let facultyRefreshPromise: Promise<boolean> | null = null;

export function setAccessToken(token: string | null): void {
  adminAccessToken = token;
}

export function getAccessToken(): string | null {
  return adminAccessToken;
}

export function setReviewerAccessToken(token: string | null): void {
  reviewerAccessToken = token;
}

export function getReviewerAccessToken(): string | null {
  return reviewerAccessToken;
}

export function setFacultyAccessToken(token: string | null): void {
  facultyAccessToken = token;
}

export function getFacultyAccessToken(): string | null {
  return facultyAccessToken;
}

function getToken(context: AuthContext): string | null {
  switch (context) {
    case "admin":
      return adminAccessToken;
    case "reviewer":
      return reviewerAccessToken;
    case "faculty":
      return facultyAccessToken;
  }
}

function setToken(
  context: AuthContext,
  token: string | null
): void {
  switch (context) {
    case "admin":
      adminAccessToken = token;
      break;
    case "reviewer":
      reviewerAccessToken = token;
      break;
    case "faculty":
      facultyAccessToken = token;
      break;
  }
}

function getRefreshPromise(
  context: AuthContext
): Promise<boolean> | null {
  switch (context) {
    case "admin":
      return adminRefreshPromise;
    case "reviewer":
      return reviewerRefreshPromise;
    case "faculty":
      return facultyRefreshPromise;
  }
}

function setRefreshPromise(
  context: AuthContext,
  promise: Promise<boolean> | null
): void {
  switch (context) {
    case "admin":
      adminRefreshPromise = promise;
      break;
    case "reviewer":
      reviewerRefreshPromise = promise;
      break;
    case "faculty":
      facultyRefreshPromise = promise;
      break;
  }
}

function getAuthPrefix(context: AuthContext): string {
  switch (context) {
    case "admin":
      return "/api/auth";
    case "reviewer":
      return "/api/reviewer/auth";
    case "faculty":
      return "/api/faculty/auth";
  }
}

function isAuthEndpoint(
  path: string,
  context: AuthContext
): boolean {
  const prefix = getAuthPrefix(context);

  return [
    `${prefix}/login`,
    `${prefix}/refresh`,
    `${prefix}/logout`,
  ].includes(path);
}

async function refreshAccessToken(
  context: AuthContext
): Promise<boolean> {
  const currentPromise = getRefreshPromise(context);

  if (currentPromise) {
    return currentPromise;
  }

  const refreshPromise = (async () => {
    const refreshPath = `${getAuthPrefix(context)}/refresh`;

    try {
      const response = await fetch(
        `${API_BASE_URL}${refreshPath}`,
        {
          method: "POST",
          credentials: "include",
        }
      );

      if (!response.ok) {
        setToken(context, null);
        return false;
      }

      const data: { access_token: string } =
        await response.json();

      setToken(context, data.access_token);
      return true;
    } catch {
      setToken(context, null);
      return false;
    }
  })();

  setRefreshPromise(context, refreshPromise);

  try {
    return await refreshPromise;
  } finally {
    setRefreshPromise(context, null);
  }
}

async function executeApiRequest<T>(
  path: string,
  options: RequestInit,
  context: AuthContext
): Promise<T> {
  const authEndpoint = isAuthEndpoint(path, context);

  const executeRequest = (): Promise<Response> => {
    const headers = new Headers(options.headers);

    if (
      options.body &&
      !(options.body instanceof FormData) &&
      !headers.has("Content-Type")
    ) {
      headers.set("Content-Type", "application/json");
    }

    const token = getToken(context);

    if (token && !authEndpoint) {
      headers.set("Authorization", `Bearer ${token}`);
    }

    return fetch(`${API_BASE_URL}${path}`, {
      ...options,
      headers,
      credentials: "include",
    });
  };

  let response = await executeRequest();

  if (response.status === 401 && !authEndpoint) {
    const refreshed = await refreshAccessToken(context);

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

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json() as Promise<T>;
}

export function apiRequest<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  return executeApiRequest<T>(path, options, "admin");
}

export function reviewerApiRequest<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  return executeApiRequest<T>(path, options, "reviewer");
}

export function facultyApiRequest<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  return executeApiRequest<T>(path, options, "faculty");
}


export async function reviewerApiFileRequest(path: string): Promise<Blob> {
  const headers = new Headers();
  if (reviewerAccessToken) {
    headers.set("Authorization", `Bearer ${reviewerAccessToken}`);
  }
  let response = await fetch(`${API_BASE_URL}${path}`, {
    headers,
    credentials: "include",
  });
  if (response.status === 401 && await refreshAccessToken("reviewer")) {
    headers.set("Authorization", `Bearer ${reviewerAccessToken}`);
    response = await fetch(`${API_BASE_URL}${path}`, {
      headers,
      credentials: "include",
    });
  }
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(error.detail || `API error: ${response.status}`);
  }
  return response.blob();
}
