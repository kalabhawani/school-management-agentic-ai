
import { facultyApiRequest } from "@/lib/api";
import type { Course } from "@/types/course";

/**
 * Returns only the courses assigned to the authenticated faculty member.
 * The backend identifies the faculty member from the access token.
 */
export async function getMyAssignedCourses(): Promise<Course[]> {
  return facultyApiRequest<Course[]>("/api/faculty/courses");
}
