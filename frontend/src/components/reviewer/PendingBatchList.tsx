
"use client";

import { useCallback, useEffect, useState } from "react";
import {
  getPendingBatches,
} from "@/services/admin-batch.service";
import type { AdminBatchReviewItem } from "@/types/admin-batch";
import BatchReviewDetails from "@/components/reviewer/BatchReviewDetails";

function formatDate(value: string): string {
  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return "Date unavailable";
  }

  return date.toLocaleDateString();
}

function getErrorMessage(error: unknown): string {
  return error instanceof Error
    ? error.message
    : "Unable to load pending batches. Please try again.";
}

export default function PendingBatchList() {
  const [batches, setBatches] = useState<AdminBatchReviewItem[]>([]);
  const [selectedBatchId, setSelectedBatchId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");

  const loadBatches = useCallback(async (isRefresh = false) => {
    if (isRefresh) {
      setRefreshing(true);
    } else {
      setLoading(true);
    }

    setError("");

    try {
      const result = await getPendingBatches();
      setBatches(result);

      setSelectedBatchId((currentId) => {
        if (currentId && result.some((item) => item.batch.id === currentId)) {
          return currentId;
        }

        return null;
      });
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);


useEffect(() => {
  let active = true;

  getPendingBatches()
    .then((result) => {
      if (active) {
        setBatches(result);
        setError("");
      }
    })
    .catch((err: unknown) => {
      if (active) {
        setError(getErrorMessage(err));
      }
    })
    .finally(() => {
      if (active) {
        setLoading(false);
      }
    });

  return () => {
    active = false;
  };
}, []);


  const selectedBatch = batches.find(
    (item) => item.batch.id === selectedBatchId
  );

  function handleReviewSuccess() {
    setBatches((current) =>
      current.filter((item) => item.batch.id !== selectedBatchId)
    );
    setSelectedBatchId(null);
  }

  if (loading) {
    return (
      <div className="rounded-xl border border-gray-200 bg-white p-8 text-center">
        <p className="text-sm text-gray-600">Loading pending course submissions...</p>
      </div>
    );
  }

  if (selectedBatch) {
    return (
      <BatchReviewDetails
        item={selectedBatch}
        onBack={() => setSelectedBatchId(null)}
        onReviewSuccess={handleReviewSuccess}
      />
    );
  }

  return (
    <section className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-gray-900">
            Pending courses
          </h2>
          <p className="mt-1 text-sm text-gray-600">
            Review each course submission with its details and all attached learning materials.
          </p>
        </div>

        <button
          type="button"
          onClick={() => void loadBatches(true)}
          disabled={refreshing}
          className="rounded-lg border border-gray-300 bg-white px-4 py-2 text-sm font-medium text-gray-700 transition hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {refreshing ? "Refreshing..." : "Refresh"}
        </button>
      </div>

      {error && (
        <div
          role="alert"
          className="rounded-lg border border-red-200 bg-red-50 p-4"
        >
          <p className="text-sm text-red-700">{error}</p>
          <button
            type="button"
            onClick={() => void loadBatches()}
            className="mt-2 text-sm font-medium text-red-800 underline hover:text-red-900"
          >
            Try again
          </button>
        </div>
      )}

      {!error && batches.length === 0 && (
        <div className="rounded-xl border border-dashed border-gray-300 bg-white px-6 py-10 text-center">
          <h3 className="text-base font-semibold text-gray-800">
            No pending course submissions
          </h3>
          <p className="mt-2 text-sm text-gray-500">
            New faculty course submissions will appear here for review.
          </p>
        </div>
      )}

      {batches.length > 0 && (
        <div className="space-y-3">
          {batches.map((item) => (
            <button
              key={item.batch.id}
              type="button"
              onClick={() => setSelectedBatchId(item.batch.id)}
              className="block w-full rounded-xl border border-gray-200 bg-white p-5 text-left shadow-sm transition hover:border-blue-300 hover:bg-blue-50/30 focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="min-w-0">
                  <p className="text-sm font-medium text-blue-700">
                    {item.course_title}
                  </p>
                  <h3 className="mt-1 break-words text-base font-semibold text-gray-900">
                    {item.batch.name}
                  </h3>
                  <p className="mt-2 text-sm text-gray-600">
                    Faculty: {item.faculty_email}
                  </p>
                </div>

                <span className="rounded-full bg-blue-100 px-3 py-1 text-xs font-semibold text-blue-700">
                  Pending
                </span>
              </div>

              <p className="mt-3 line-clamp-2 text-sm text-gray-600">
                {item.batch.description || "No description provided."}
              </p>

              <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-gray-100 pt-3 text-xs text-gray-500">
                <span>Schedule: {item.batch.schedule}</span>
                <span>Submitted: {formatDate(item.batch.created_at)}</span>
                <span className="font-medium text-blue-700">
                  View details →
                </span>
              </div>
            </button>
          ))}
        </div>
      )}
    </section>
  );
}
