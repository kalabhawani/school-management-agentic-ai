"use client";

import { useEffect, useState } from "react";
import { reviewerApiFileRequest } from "@/lib/api";
import { getCourseMaterialPreviewUrl, getCourseMaterialsForReview, reviewCourseMaterial } from "@/services/admin-course-material.service";
import type { CourseMaterial, CourseMaterialStatus } from "@/services/faculty-material.service";

function sizeLabel(bytes: number) {
  return bytes < 1024 * 1024 ? `${(bytes / 1024).toFixed(0)} KB` : `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export default function CourseMaterialReview() {
  const [status, setStatus] = useState<CourseMaterialStatus | "ALL">("PENDING");
  const [items, setItems] = useState<CourseMaterial[]>([]);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [comments, setComments] = useState<Record<string, string>>({});
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [preview, setPreview] = useState<{ item: CourseMaterial; url: string } | null>(null);

  async function load() {
    setLoading(true);
    setError("");
    try {
      setItems(await getCourseMaterialsForReview(status === "ALL" ? undefined : status));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load materials.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { void load(); }, [status]);

  async function openPreview(item: CourseMaterial) {
    setError("");
    try {
      const blob = await reviewerApiFileRequest(getCourseMaterialPreviewUrl(item.id).replace(process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000", ""));
      const url = URL.createObjectURL(blob);
      setPreview((previous) => {
        if (previous) URL.revokeObjectURL(previous.url);
        return { item, url };
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to preview file.");
    }
  }

  async function act(item: CourseMaterial, action: "approve" | "reject" | "request-changes") {
    const comment = comments[item.id]?.trim() ?? "";
    if ((action === "reject" || action === "request-changes") && comment.length < 3) {
      setError("Enter a reason or change request of at least 3 characters.");
      return;
    }
    setBusyId(item.id);
    setError("");
    setNotice("");
    try {
      await reviewCourseMaterial(item.id, action, comment);
      setNotice(`"${item.title}" has been ${action === "request-changes" ? "sent back for changes" : action + "d"}.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Review action failed.");
    } finally {
      setBusyId(null);
    }
  }

  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview.url); }, [preview]);

  return <section className="space-y-5 rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
    <div className="flex flex-wrap items-center justify-between gap-3">
      <div><h2 className="text-xl font-bold text-slate-900">Course Material Reviews</h2><p className="mt-1 text-sm text-slate-500">Review faculty-uploaded PDFs and recorded lessons before students can access them.</p></div>
      <select value={status} onChange={(event) => setStatus(event.target.value as CourseMaterialStatus | "ALL")} className="rounded-lg border px-3 py-2 text-sm">
        <option value="PENDING">Pending</option><option value="APPROVED">Approved</option><option value="REJECTED">Rejected</option><option value="CHANGES_REQUESTED">Changes Requested</option><option value="ALL">All statuses</option>
      </select>
    </div>
    {error && <p role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</p>}
    {notice && <p role="status" className="rounded-lg bg-green-50 p-3 text-sm text-green-700">{notice}</p>}
    {loading ? <p className="text-sm text-slate-500">Loading materials...</p> : items.length === 0 ? <p className="rounded-lg border border-dashed p-8 text-center text-sm text-slate-500">No materials found for this status.</p> : <div className="space-y-4">
      {items.map((item) => <article key={item.id} className="rounded-lg border p-4">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="min-w-0"><h3 className="font-semibold text-slate-900">{item.title}</h3><p className="mt-1 break-all text-sm text-slate-500">{item.original_filename}</p><p className="mt-1 text-xs text-slate-500">{item.content_type === "application/pdf" ? "PDF document" : "MP4 video"} · {sizeLabel(item.file_size)} · Uploaded {new Date(item.created_at).toLocaleString("en-IN")}</p></div>
          <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold">{item.status.replaceAll("_", " ")}</span>
        </div>
        {item.description && <p className="mt-3 text-sm text-slate-600">{item.description}</p>}
        <button type="button" onClick={() => void openPreview(item)} className="mt-3 rounded-lg border border-blue-200 px-3 py-2 text-sm font-medium text-blue-700">Preview / Download</button>
        {item.review_comment && <p className="mt-3 text-sm text-slate-600">Previous review: {item.review_comment}</p>}
        {item.status === "PENDING" && <div className="mt-4 space-y-3 border-t pt-4">
          <label className="block text-xs font-medium text-slate-600">Review comment (required for rejection or changes)</label>
          <textarea value={comments[item.id] ?? ""} onChange={(event) => setComments((prev) => ({ ...prev, [item.id]: event.target.value }))} rows={2} maxLength={2000} className="w-full rounded-lg border px-3 py-2 text-sm" placeholder="Enter feedback for faculty..." />
          <div className="flex flex-wrap gap-2">
            <button type="button" disabled={busyId !== null} onClick={() => void act(item, "approve")} className="rounded-lg bg-green-600 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">Approve</button>
            <button type="button" disabled={busyId !== null} onClick={() => void act(item, "request-changes")} className="rounded-lg bg-amber-500 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">Request Changes</button>
            <button type="button" disabled={busyId !== null} onClick={() => void act(item, "reject")} className="rounded-lg bg-red-600 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">Reject</button>
            {busyId === item.id && <span className="self-center text-xs text-slate-500">Saving review...</span>}
          </div>
        </div>}
      </article>)}
    </div>}
    {preview && <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
      <div className="flex max-h-[90vh] w-full max-w-4xl flex-col rounded-xl bg-white p-4">
        <div className="mb-3 flex items-center justify-between gap-3"><h3 className="truncate font-semibold">{preview.item.title}</h3><button type="button" onClick={() => { URL.revokeObjectURL(preview.url); setPreview(null); }} className="rounded-lg border px-3 py-2 text-sm">Close</button></div>
        {preview.item.content_type === "application/pdf" ? <iframe title={preview.item.title} src={preview.url} className="h-[70vh] w-full" /> : <video src={preview.url} controls className="max-h-[70vh] w-full bg-black" />}
      </div>
    </div>}
  </section>;
}
