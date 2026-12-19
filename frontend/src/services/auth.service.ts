import { apiRequest, setAccessToken } from "@/lib/api";

import type {
  LoginRequest,
  LoginResponse,
  RefreshResponse,
  User,
} from "@/types/auth";

export async function login(
  credentials: LoginRequest
): Promise<LoginResponse> {
  const response = await apiRequest<LoginResponse>(
    "/api/auth/login",
    {
      method: "POST",
      body: JSON.stringify(credentials),
    }
  );

  setAccessToken(response.access_token);

  return response;
}

export async function refreshSession(): Promise<boolean> {
  try {
    const response =
      await apiRequest<RefreshResponse>(
        "/api/auth/refresh",
        {
          method: "POST",
        }
      );

    setAccessToken(response.access_token);

    return true;
  } catch {
    setAccessToken(null);

    return false;
  }
}

export async function getCurrentUser(): Promise<User> {
  return apiRequest<User>("/api/auth/me");
}

export async function logout(): Promise<void> {
  try {
    await apiRequest<{ message: string }>(
      "/api/auth/logout",
      {
        method: "POST",
      }
    );
  } finally {
    setAccessToken(null);
  }
}