
import { facultyApiRequest } from "@/lib/api";

import type {
  CourseBatch,
  CourseBatchCreate,
  CourseBatchUpdate,
} from "@/types/course-batch";

export async function getFacultyBatches(
  courseId?: string
): Promise<CourseBatch[]> {
  const query = courseId
    ? `?course_id=${encodeURIComponent(courseId)}`
    : "";

  return facultyApiRequest<CourseBatch[]>(
    `/api/faculty/batches${query}`
  );
}

export async function createFacultyBatch(
  data: CourseBatchCreate
): Promise<CourseBatch> {
  return facultyApiRequest<CourseBatch>(
    "/api/faculty/batches",
    {
      method: "POST",
      body: JSON.stringify(data),
    }
  );
}

export async function updateFacultyBatch(
  batchId: string,
  data: CourseBatchUpdate
): Promise<CourseBatch> {
  return facultyApiRequest<CourseBatch>(
    `/api/faculty/batches/${encodeURIComponent(batchId)}`,
    {
      method: "PATCH",
      body: JSON.stringify(data),
    }
  );
}

export async function submitFacultyBatch(
  batchId: string
): Promise<CourseBatch> {
  return facultyApiRequest<CourseBatch>(
    `/api/faculty/batches/${encodeURIComponent(batchId)}/submit`,
    {
      method: "POST",
    }
  );
}
