
import {
  facultyApiRequest,
  setFacultyAccessToken,
} from "@/lib/api";

import type {
  FacultyLoginRequest,
  FacultyLoginResponse,
  FacultyRefreshResponse,
} from "@/types/faculty";

import type { User } from "@/types/auth";

export async function facultyLogin(
  credentials: FacultyLoginRequest
): Promise<FacultyLoginResponse> {
  const response =
    await facultyApiRequest<FacultyLoginResponse>(
      "/api/faculty/auth/login",
      {
        method: "POST",
        body: JSON.stringify(credentials),
      }
    );

  if (
    !response.faculty.is_active ||
    response.faculty.role !== "FACULTY"
  ) {
    throw new Error("Unauthorized faculty account.");
  }

  setFacultyAccessToken(response.access_token);

  return response;
}

export async function refreshFacultySession(): Promise<boolean> {
  try {
    const response =
      await facultyApiRequest<FacultyRefreshResponse>(
        "/api/faculty/auth/refresh",
        {
          method: "POST",
        }
      );

    setFacultyAccessToken(response.access_token);

    return true;
  } catch {
    setFacultyAccessToken(null);
    return false;
  }
}

export async function getCurrentFaculty(): Promise<User> {
  try {
    const faculty =
      await facultyApiRequest<User>(
        "/api/faculty/auth/me"
      );

    if (
      !faculty.is_active ||
      faculty.role !== "FACULTY"
    ) {
      throw new Error("Unauthorized faculty account.");
    }

    return faculty;
  } catch (error) {
    setFacultyAccessToken(null);
    throw error;
  }
}

export async function facultyLogout(): Promise<void> {
  try {
    await facultyApiRequest<{ message: string }>(
      "/api/faculty/auth/logout",
      {
        method: "POST",
      }
    );
  } finally {
    setFacultyAccessToken(null);
  }
}
