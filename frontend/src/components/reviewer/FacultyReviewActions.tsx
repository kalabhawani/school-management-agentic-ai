
"use client";

import { useState } from "react";

import {
  approveFacultyProfile,
  rejectFacultyProfile,
  requestFacultyProfileChanges,
} from "@/services/faculty-review.service";

interface FacultyReviewActionsProps {
  profileId: string;
  onSuccess: () => void;
}

export default function FacultyReviewActions({
  profileId,
  onSuccess,
}: FacultyReviewActionsProps) {
  const [comment, setComment] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleAction(
    action: "approve" | "reject" | "request-changes"
  ) {
    setError("");

    if (
      (action === "reject" || action === "request-changes") &&
      !comment.trim()
    ) {
      setError(
        action === "reject"
          ? "Please provide a rejection reason."
          : "Please provide a comment describing the required changes."
      );
      return;
    }

    setLoading(true);

    try {
      if (action === "approve") {
        await approveFacultyProfile(profileId, {
          comment: comment.trim() || null,
        });
      }

      if (action === "reject") {
        await rejectFacultyProfile(profileId, {
          reason: comment.trim(),
        });
      }

      if (action === "request-changes") {
        await requestFacultyProfileChanges(profileId, {
          comment: comment.trim(),
        });
      }

      setComment("");
      onSuccess();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to complete the review action."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="mt-5 border-t border-slate-200 pt-4">
      <label
        htmlFor={`review-comment-${profileId}`}
        className="mb-2 block text-sm font-medium text-slate-700"
      >
        Review comment / reason
      </label>

      <textarea
        id={`review-comment-${profileId}`}
        value={comment}
        onChange={(event) => setComment(event.target.value)}
        disabled={loading}
        rows={3}
        placeholder="Enter an optional approval comment or explain required changes..."
        className="w-full rounded-lg border border-slate-300 p-3 text-sm text-slate-900 outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100 disabled:opacity-50"
      />

      {error && (
        <p className="mt-2 text-sm text-red-600">
          {error}
        </p>
      )}

      <div className="mt-4 flex flex-wrap gap-3">
        <button
          type="button"
          onClick={() => handleAction("approve")}
          disabled={loading}
          className="rounded-lg bg-green-600 px-4 py-2 text-sm font-medium text-white hover:bg-green-700 disabled:opacity-50"
        >
          {loading ? "Processing..." : "Approve"}
        </button>

        <button
          type="button"
          onClick={() => handleAction("request-changes")}
          disabled={loading}
          className="rounded-lg bg-amber-500 px-4 py-2 text-sm font-medium text-white hover:bg-amber-600 disabled:opacity-50"
        >
          Request Changes
        </button>

        <button
          type="button"
          onClick={() => handleAction("reject")}
          disabled={loading}
          className="rounded-lg bg-red-600 px-4 py-2 text-sm font-medium text-white hover:bg-red-700 disabled:opacity-50"
        >
          Reject
        </button>
      </div>
    </div>
  );
}
