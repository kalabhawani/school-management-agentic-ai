"use client";

import { useCallback, useEffect, useState } from "react";
import {
  COURSE_MATERIAL_LIMITS,
  getCourseMaterialType,
  getCourseMaterials,
  uploadCourseMaterial,
  type CourseMaterial,
} from "@/services/faculty-material.service";

type SelectedMaterial = { id: string; file: File; title: string; description: string; error: string };

function formatSize(bytes: number) {
  return bytes < 1024 * 1024
    ? `${(bytes / 1024).toFixed(0)} KB`
    : `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function statusClass(status: CourseMaterial["status"]) {
  switch (status) {
    case "APPROVED": return "bg-green-100 text-green-800";
    case "REJECTED": return "bg-red-100 text-red-800";
    case "CHANGES_REQUESTED": return "bg-orange-100 text-orange-800";
    default: return "bg-amber-100 text-amber-800";
  }
}

export default function FacultyCourseMaterials({ batchId }: { batchId: string }) {
  const [materials, setMaterials] = useState<CourseMaterial[]>([]);
  const [selected, setSelected] = useState<SelectedMaterial[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const refresh = useCallback(async () => {
    const rows = await getCourseMaterials(batchId);
    setMaterials(rows);
  }, [batchId]);

  useEffect(() => {
    let active = true;
    getCourseMaterials(batchId).then((rows) => {
      if (active) setMaterials(rows);
    }).catch((err: unknown) => {
      if (active) setError(err instanceof Error ? err.message : "Unable to load materials.");
    }).finally(() => {
      if (active) setLoading(false);
    });
    return () => { active = false; };
  }, [batchId]);

  function addFiles(fileList: FileList | null) {
    if (!fileList) return;
    setError("");
    setSuccess("");
    const additions: SelectedMaterial[] = Array.from(fileList).map((file) => {
      const kind = getCourseMaterialType(file);
      let issue = "";
      if (!kind) issue = "Only PDF and MP4 files are accepted.";
      else if (file.size > (kind === "pdf" ? COURSE_MATERIAL_LIMITS.pdfBytes : COURSE_MATERIAL_LIMITS.videoBytes)) {
        issue = kind === "pdf" ? "PDF must be 10 MB or smaller." : "MP4 must be 200 MB or smaller.";
      }
      return { id: `${file.name}-${file.size}-${Math.random()}`, file, title: file.name.replace(/\\.[^.]+$/, ""), description: "", error: issue };
    });
    setSelected((previous) => [...previous, ...additions]);
  }

  function updateItem(id: string, patch: Partial<SelectedMaterial>) {
    setSelected((previous) => previous.map((item) => item.id === id ? { ...item, ...patch } : item));
  }

  async function handleUpload() {
    setError("");
    setSuccess("");
    const valid = selected.filter((item) => !item.error);
    if (!valid.length) {
      setError("Choose at least one valid PDF or MP4 file.");
      return;
    }
    const currentPdf = materials.filter((m) => m.content_type === "application/pdf").length;
    const currentVideo = materials.filter((m) => m.content_type === "video/mp4").length;
    const newPdf = valid.filter((item) => getCourseMaterialType(item.file) === "pdf").length;
    const newVideo = valid.filter((item) => getCourseMaterialType(item.file) === "video").length;
    if (currentPdf + newPdf > COURSE_MATERIAL_LIMITS.pdfCount || currentVideo + newVideo > COURSE_MATERIAL_LIMITS.videoCount || currentPdf + currentVideo + valid.length > COURSE_MATERIAL_LIMITS.totalCount) {
      setError("Upload limits are 5 PDFs and 5 videos per faculty member across all assigned courses. Remove selected files or check your other courses; the server enforces your overall quota.");
      return;
    }

    setUploading(true);
    let uploaded = 0;
    const failures: string[] = [];
    for (const item of valid) {
      setProgress(`Uploading ${uploaded + 1} of ${valid.length}: ${item.file.name}`);
      try {
        await uploadCourseMaterial(batchId, item);
        uploaded += 1;
      } catch (err) {
        failures.push(`${item.file.name}: ${err instanceof Error ? err.message : "Upload failed"}`);
      }
    }
    try { await refresh(); } catch { /* preserve upload result */ }
    setSelected((previous) => previous.filter((item) => failures.some((failure) => failure.startsWith(`${item.file.name}:`)) || item.error));
    setSuccess(uploaded ? `${uploaded} material(s) uploaded and sent for admin approval.` : "");
    setError(failures.join(" | "));
    setProgress("");
    setUploading(false);
  }

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h3 className="text-lg font-bold text-slate-900">Learning Materials</h3>
          <p className="mt-1 text-sm text-slate-500">Upload PDFs and MP4 lessons for this course. Materials are visible to students only after admin approval.</p>
        </div>
        <button type="button" onClick={() => void refresh().catch((err: unknown) => setError(err instanceof Error ? err.message : "Refresh failed."))} className="rounded-lg border px-3 py-2 text-sm">Refresh</button>
      </div>

      <div className="mt-4 rounded-lg bg-blue-50 p-3 text-sm text-blue-900">
        Faculty upload limits: PDF up to 10 MB each (5 total) and MP4 up to 200 MB each (5 total), shared across all assigned courses. Ask an administrator to remove old demo files when you need space.
      </div>

      <label className="mt-4 flex cursor-pointer flex-col items-center rounded-lg border-2 border-dashed border-slate-300 px-4 py-7 text-center hover:border-blue-400">
        <span className="font-semibold text-slate-800">Select multiple PDF or MP4 files</span>
        <span className="mt-1 text-xs text-slate-500">You can select several files at once</span>
        <input type="file" accept=".pdf,application/pdf,.mp4,video/mp4" multiple disabled={uploading} onChange={(event) => { addFiles(event.target.files); event.currentTarget.value = ""; }} className="mt-3 block max-w-full text-sm" />
      </label>

      {selected.length > 0 && <div className="mt-4 space-y-3">
        <h4 className="font-semibold text-slate-800">Selected files ({selected.length})</h4>
        {selected.map((item) => <div key={item.id} className="rounded-lg border border-slate-200 p-3">
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0"><p className="break-all text-sm font-medium">{item.file.name}</p><p className="text-xs text-slate-500">{formatSize(item.file.size)} · {getCourseMaterialType(item.file)?.toUpperCase() ?? "Unsupported"}</p></div>
            <button type="button" disabled={uploading} onClick={() => setSelected((prev) => prev.filter((entry) => entry.id !== item.id))} className="text-sm text-red-600">Remove</button>
          </div>
          <label className="mt-3 block text-xs font-medium text-slate-600">Material title</label>
          <input value={item.title} disabled={uploading} onChange={(event) => updateItem(item.id, { title: event.target.value })} maxLength={200} className="mt-1 w-full rounded-md border px-3 py-2 text-sm" />
          <label className="mt-2 block text-xs font-medium text-slate-600">Description (optional)</label>
          <input value={item.description} disabled={uploading} onChange={(event) => updateItem(item.id, { description: event.target.value })} maxLength={2000} className="mt-1 w-full rounded-md border px-3 py-2 text-sm" />
          {item.error && <p className="mt-2 text-xs text-red-600">{item.error}</p>}
        </div>)}
        <button type="button" onClick={() => void handleUpload()} disabled={uploading || !selected.some((item) => !item.error)} className="rounded-lg bg-blue-600 px-5 py-3 text-sm font-semibold text-white disabled:opacity-50">{uploading ? "Uploading..." : "Upload selected materials"}</button>
        {progress && <p role="status" className="text-sm text-blue-700">{progress}</p>}
      </div>}

      {error && <p role="alert" className="mt-3 rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</p>}
      {success && <p role="status" className="mt-3 rounded-lg bg-green-50 p-3 text-sm text-green-700">{success}</p>}

      <div className="mt-6 border-t pt-5">
        <h4 className="font-semibold text-slate-900">Uploaded materials</h4>
        {loading ? <p className="mt-3 text-sm text-slate-500">Loading materials...</p> : materials.length === 0 ? <p className="mt-3 text-sm text-slate-500">No materials uploaded yet.</p> : <div className="mt-3 space-y-2">
          {materials.map((material) => <div key={material.id} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border p-3">
            <div className="min-w-0"><p className="font-medium text-slate-800">{material.title}</p><p className="text-xs text-slate-500">{material.original_filename} · {formatSize(material.file_size)} · {material.content_type === "application/pdf" ? "PDF" : "MP4"}</p>{material.review_comment && <p className="mt-1 text-xs text-slate-600">Admin: {material.review_comment}</p>}</div>
            <span className={`rounded-full px-3 py-1 text-xs font-semibold ${statusClass(material.status)}`}>{material.status.replaceAll("_", " ")}</span>
          </div>)}
        </div>}
      </div>
    </section>
  );
}
