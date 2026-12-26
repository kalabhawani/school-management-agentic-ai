"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { apiRequest } from "@/lib/api";
import type {
  AdminFacultyCourse,
  FacultyDirectoryItem,
  FacultyDirectoryResponse,
} from "@/types/faculty-account";

export default function AdminFacultyDetailsPage() {
  const params = useParams<{ facultyId: string }>();
  const router = useRouter();
  const facultyId = params.facultyId;
  const [faculty, setFaculty] = useState<FacultyDirectoryItem | null>(null);
  const [courses, setCourses] = useState<AdminFacultyCourse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    const [directory, courseRows] = await Promise.all([
      apiRequest<FacultyDirectoryResponse>("/api/admin/faculty/directory"),
      apiRequest<AdminFacultyCourse[]>(`/api/admin/faculty/${facultyId}/courses`),
    ]);
    setFaculty(directory.items.find((item) => item.faculty_id === facultyId) ?? null);
    setCourses(courseRows);
  }, [facultyId]);

  useEffect(() => {
    let active = true;
    async function initialize() {
      try {
        const [directory, courseRows] = await Promise.all([
          apiRequest<FacultyDirectoryResponse>("/api/admin/faculty/directory"),
          apiRequest<AdminFacultyCourse[]>(`/api/admin/faculty/${facultyId}/courses`),
        ]);
        if (!active) return;
        setFaculty(directory.items.find((item) => item.faculty_id === facultyId) ?? null);
        setCourses(courseRows);
      } catch (err) {
        if (active) {
          setError(err instanceof Error ? err.message : "Unable to load faculty details.");
          if (err instanceof Error && err.message.toLowerCase().includes("authentication")) router.replace("/");
        }
      } finally {
        if (active) setLoading(false);
      }
    }
    void initialize();
    return () => { active = false; };
  }, [facultyId, router]);

  if (loading) return <main className="flex min-h-screen items-center justify-center text-slate-500">Loading faculty details...</main>;

  return (
    <main className="min-h-screen bg-slate-100 px-4 py-8 md:px-8">
      <div className="mx-auto max-w-6xl space-y-6">
        <div>
          <Link href="/dashboard/faculty" className="text-sm font-medium text-blue-600 hover:underline">← Faculty directory</Link>
          <h1 className="mt-3 text-2xl font-bold text-slate-900">Faculty details</h1>
        </div>

        {error && <div role="alert" className="rounded-lg bg-red-50 p-4 text-sm text-red-700">{error}</div>}

        {faculty && (
          <section className="rounded-xl bg-white p-6 shadow-sm">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <h2 className="text-xl font-bold text-slate-900">{faculty.profile?.full_name || "Faculty profile not submitted"}</h2>
                <p className="mt-1 text-sm text-slate-500">{faculty.faculty_email}</p>
                <p className="mt-2 text-sm text-slate-600">Account: {faculty.account_is_active ? "Active" : "Deactivated"}</p>
              </div>
              <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold text-slate-700">{faculty.profile_status.replaceAll("_", " ")}</span>
            </div>

            {faculty.profile && (
              <dl className="mt-6 grid gap-4 border-t border-slate-100 pt-5 sm:grid-cols-2 lg:grid-cols-3">
                {[
                  ["Phone", faculty.profile.phone],
                  ["Qualification", faculty.profile.qualification],
                  ["Experience", faculty.profile.experience],
                  ["Specialization", faculty.profile.specialization],
                  ["Review comment", faculty.profile.review_comment],
                  ["Rejection reason", faculty.profile.rejection_reason],
                ].map(([label, value]) => (
                  <div key={label}>
                    <dt className="text-xs font-medium uppercase text-slate-400">{label}</dt>
                    <dd className="mt-1 text-sm text-slate-800">{value || "—"}</dd>
                  </div>
                ))}
                <div className="sm:col-span-2 lg:col-span-3">
                  <dt className="text-xs font-medium uppercase text-slate-400">Bio</dt>
                  <dd className="mt-1 whitespace-pre-wrap text-sm text-slate-800">{faculty.profile.bio || "—"}</dd>
                </div>
              </dl>
            )}
          </section>
        )}

        <section className="overflow-hidden rounded-xl bg-white shadow-sm">
          <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
            <div>
              <h2 className="font-semibold text-slate-900">Courses created by this faculty</h2>
              <p className="mt-1 text-xs text-slate-500">{courses.length} Course(s)</p>
            </div>
          </div>
          {courses.length === 0 ? (
            <p className="p-8 text-center text-sm text-slate-500">This faculty member has not created any Courses yet.</p>
          ) : (
            <div className="divide-y divide-slate-100">
              {courses.map((course) => (
                <article key={course.id} className="p-5">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <h3 className="font-semibold text-slate-900">{course.name}</h3>
                      <p className="mt-1 text-sm text-blue-700">Exam: {course.exam_title}</p>
                    </div>
                    <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold text-slate-700">{course.status.replaceAll("_", " ")}</span>
                  </div>
                  <p className="mt-3 whitespace-pre-wrap text-sm text-slate-600">{course.description}</p>
                  <div className="mt-4 grid gap-3 text-sm text-slate-600 sm:grid-cols-2 lg:grid-cols-4">
                    <p><span className="font-semibold text-slate-800">Price:</span> ₹{Number(course.price).toLocaleString("en-IN")}</p>
                    <p><span className="font-semibold text-slate-800">Duration:</span> {course.duration}</p>
                    <p><span className="font-semibold text-slate-800">Materials:</span> {course.materials_count}</p>
                    <p><span className="font-semibold text-slate-800">Created:</span> {new Date(course.created_at).toLocaleDateString()}</p>
                  </div>
                  <p className="mt-2 text-xs text-slate-500">Schedule: {course.schedule}</p>
                </article>
              ))}
            </div>
          )}
        </section>
      </div>
    </main>
  );
}
