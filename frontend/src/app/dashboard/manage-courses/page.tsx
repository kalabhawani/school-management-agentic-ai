"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { getCourses, getFacultyDirectory, getFacultyCourses } from "@/services/admin-course.service";
import { getCurrentUser } from "@/services/auth.service";
import type { Course } from "@/types/course";
import type { FacultyDirectoryResponse, AdminFacultyCourse } from "@/services/admin-course.service";

interface RowCourse extends AdminFacultyCourse { faculty_email: string; }

export default function ManageCoursesPage() {
  const router = useRouter();
  const [exams, setExams] = useState<Course[]>([]);
  const [courses, setCourses] = useState<RowCourse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        await getCurrentUser();
        const [examList, directory] = await Promise.all([getCourses(), getFacultyDirectory()]);
        const groups = await Promise.all(directory.items.map(async (faculty) => ({
          faculty_email: faculty.faculty_email,
          courses: await getFacultyCourses(faculty.faculty_id).catch(() => []),
        })));
        if (active) {
          setExams(examList);
          setCourses(groups.flatMap((group) => group.courses.map((course) => ({ ...course, faculty_email: group.faculty_email }))));
        }
      } catch (err) {
        if (active) {
          setError(err instanceof Error ? err.message : "Unable to load courses.");
          router.replace("/");
        }
      } finally {
        if (active) setLoading(false);
      }
    }
    void load();
    return () => { active = false; };
  }, [router]);

  if (loading) return <div className="p-8 text-sm text-slate-500">Loading course directory...</div>;

  return (
    <section className="mx-auto max-w-[1600px] space-y-6 p-4 md:p-8">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Manage Courses</h1>
          <p className="mt-1 text-sm text-slate-500">All faculty-created Courses grouped against their parent Exams.</p>
        </div>
        <Link href="/dashboard/courses" className="rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-700">Manage Exams</Link>
      </div>
      {error && <p role="alert" className="rounded-lg bg-red-50 p-4 text-sm text-red-700">{error}</p>}
      <div className="grid gap-4 sm:grid-cols-3">
        {[["Exams", exams.length], ["Courses", courses.length], ["Pending approval", courses.filter((course) => course.status === "PENDING").length]].map(([label, value]) => (
          <div key={label} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <p className="text-sm text-slate-500">{label}</p><p className="mt-2 text-3xl font-bold text-slate-900">{value}</p>
          </div>
        ))}
      </div>
      <div className="space-y-4">
        {exams.map((exam) => {
          const examCourses = courses.filter((course) => course.exam_id === exam.id);
          return (
            <section key={exam.id} className="overflow-hidden rounded-xl bg-white shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 px-5 py-4">
                <div><h2 className="font-semibold text-slate-900">{exam.title}</h2><p className="mt-1 text-xs text-slate-500">{examCourses.length} Courses · {exam.status === "PUBLISHED" ? "Published" : "Draft"}</p></div>
                <Link href="/dashboard/courses" className="text-sm font-semibold text-blue-600 hover:underline">Edit Exam</Link>
              </div>
              {examCourses.length === 0 ? <p className="p-5 text-sm text-slate-500">No faculty Courses assigned to this Exam yet.</p> : (
                <div className="overflow-x-auto"><table className="w-full min-w-[650px] text-left text-sm">
                  <thead className="bg-slate-50 text-xs uppercase text-slate-500"><tr><th className="px-5 py-3">Course</th><th className="px-5 py-3">Faculty</th><th className="px-5 py-3">Materials</th><th className="px-5 py-3">Status</th></tr></thead>
                  <tbody className="divide-y divide-slate-100">{examCourses.map((course) => <tr key={course.id}><td className="px-5 py-4 font-semibold text-slate-900">{course.name}</td><td className="px-5 py-4 text-slate-600">{course.faculty_email}</td><td className="px-5 py-4 text-slate-600">{course.materials_count}</td><td className="px-5 py-4"><span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs font-semibold text-slate-700">{course.status.replaceAll("_", " ")}</span></td></tr>)}</tbody>
                </table></div>
              )}
            </section>
          );
        })}
      </div>
    </section>
  );
}
