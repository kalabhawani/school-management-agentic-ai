
import { reviewerApiRequest } from "@/lib/api";

import type {
  AdminBatchReviewItem,
  AdminBatchApprovalRequest,
  AdminBatchRejectionRequest,
  AdminBatchChangesRequest,
} from "@/types/admin-batch";

const ADMIN_BATCH_ENDPOINT = "/api/admin/batches";

export async function getPendingBatches(): Promise<
  AdminBatchReviewItem[]
> {
  return reviewerApiRequest<AdminBatchReviewItem[]>(
    ADMIN_BATCH_ENDPOINT
  );
}

export async function getBatchForReview(
  batchId: string
): Promise<AdminBatchReviewItem> {
  return reviewerApiRequest<AdminBatchReviewItem>(
    `${ADMIN_BATCH_ENDPOINT}/${encodeURIComponent(batchId)}`
  );
}

export async function approveBatch(
  batchId: string,
  data: AdminBatchApprovalRequest = {}
): Promise<AdminBatchReviewItem> {
  return reviewerApiRequest<AdminBatchReviewItem>(
    `${ADMIN_BATCH_ENDPOINT}/${encodeURIComponent(batchId)}/approve`,
    {
      method: "POST",
      body: JSON.stringify(data),
    }
  );
}

export async function rejectBatch(
  batchId: string,
  data: AdminBatchRejectionRequest
): Promise<AdminBatchReviewItem> {
  return reviewerApiRequest<AdminBatchReviewItem>(
    `${ADMIN_BATCH_ENDPOINT}/${encodeURIComponent(batchId)}/reject`,
    {
      method: "POST",
      body: JSON.stringify(data),
    }
  );
}

export async function requestBatchChanges(
  batchId: string,
  data: AdminBatchChangesRequest
): Promise<AdminBatchReviewItem> {
  return reviewerApiRequest<AdminBatchReviewItem>(
    `${ADMIN_BATCH_ENDPOINT}/${encodeURIComponent(batchId)}/request-changes`,
    {
      method: "POST",
      body: JSON.stringify(data),
    }
  );
}
