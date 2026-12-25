
import type { User } from "@/types/auth";

export interface FacultyLoginRequest {
  email: string;
  password: string;
}

export interface FacultyLoginResponse {
  access_token: string;
  token_type: string;
  faculty: User;
}

export interface FacultyRefreshResponse {
  access_token: string;
  token_type: string;
}

export type FacultyProfileStatus =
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
  status: FacultyProfileStatus;
  reviewed_at: string | null;
  reviewed_by: string | null;
  review_comment: string | null;
  rejection_reason: string | null;
  created_at: string;
  updated_at: string;
}

export interface FacultyProfileCreate {
  full_name: string;
  phone?: string | null;
  qualification?: string | null;
  experience?: string | null;
  specialization?: string | null;
  bio?: string | null;
}

export interface FacultyProfileUpdate {
  full_name?: string | null;
  phone?: string | null;
  qualification?: string | null;
  experience?: string | null;
  specialization?: string | null;
  bio?: string | null;
}
