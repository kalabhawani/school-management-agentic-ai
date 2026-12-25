
export type CourseBatchStatus =
  | "DRAFT"
  | "PENDING"
  | "APPROVED"
  | "REJECTED"
  | "CHANGES_REQUESTED";

export interface CourseBatch {
  id: string;
  course_id: string;
  faculty_id: string;
  name: string;
  description: string;
  schedule: string;
  duration: string;
  price: string | number;
  status: CourseBatchStatus;
  reviewed_by: string | null;
  reviewed_at: string | null;
  review_comment: string | null;
  created_at: string;
  updated_at: string;
}

export interface CourseBatchCreate {
  course_id: string;
  name: string;
  description: string;
  schedule: string;
  duration: string;
  price: string;
}

export type CourseBatchUpdate = Partial<
  Omit<CourseBatchCreate, "course_id">
>;
