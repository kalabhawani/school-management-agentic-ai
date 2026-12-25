
"use client";

import type { BatchMaterial } from "@/types/admin-batch";

interface BatchMaterialPreviewProps {
  materials?: BatchMaterial[];
}

function formatFileSize(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes < 0) {
    return "Size unavailable";
  }

  if (bytes < 1024) {
    return `${bytes} B`;
  }

  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`;
  }

  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function getMaterialType(contentType: string): string {
  if (contentType === "application/pdf") {
    return "PDF document";
  }

  if (contentType === "video/mp4") {
    return "MP4 video";
  }

  return contentType || "Unknown file type";
}

function getStatusClasses(status: BatchMaterial["status"]): string {
  switch (status) {
    case "APPROVED":
      return "bg-green-100 text-green-700";
    case "REJECTED":
      return "bg-red-100 text-red-700";
    case "CHANGES_REQUESTED":
      return "bg-amber-100 text-amber-700";
    default:
      return "bg-blue-100 text-blue-700";
  }
}

export default function BatchMaterialPreview({
  materials = [],
}: BatchMaterialPreviewProps) {
  return (
    <section className="rounded-xl border border-gray-200 bg-white p-5 shadow-sm">
      <div>
        <h3 className="text-lg font-semibold text-gray-900">
          Batch materials
        </h3>
        <p className="mt-1 text-sm text-gray-600">
          Documents and videos submitted for this batch.
        </p>
      </div>

      {materials.length === 0 ? (
        <div className="mt-4 rounded-lg border border-dashed border-gray-300 bg-gray-50 px-4 py-6 text-center">
          <p className="text-sm font-medium text-gray-700">
            Material preview is not connected yet.
          </p>
          <p className="mt-1 text-xs text-gray-500">
            A reviewer-authorized backend API for listing and securely
            previewing batch materials is required before files can be shown
            here.
          </p>
        </div>
      ) : (
        <div className="mt-4 space-y-3">
          {materials.map((material) => (
            <div
              key={material.id}
              className="rounded-lg border border-gray-200 p-4"
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="min-w-0">
                  <p className="break-words font-medium text-gray-900">
                    {material.title}
                  </p>
                  <p className="mt-1 break-all text-sm text-gray-600">
                    {material.original_filename}
                  </p>
                </div>

                <span
                  className={`rounded-full px-2.5 py-1 text-xs font-medium ${getStatusClasses(
                    material.status
                  )}`}
                >
                  {material.status.replaceAll("_", " ")}
                </span>
              </div>

              {material.description && (
                <p className="mt-2 whitespace-pre-wrap text-sm text-gray-600">
                  {material.description}
                </p>
              )}

              <div className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-xs text-gray-500">
                <span>{getMaterialType(material.content_type)}</span>
                <span>{formatFileSize(material.file_size)}</span>
              </div>

              {material.review_comment && (
                <p className="mt-3 rounded-md bg-gray-50 p-3 text-sm text-gray-700">
                  <span className="font-medium">Review comment: </span>
                  {material.review_comment}
                </p>
              )}
            </div>
          ))}

          <p className="text-xs text-gray-500">
            File playback and document preview require a secure reviewer
            download/preview endpoint. No faculty-only file endpoint is used
            here.
          </p>
        </div>
      )}
    </section>
  );
}
