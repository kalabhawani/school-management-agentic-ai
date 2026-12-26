
"use client";

import type { AdminBatchReviewItem } from "@/types/admin-batch";
import BatchMaterialPreview from "@/components/reviewer/BatchMaterialPreview";
import BatchReviewActions from "@/components/reviewer/BatchReviewActions";

interface BatchReviewDetailsProps {
  item: AdminBatchReviewItem;
  onBack: () => void;
  onReviewSuccess: () => void;
}

function formatDate(value: string | null | undefined): string {
  if (!value) {
    return "Not available";
  }

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return "Not available";
  }

  return date.toLocaleString();
}

function formatPrice(value: string | number): string {
  const amount = Number(value);

  if (!Number.isFinite(amount)) {
    return String(value);
  }

  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 2,
  }).format(amount);
}

function DetailRow({
  label,
  value,
}: {
  label: string;
  value: string;
}) {
  return (
    <div className="border-b border-gray-100 py-3 last:border-b-0">
      <dt className="text-sm text-gray-500">{label}</dt>
      <dd className="mt-1 break-words text-sm font-medium text-gray-900">
        {value || "Not provided"}
      </dd>
    </div>
  );
}

export default function BatchReviewDetails({
  item,
  onBack,
  onReviewSuccess,
}: BatchReviewDetailsProps) {
  const { batch } = item;

  return (
    <div className="space-y-5">
      <button
        type="button"
        onClick={onBack}
        className="inline-flex items-center gap-2 text-sm font-medium text-blue-700 hover:text-blue-900"
      >
        <span aria-hidden="true">←</span>
        Back to pending courses
      </button>

      <section className="rounded-xl border border-gray-200 bg-white p-5 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p className="text-sm font-medium text-blue-700">
              {item.course_title}
            </p>
            <h2 className="mt-1 text-xl font-semibold text-gray-900">
              {batch.name}
            </h2>
          </div>

          <span className="rounded-full bg-blue-100 px-3 py-1 text-xs font-semibold text-blue-700">
            {batch.status.replaceAll("_", " ")}
          </span>
        </div>

        <div className="mt-5">
          <h3 className="text-base font-semibold text-gray-900">
            Course information
          </h3>

          <dl className="mt-2 grid grid-cols-1 gap-x-8 sm:grid-cols-2">
            <DetailRow
              label="Course"
              value={item.course_title}
            />
            <DetailRow
              label="Faculty email"
              value={item.faculty_email}
            />
            <DetailRow
              label="Batch name"
              value={batch.name}
            />
            <DetailRow
              label="Schedule"
              value={batch.schedule}
            />
            <DetailRow
              label="Duration"
              value={batch.duration}
            />
            <DetailRow
              label="Price"
              value={formatPrice(batch.price)}
            />
            <DetailRow
              label="Created"
              value={formatDate(batch.created_at)}
            />
            <DetailRow
              label="Last updated"
              value={formatDate(batch.updated_at)}
            />
          </dl>
        </div>

        <div className="mt-5 border-t border-gray-100 pt-4">
          <h3 className="text-base font-semibold text-gray-900">
            Description
          </h3>
          <p className="mt-2 whitespace-pre-wrap text-sm leading-6 text-gray-700">
            {batch.description || "No description provided."}
          </p>
        </div>

        {batch.review_comment && (
          <div className="mt-5 rounded-lg bg-gray-50 p-4">
            <h3 className="text-sm font-semibold text-gray-800">
              Previous review comment
            </h3>
            <p className="mt-1 whitespace-pre-wrap text-sm text-gray-700">
              {batch.review_comment}
            </p>
          </div>
        )}
      </section>

      <BatchMaterialPreview materials={item.materials ?? []} />

      {batch.status === "PENDING" ? (
        <BatchReviewActions
          batchId={batch.id}
          onSuccess={onReviewSuccess}
        />
      ) : (
        <div className="rounded-lg border border-gray-200 bg-gray-50 p-4 text-sm text-gray-600">
          This course submission is no longer pending review. Refresh the pending list to
          see the latest approval status.
        </div>
      )}
    </div>
  );
}
