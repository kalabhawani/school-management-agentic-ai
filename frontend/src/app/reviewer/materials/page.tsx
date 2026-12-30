"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import Image from "next/image";
import { useRouter } from "next/navigation";
import { reviewerApiFileRequest, reviewerApiRequest } from "@/lib/api";
import { getCurrentReviewer, reviewerLogout } from "@/services/reviewer-auth.service";
import type { ReviewerUser } from "@/types/reviewer";
import type { BatchMaterial } from "@/types/admin-batch";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

function formatSize(bytes: number): string {
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export default function ReviewerMaterialsPage() {
  const router = useRouter();
  const [reviewer, setReviewer] = useState<ReviewerUser | null>(null);
  const [materials, setMaterials] = useState<BatchMaterial[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [busyId, setBusyId] = useState<string | null>(null);
  const [preview, setPreview] = useState<{ item: BatchMaterial; url: string } | null>(null);

  const loadMaterials = useCallback(async () => {
    setError("");
    const rows = await reviewerApiRequest<BatchMaterial[]>("/api/admin/course-materials");
    setMaterials(rows);
  }, []);

  useEffect(() => {
    let active = true;
    async function init() {
      try {
        const current = await getCurrentReviewer();
        const rows = await reviewerApiRequest<BatchMaterial[]>("/api/admin/course-materials");
        if (active) {
          setReviewer(current);
          setMaterials(rows);
        }
      } catch {
        if (active) router.replace("/reviewer/login");
      } finally {
        if (active) setLoading(false);
      }
    }
    void init();
    return () => { active = false; };
  }, [router]);

  useEffect(() => () => {
    if (preview) URL.revokeObjectURL(preview.url);
  }, [preview]);

  async function openPreview(item: BatchMaterial) {
    setBusyId(item.id);
    setError("");
    try {
      const blob = await reviewerApiFileRequest(
        `${API_BASE}/api/admin/course-materials/${encodeURIComponent(item.id)}/content`.replace(API_BASE, "")
      );
      const url = URL.createObjectURL(blob);
      setPreview((previous) => {
        if (previous) URL.revokeObjectURL(previous.url);
        return { item, url };
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to preview file.");
    } finally {
      setBusyId(null);
    }
  }

  async function deleteMaterial(item: BatchMaterial) {
    if (!window.confirm(`Permanently delete "${item.original_filename}"? The stored file will be removed and this faculty member's upload slot will be freed.`)) return;
    setBusyId(item.id);
    setError("");
    try {
      await reviewerApiRequest<void>(`/api/admin/course-materials/${encodeURIComponent(item.id)}`, { method: "DELETE" });
      setMaterials((current) => current.filter((row) => row.id !== item.id));
      if (preview?.item.id === item.id) {
        URL.revokeObjectURL(preview.url);
        setPreview(null);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to delete file.");
    } finally {
      setBusyId(null);
    }
  }

  async function logout() {
    await reviewerLogout();
    router.replace("/reviewer/login");
  }

  if (loading) return <main className="flex min-h-screen items-center justify-center text-slate-500">Loading materials...</main>;
  if (!reviewer) return null;

  return (
    <main className="min-h-screen bg-slate-100">
      <header className="flex flex-wrap items-center justify-between gap-3 bg-white px-6 py-4 shadow-sm">
        <div><Image src="/brand/logo.webp" alt="Luv" width={128} height={56} priority className="h-12 w-32 object-contain object-left" /><p className="text-sm text-slate-500">Storage management · {reviewer.email}</p></div>
        <nav className="flex flex-wrap gap-2">
          <Link href="/reviewer/dashboard" className="rounded-lg border px-3 py-2 text-sm">Reviewer Dashboard</Link>
          <Link href="/reviewer/batches" className="rounded-lg border px-3 py-2 text-sm">Course Reviews</Link>
          <button onClick={() => void logout()} className="rounded-lg bg-red-600 px-3 py-2 text-sm text-white">Logout</button>
        </nav>
      </header>
      <section className="mx-auto max-w-7xl space-y-5 p-4 md:p-8">
        <div><h2 className="text-2xl font-bold text-slate-900">Uploaded PDFs and Videos</h2><p className="mt-1 text-sm text-slate-600">Review storage usage and permanently remove demo files when a client demo is finished.</p></div>
        {error && <p role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</p>}
        <div className="rounded-xl bg-white p-5 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-3"><div><p className="font-semibold text-slate-900">{materials.length} stored files</p><p className="mt-1 text-xs text-slate-500">Each faculty account can store up to 5 PDFs and 5 videos. Deleting a file permanently frees its slot.</p></div><button onClick={() => void loadMaterials().catch((err) => setError(err instanceof Error ? err.message : "Unable to refresh."))} className="rounded-lg border px-3 py-2 text-sm">Refresh list</button></div>
          {materials.length === 0 ? <p className="py-8 text-center text-sm text-slate-500">No uploaded materials found.</p> : (
            <div className="mt-4 space-y-3">
              {materials.map((item) => <article key={item.id} className="flex flex-col gap-3 rounded-lg border border-slate-200 p-4 md:flex-row md:items-center md:justify-between">
                <div className="min-w-0"><p className="break-words font-semibold text-slate-900">{item.title}</p><p className="break-all text-sm text-slate-600">{item.original_filename}</p><p className="mt-1 text-xs text-slate-500">{item.content_type === "application/pdf" ? "PDF" : "MP4 video"} · {formatSize(item.file_size)} · {item.status.replaceAll("_", " ")} · Faculty: {item.faculty_email || item.faculty_id} · Exam: {item.exam_title || "—"} · Course: {item.course_name || "Legacy / unassigned"}</p></div>
                <div className="flex shrink-0 gap-2"><button disabled={busyId !== null} onClick={() => void openPreview(item)} className="rounded-lg border border-blue-200 px-3 py-2 text-sm text-blue-700 disabled:opacity-50">{busyId === item.id ? "Working..." : "Preview"}</button><button disabled={busyId !== null} onClick={() => void deleteMaterial(item)} className="rounded-lg border border-red-200 px-3 py-2 text-sm text-red-700 disabled:opacity-50">Delete permanently</button></div>
              </article>)}
            </div>
          )}
        </div>
      </section>
      {preview && <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4"><div className="flex max-h-[92vh] w-full max-w-5xl flex-col rounded-xl bg-white p-4"><div className="mb-3 flex items-center justify-between gap-3"><h3 className="truncate font-semibold">{preview.item.title}</h3><button onClick={() => { URL.revokeObjectURL(preview.url); setPreview(null); }} className="rounded-lg border px-3 py-2 text-sm">Close</button></div>{preview.item.content_type === "application/pdf" ? <iframe title={preview.item.title} src={preview.url} className="h-[78vh] w-full" /> : <video src={preview.url} controls playsInline className="max-h-[78vh] w-full bg-black" />}</div></div>}
    </main>
  );
}
