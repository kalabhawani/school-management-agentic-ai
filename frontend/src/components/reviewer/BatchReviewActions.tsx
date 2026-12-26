
"use client";

import { useState } from "react";
import {
  approveBatch,
  rejectBatch,
  requestBatchChanges,
} from "@/services/admin-batch.service";

interface BatchReviewActionsProps {
  batchId: string;
  onSuccess: () => void;
}

type ReviewAction = "approve" | "reject" | "request-changes";

export default function BatchReviewActions({
  batchId,
  onSuccess,
}: BatchReviewActionsProps) {
  const [comment, setComment] = useState("");
  const [loadingAction, setLoadingAction] = useState<ReviewAction | null>(
    null
  );
  const [error, setError] = useState("");

  const isLoading = loadingAction !== null;

  async function handleAction(action: ReviewAction) {
    setError("");

    if (action !== "approve" && !comment.trim()) {
      setError(
        action === "reject"
          ? "Please provide a reason before rejecting this course."
          : "Please explain what changes are required."
      );
      return;
    }

    try {
      setLoadingAction(action);

      if (action === "approve") {
        await approveBatch(batchId, {
          comment: comment.trim() || null,
        });
      } else if (action === "reject") {
        await rejectBatch(batchId, {
          reason: comment.trim(),
        });
      } else {
        await requestBatchChanges(batchId, {
          comment: comment.trim(),
        });
      }

      onSuccess();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to complete the review action. Please try again."
      );
    } finally {
      setLoadingAction(null);
    }
  }

  return (
    <section className="rounded-xl border border-gray-200 bg-white p-5 shadow-sm">
      <h3 className="text-lg font-semibold text-gray-900">
        Review decision
      </h3>

      <p className="mt-1 text-sm text-gray-600">
        Approve the complete course, including all attached PDFs and videos, or send it back to faculty.
      </p>

      <div className="mt-4">
        <label
          htmlFor="batch-review-comment"
          className="mb-2 block text-sm font-medium text-gray-700"
        >
          Review comment
          <span className="ml-1 font-normal text-gray-500">
            (required for rejection or change requests)
          </span>
        </label>

        <textarea
          id="batch-review-comment"
          value={comment}
          onChange={(event) => setComment(event.target.value)}
          disabled={isLoading}
          rows={4}
          maxLength={2000}
          placeholder="Enter your feedback for the faculty member..."
          className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm text-gray-900 outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-100 disabled:bg-gray-100"
        />

        <p className="mt-1 text-right text-xs text-gray-500">
          {comment.length}/2000 characters
        </p>
      </div>

      {error && (
        <div
          role="alert"
          className="mt-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700"
        >
          {error}
        </div>
      )}

      <div className="mt-5 flex flex-wrap gap-3">
        <button
          type="button"
          onClick={() => void handleAction("approve")}
          disabled={isLoading}
          className="rounded-lg bg-green-600 px-4 py-2.5 text-sm font-medium text-white transition hover:bg-green-700 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {loadingAction === "approve" ? "Approving..." : "Approve complete course"}
        </button>

        <button
          type="button"
          onClick={() => void handleAction("request-changes")}
          disabled={isLoading}
          className="rounded-lg bg-amber-500 px-4 py-2.5 text-sm font-medium text-white transition hover:bg-amber-600 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {loadingAction === "request-changes"
            ? "Submitting..."
            : "Request changes"}
        </button>

        <button
          type="button"
          onClick={() => void handleAction("reject")}
          disabled={isLoading}
          className="rounded-lg bg-red-600 px-4 py-2.5 text-sm font-medium text-white transition hover:bg-red-700 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {loadingAction === "reject" ? "Rejecting..." : "Reject course"}
        </button>
      </div>
    </section>
  );
}
