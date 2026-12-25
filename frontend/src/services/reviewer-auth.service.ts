
import {
  reviewerApiRequest,
  setReviewerAccessToken,
} from "@/lib/api";

import type {
  ReviewerLoginRequest,
  ReviewerLoginResponse,
  ReviewerRefreshResponse,
  ReviewerUser,
} from "@/types/reviewer";

function validateReviewer(user: ReviewerUser): void {
  if (
    !user.is_active ||
    !["ADMIN", "SUPER_ADMIN"].includes(user.role)
  ) {
    throw new Error("Unauthorized reviewer account.");
  }
}

export async function reviewerLogin(
  credentials: ReviewerLoginRequest
): Promise<ReviewerLoginResponse> {
  const response =
    await reviewerApiRequest<ReviewerLoginResponse>(
      "/api/reviewer/auth/login",
      {
        method: "POST",
        body: JSON.stringify(credentials),
      }
    );

  validateReviewer(response.user);

  setReviewerAccessToken(response.access_token);

  return response;
}

export async function refreshReviewerSession(): Promise<boolean> {
  try {
    const response =
      await reviewerApiRequest<ReviewerRefreshResponse>(
        "/api/reviewer/auth/refresh",
        {
          method: "POST",
        }
      );

    setReviewerAccessToken(response.access_token);

    return true;
  } catch {
    setReviewerAccessToken(null);
    return false;
  }
}

export async function getCurrentReviewer(): Promise<ReviewerUser> {
  try {
    const reviewer =
      await reviewerApiRequest<ReviewerUser>(
        "/api/reviewer/auth/me"
      );

    validateReviewer(reviewer);

    return reviewer;
  } catch (error) {
    setReviewerAccessToken(null);
    throw error;
  }
}

export async function reviewerLogout(): Promise<void> {
  try {
    await reviewerApiRequest<{ message: string }>(
      "/api/reviewer/auth/logout",
      {
        method: "POST",
      }
    );
  } finally {
    setReviewerAccessToken(null);
  }
}
