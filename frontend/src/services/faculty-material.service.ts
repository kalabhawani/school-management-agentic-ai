import { facultyApiRequest } from "@/lib/api";

export type CourseMaterialStatus =
  | "PENDING"
  | "APPROVED"
  | "REJECTED"
  | "CHANGES_REQUESTED";

export interface CourseMaterial {
  id: string;
  course_id: string;
  batch_id: string | null;
  faculty_id: string;
  title: string;
  description: string | null;
  original_filename: string;
  content_type: string;
  file_size: number;
  status: CourseMaterialStatus;
  reviewed_by: string | null;
  reviewed_at: string | null;
  review_comment: string | null;
  created_at: string;
  updated_at: string;
}

export interface CourseMaterialUpload {
  file: File;
  title: string;
  description?: string;
}

export const COURSE_MATERIAL_LIMITS = {
  pdfBytes: 10 * 1024 * 1024,
  videoBytes: 200 * 1024 * 1024,
  pdfCount: 5,
  videoCount: 5,
  totalCount: 10,
} as const;

export function getCourseMaterialType(file: File): "pdf" | "video" | null {
  const extension = file.name.split(".").pop()?.toLowerCase();
  if (extension === "pdf" && file.type === "application/pdf") return "pdf";
  if (extension === "mp4" && file.type === "video/mp4") return "video";
  return null;
}

export async function getCourseMaterials(batchId: string): Promise<CourseMaterial[]> {
  return facultyApiRequest<CourseMaterial[]>(
    `/api/faculty/batches/${encodeURIComponent(batchId)}/materials`
  );
}

export async function uploadCourseMaterial(
  batchId: string,
  item: CourseMaterialUpload
): Promise<CourseMaterial> {
  const body = new FormData();
  body.append("file", item.file);
  body.append("title", item.title.trim() || item.file.name.replace(/\\.[^.]+$/, ""));
  if (item.description?.trim()) body.append("description", item.description.trim());

  return facultyApiRequest<CourseMaterial>(
    `/api/faculty/batches/${encodeURIComponent(batchId)}/materials`,
    { method: "POST", body }
  );
}
