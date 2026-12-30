import type {
  CourseBatch,
  CourseBatchStatus,
} from "@/types/course-batch";

export interface AdminBatchReviewItem {
  batch: CourseBatch;
  course_title: string;
  faculty_email: string;
  materials: BatchMaterial[];
}

export interface AdminBatchApprovalRequest { comment?: string | null; }
export interface AdminBatchRejectionRequest { reason: string; }
export interface AdminBatchChangesRequest { comment: string; }
export interface AdminBatchReviewResponse {
  id: string;
  status: CourseBatchStatus;
  reviewed_at: string;
  reviewed_by: string;
  review_comment: string | null;
}
export type BatchMaterialStatus = "PENDING" | "APPROVED" | "REJECTED" | "CHANGES_REQUESTED";
export interface BatchMaterial {
  id: string;
  course_id: string;
  batch_id: string | null;
  faculty_id: string;
  title: string;
  description: string | null;
  original_filename: string;
  content_type: string;
  file_size: number;
  status: BatchMaterialStatus;
  reviewed_by: string | null;
  reviewed_at: string | null;
  review_comment: string | null;
  created_at: string;
  updated_at: string;
  faculty_email?: string;
  exam_title?: string;
  course_name?: string | null;
}
