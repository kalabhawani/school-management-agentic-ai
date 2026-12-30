"use client";

import { useEffect, useState } from "react";
import { reviewerApiFileRequest, reviewerApiRequest } from "@/lib/api";
import type { BatchMaterial } from "@/types/admin-batch";

interface BatchMaterialPreviewProps {
  materials?: BatchMaterial[];
}

function formatFileSize(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes < 0) return "Size unavailable";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function getStatusClasses(status: BatchMaterial["status"]): string {
  switch (status) {
    case "APPROVED": return "bg-green-100 text-green-700";
    case "REJECTED": return "bg-red-100 text-red-700";
    case "CHANGES_REQUESTED": return "bg-amber-100 text-amber-700";
    default: return "bg-blue-100 text-blue-700";
  }
}

export default function BatchMaterialPreview({ materials = [] }: BatchMaterialPreviewProps) {
  const [preview, setPreview] = useState<{ item: BatchMaterial; url: string } | null>(null);
  const [loadingId, setLoadingId] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [deletedIds, setDeletedIds] = useState<string[]>([]);
  const [deletingId, setDeletingId] = useState<string | null>(null);

  useEffect(() => () => {
    if (preview) URL.revokeObjectURL(preview.url);
  }, [preview]);

  async function deleteMaterial(item: BatchMaterial) {
    const confirmed = window.confirm(
      `Permanently delete "${item.original_filename}"? This also removes the stored file and frees the faculty upload slot.`
    );
    if (!confirmed) return;
    setDeletingId(item.id);
    setError("");
    try {
      await reviewerApiRequest<void>(
        `/api/admin/course-materials/${encodeURIComponent(item.id)}`,
        { method: "DELETE" }
      );
      setDeletedIds((previous) => [...previous, item.id]);
      if (preview?.item.id === item.id) {
        URL.revokeObjectURL(preview.url);
        setPreview(null);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to delete this file.");
    } finally {
      setDeletingId(null);
    }
  }
  async function openPreview(item: BatchMaterial) {
    setLoadingId(item.id);
    setError("");
    try {
      const base = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";
      const blob = await reviewerApiFileRequest(
        `${base}/api/admin/course-materials/${encodeURIComponent(item.id)}/content`.replace(base, "")
      );
      const url = URL.createObjectURL(blob);
      setPreview((previous) => {
        if (previous) URL.revokeObjectURL(previous.url);
        return { item, url };
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to preview this file.");
    } finally {
      setLoadingId(null);
    }
  }

  return (
    <section className="rounded-xl border border-gray-200 bg-white p-5 shadow-sm">
      <h3 className="text-lg font-semibold text-gray-900">Course materials</h3>
      <p className="mt-1 text-sm text-gray-600">
        Review all uploaded PDFs and videos as part of this single course submission.
      </p>
      {error && <p role="alert" className="mt-3 rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</p>}
      {materials.filter((material) => !deletedIds.includes(material.id)).length === 0 ? (
        <p className="mt-4 rounded-lg border border-dashed border-gray-300 bg-gray-50 px-4 py-6 text-center text-sm text-gray-600">
          No PDF or video materials were included in this submission.
        </p>
      ) : (
        <div className="mt-4 space-y-3">
          {materials.filter((material) => !deletedIds.includes(material.id)).map((material) => (
            <article key={material.id} className="rounded-lg border border-gray-200 p-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="min-w-0">
                  <p className="break-words font-medium text-gray-900">{material.title}</p>
                  <p className="mt-1 break-all text-sm text-gray-600">{material.original_filename}</p>
                </div>
                <span className={`rounded-full px-2.5 py-1 text-xs font-medium ${getStatusClasses(material.status)}`}>
                  {material.status.replaceAll("_", " ")}
                </span>
              </div>
              {material.description && <p className="mt-2 whitespace-pre-wrap text-sm text-gray-600">{material.description}</p>}
              <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
                <span className="text-xs text-gray-500">
                  {material.content_type === "application/pdf" ? "PDF document" : "MP4 video"} · {formatFileSize(material.file_size)}
                </span>
                <div className="flex flex-wrap gap-2">
                  <button type="button" disabled={loadingId !== null || deletingId !== null} onClick={() => void openPreview(material)}
                    className="rounded-lg border border-blue-200 px-3 py-2 text-sm font-medium text-blue-700 disabled:opacity-50">
                    {loadingId === material.id ? "Loading…" : "Preview in review"}
                  </button>
                  <button type="button" disabled={loadingId !== null || deletingId !== null} onClick={() => void deleteMaterial(material)}
                    className="rounded-lg border border-red-200 px-3 py-2 text-sm font-medium text-red-700 disabled:opacity-50">
                    {deletingId === material.id ? "Deleting…" : "Delete permanently"}
                  </button>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}
      {preview && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
          <div className="flex max-h-[92vh] w-full max-w-5xl flex-col rounded-xl bg-white p-4">
            <div className="mb-3 flex items-center justify-between gap-3">
              <h3 className="truncate font-semibold">{preview.item.title}</h3>
              <div className="flex gap-2">
                <a href={preview.url} download={preview.item.original_filename} className="rounded-lg border px-3 py-2 text-sm">Download</a>
                <button type="button" onClick={() => { URL.revokeObjectURL(preview.url); setPreview(null); }} className="rounded-lg border px-3 py-2 text-sm">Close</button>
              </div>
            </div>
            {preview.item.content_type === "application/pdf"
              ? <iframe title={preview.item.title} src={preview.url} className="h-[78vh] w-full" />
              : <video src={preview.url} controls playsInline className="max-h-[78vh] w-full bg-black" />}
          </div>
        </div>
      )}
    </section>
  );
}
