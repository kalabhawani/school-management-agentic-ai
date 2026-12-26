import { reviewerApiRequest } from "@/lib/api";
import type { CourseMaterial, CourseMaterialStatus } from "@/services/faculty-material.service";

export async function getCourseMaterialsForReview(status?: CourseMaterialStatus): Promise<CourseMaterial[]> {
  const query = status ? `?material_status=${encodeURIComponent(status)}` : "";
  return reviewerApiRequest<CourseMaterial[]>(`/api/admin/course-materials${query}`);
}

export async function reviewCourseMaterial(
  materialId: string,
  action: "approve" | "reject" | "request-changes",
  comment?: string
): Promise<CourseMaterial> {
  const body = action === "reject" ? { reason: comment ?? "" } : action === "request-changes" ? { comment: comment ?? "" } : { comment: comment || null };
  return reviewerApiRequest<CourseMaterial>(
    `/api/admin/course-materials/${encodeURIComponent(materialId)}/${action}`,
    { method: "POST", body: JSON.stringify(body) }
  );
}

export function getCourseMaterialPreviewUrl(materialId: string): string {
  const base = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";
  return `${base}/api/admin/course-materials/${encodeURIComponent(materialId)}/content`;
}
