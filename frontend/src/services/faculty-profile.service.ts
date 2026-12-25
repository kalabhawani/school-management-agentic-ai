
import { facultyApiRequest } from "@/lib/api";

import type {
  FacultyProfile,
  FacultyProfileCreate,
  FacultyProfileUpdate,
} from "@/types/faculty";

export async function getFacultyProfile(): Promise<FacultyProfile> {
  return facultyApiRequest<FacultyProfile>(
    "/api/faculty/profile"
  );
}

export async function createFacultyProfile(
  payload: FacultyProfileCreate
): Promise<FacultyProfile> {
  return facultyApiRequest<FacultyProfile>(
    "/api/faculty/profile",
    {
      method: "POST",
      body: JSON.stringify(payload),
    }
  );
}

export async function updateFacultyProfile(
  payload: FacultyProfileUpdate
): Promise<FacultyProfile> {
  return facultyApiRequest<FacultyProfile>(
    "/api/faculty/profile",
    {
      method: "PUT",
      body: JSON.stringify(payload),
    }
  );
}

export async function submitFacultyProfile(): Promise<FacultyProfile> {
  return facultyApiRequest<FacultyProfile>(
    "/api/faculty/profile/submit",
    {
      method: "POST",
    }
  );
}
