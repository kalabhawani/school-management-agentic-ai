import type { User } from "@/types/auth";

export interface CreateFacultyAccountRequest {
  email: string;
  password: string;
}

export type CreateFacultyAccountResponse = User;

export type FacultyProfileStatus =
  | "NOT_SUBMITTED"
  | "DRAFT"
  | "PENDING"
  | "APPROVED"
  | "CHANGES_REQUESTED"
  | "REJECTED";

export interface FacultyProfile {
  id: string;
  user_id: string;
  full_name: string;
  phone: string | null;
  qualification: string | null;
  experience: string | null;
  specialization: string | null;
  bio: string | null;
  status: Exclude<FacultyProfileStatus, "NOT_SUBMITTED">;
  reviewed_at: string | null;
  reviewed_by: string | null;
  review_comment: string | null;
  rejection_reason: string | null;
  created_at: string;
  updated_at: string;
}

export interface FacultyDirectoryItem {
  faculty_id: string;
  faculty_email: string;
  account_created_at: string;
  account_is_active: boolean;
  profile_status: FacultyProfileStatus;
  profile: FacultyProfile | null;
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

export type FacultyCourseStatus =
  | "DRAFT"
  | "PENDING"
  | "APPROVED"
  | "REJECTED"
  | "CHANGES_REQUESTED";

export interface AdminFacultyCourse {
  id: string;
  exam_id: string;
  exam_title: string;
  name: string;
  description: string;
  schedule: string;
  duration: string;
  price: string;
  status: FacultyCourseStatus;
  created_at: string;
  updated_at: string;
  materials_count: number;
}
