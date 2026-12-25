
export interface ReviewerUser {
  id: string;
  email: string;
  role: "ADMIN" | "SUPER_ADMIN";
  is_active: boolean;
  created_at: string;
}

export interface ReviewerLoginRequest {
  email: string;
  password: string;
}

export interface ReviewerLoginResponse {
  access_token: string;
  token_type: string;
  user: ReviewerUser;
}

export interface ReviewerRefreshResponse {
  access_token: string;
  token_type: string;
}

export interface FacultyProfile {
  id: string;
  user_id: string;
  full_name: string;
  phone: string | null;
  qualification: string | null;
  experience: string | null;
  specialization: string | null;
  bio: string | null;
  status: string;
  reviewed_at: string | null;
  reviewed_by: string | null;
  review_comment: string | null;
  rejection_reason: string | null;
  created_at: string;
  updated_at: string;
}

export interface FacultyProfileReviewItem {
  faculty_email: string;
  profile: FacultyProfile;
}

export interface FacultyApprovalRequest {
  comment?: string | null;
}

export interface FacultyRejectionRequest {
  reason: string;
}

export interface FacultyChangesRequest {
  comment: string;
}
