
import { apiRequest } from "@/lib/api";

import type {
  Course,
  CourseCreate,
  CourseUpdate,
} from "@/types/course";

const BASE_URL = "/api/admin/courses";

// Faculty assignment response from backend
export interface CourseFacultyAssignment {
  id: string;
  course_id: string;
  faculty_id: string;
  faculty_email: string;
  assigned_by: string;
  created_at: string;
}

// Create course
export async function createCourse(
  data: CourseCreate
): Promise<Course> {
  return apiRequest<Course>(BASE_URL, {
    method: "POST",
    body: JSON.stringify(data),
  });
}

// Get courses
export async function getCourses(): Promise<Course[]> {
  return apiRequest<Course[]>(
    `${BASE_URL}?skip=0&limit=100`
  );
}

// Update course
export async function updateCourse(
  courseId: string,
  data: CourseUpdate
): Promise<Course> {
  return apiRequest<Course>(`${BASE_URL}/${courseId}`, {
    method: "PATCH",
    body: JSON.stringify(data),
  });
}

// Publish course
export async function publishCourse(
  courseId: string
): Promise<Course> {
  return apiRequest<Course>(
    `${BASE_URL}/${courseId}/publish`,
    { method: "PATCH" }
  );
}

// Unpublish course
export async function unpublishCourse(
  courseId: string
): Promise<Course> {
  return apiRequest<Course>(
    `${BASE_URL}/${courseId}/unpublish`,
    { method: "PATCH" }
  );
}

// Delete course
export async function deleteCourse(
  courseId: string
): Promise<void> {
  return apiRequest<void>(
    `${BASE_URL}/${courseId}`,
    { method: "DELETE" }
  );
}

// Assign faculty to course
export async function assignFaculty(
  courseId: string,
  facultyId: string
): Promise<CourseFacultyAssignment> {
  return apiRequest<CourseFacultyAssignment>(
    `${BASE_URL}/${courseId}/faculty`,
    {
      method: "POST",
      body: JSON.stringify({
        faculty_id: facultyId,
      }),
    }
  );
}

// Get faculty assigned to a course
export async function getAssignedFaculty(
  courseId: string
): Promise<CourseFacultyAssignment[]> {
  return apiRequest<CourseFacultyAssignment[]>(
    `${BASE_URL}/${courseId}/faculty`
  );
}

// Remove faculty from course
export async function unassignFaculty(
  courseId: string,
  facultyId: string
): Promise<void> {
  return apiRequest<void>(
    `${BASE_URL}/${courseId}/faculty/${facultyId}`,
    {
      method: "DELETE",
    }
  );
}


export interface FacultyDirectoryItem {
  faculty_id: string;
  faculty_email: string;
  account_is_active: boolean;
  profile_status:
    | "NOT_SUBMITTED"
    | "DRAFT"
    | "PENDING"
    | "APPROVED"
    | "CHANGES_REQUESTED"
    | "REJECTED";
}

export interface FacultyDirectoryResponse {
  total_faculty: number;
  not_submitted: number;
  draft: number;
  pending: number;
  approved: number;
  changes_requested: number;
  rejected: number;
  items: FacultyDirectoryItem[];
}

export async function getApprovedFaculty(): Promise<
  FacultyDirectoryItem[]
> {
  const response = await apiRequest<FacultyDirectoryResponse>(
    "/api/admin/faculty/directory"
  );

  return response.items.filter(
    (faculty) =>
      faculty.account_is_active &&
      faculty.profile_status === "APPROVED"
  );
}


export interface FacultyProfileSummary {
  id: string;
  full_name: string;
  phone: string | null;
  qualification: string | null;
  experience: string | null;
  specialization: string | null;
  bio: string | null;
  status: string;
}

export interface FacultyDirectoryItem {
  faculty_id: string;
  faculty_email: string;
  account_created_at: string;
  account_is_active: boolean;
  profile_status: string;
  profile: FacultyProfileSummary | null;
}

export interface FacultyDirectoryResponse {
  total_faculty: number;
  not_submitted: number;
  draft: number;
  pending: number;
  approved: number;
  changes_requested: number;
  rejected: number;
  items: FacultyDirectoryItem[];
}

export interface AdminFacultyCourse {
  id: string;
  exam_id: string;
  exam_title: string;
  name: string;
  description: string;
  schedule: string;
  duration: string;
  price: string;
  status: string;
  created_at: string;
  updated_at: string;
  materials_count: number;
}

export async function getFacultyDirectory(): Promise<FacultyDirectoryResponse> {
  return apiRequest<FacultyDirectoryResponse>("/api/admin/faculty/directory");
}

export async function getFacultyCourses(facultyId: string): Promise<AdminFacultyCourse[]> {
  return apiRequest<AdminFacultyCourse[]>(`/api/admin/faculty/${facultyId}/courses`);
}

export async function deactivateFaculty(facultyId: string): Promise<void> {
  await apiRequest<void>(`/api/admin/faculty/${facultyId}`, { method: "DELETE" });
}
