
import { reviewerApiRequest } from "@/lib/api";

import type {
  FacultyProfileReviewItem,
  FacultyApprovalRequest,
  FacultyRejectionRequest,
  FacultyChangesRequest,
} from "@/types/reviewer";

const FACULTY_REVIEW_ENDPOINT = "/api/admin/faculty-profiles";

export async function getPendingFacultyProfiles(): Promise<
  FacultyProfileReviewItem[]
> {
  return reviewerApiRequest<FacultyProfileReviewItem[]>(
    FACULTY_REVIEW_ENDPOINT
  );
}

export async function getFacultyProfile(
  profileId: string
): Promise<FacultyProfileReviewItem> {
  return reviewerApiRequest<FacultyProfileReviewItem>(
    `${FACULTY_REVIEW_ENDPOINT}/${profileId}`
  );
}

export async function approveFacultyProfile(
  profileId: string,
  data: FacultyApprovalRequest = {}
): Promise<FacultyProfileReviewItem> {
  return reviewerApiRequest<FacultyProfileReviewItem>(
    `${FACULTY_REVIEW_ENDPOINT}/${profileId}/approve`,
    {
      method: "POST",
      body: JSON.stringify(data),
    }
  );
}

export async function rejectFacultyProfile(
  profileId: string,
  data: FacultyRejectionRequest
): Promise<FacultyProfileReviewItem> {
  return reviewerApiRequest<FacultyProfileReviewItem>(
    `${FACULTY_REVIEW_ENDPOINT}/${profileId}/reject`,
    {
      method: "POST",
      body: JSON.stringify(data),
    }
  );
}

export async function requestFacultyProfileChanges(
  profileId: string,
  data: FacultyChangesRequest
): Promise<FacultyProfileReviewItem> {
  return reviewerApiRequest<FacultyProfileReviewItem>(
    `${FACULTY_REVIEW_ENDPOINT}/${profileId}/request-changes`,
    {
      method: "POST",
      body: JSON.stringify(data),
    }
  );
}
