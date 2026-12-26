"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { getCourses, getFacultyDirectory, getFacultyCourses } from "@/services/admin-course.service";
import type { Course } from "@/types/course";
import type { FacultyDirectoryResponse, AdminFacultyCourse } from "@/services/admin-course.service";

interface DashboardCourse extends AdminFacultyCourse { faculty_email: string; }

export default function DashboardPage() {
  const [exams, setExams] = useState<Course[]>([]);
  const [faculty, setFaculty] = useState<FacultyDirectoryResponse | null>(null);
  const [courses, setCourses] = useState<DashboardCourse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    async function loadDashboard() {
      try {
        const [examList, directory] = await Promise.all([getCourses(), getFacultyDirectory()]);
        const groups = await Promise.all(directory.items.map(async (member) => ({
          faculty_email: member.faculty_email,
          courses: await getFacultyCourses(member.faculty_id).catch(() => []),
        })));
        if (!active) return;
        setExams(examList);
        setFaculty(directory);
        setCourses(groups.flatMap((group) => group.courses.map((course) => ({
          ...course, faculty_email: group.faculty_email,
        }))).sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime()));
      } catch (err) {
        if (active) setError(err instanceof Error ? err.message : "Unable to load the admin dashboard.");
      } finally {
        if (active) setLoading(false);
      }
    }
    void loadDashboard();
    return () => { active = false; };
  }, []);

  const pendingCourses = courses.filter((course) => course.status === "PENDING");
  const publishedCourses = courses.filter((course) => course.status === "APPROVED");

  if (loading) return <div className="flex min-h-[60vh] items-center justify-center text-sm text-slate-500">Loading dashboard...</div>;

  return (
    <section className="mx-auto max-w-[1600px] space-y-6 p-4 md:p-8">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Dashboard Overview</h1>
        <p className="mt-1 text-sm text-slate-500">A central view of faculty, Exams, Courses and approval activity.</p>
      </div>
      {error && <p role="alert" className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">{error}</p>}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {[
          { label: "Total Faculty", value: faculty?.total_faculty ?? 0, href: "/dashboard/faculty", action: "Manage Faculty" },
          { label: "Total Exams", value: exams.length, href: "/dashboard/courses", action: "Manage Exams" },
          { label: "Total Courses", value: courses.length, href: "/dashboard/manage-courses", action: "View Courses" },
          { label: "Published Courses", value: publishedCourses.length, href: "/dashboard/manage-courses", action: "View published" },
        ].map((item) => (
          <div key={item.label} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <p className="text-sm text-slate-500">{item.label}</p>
            <p className="mt-2 text-3xl font-bold text-slate-900">{item.value}</p>
            <Link href={item.href} className="mt-3 inline-block text-sm font-semibold text-blue-700 hover:underline">{item.action} →</Link>
          </div>
        ))}
      </div>

      <section className="grid gap-4 lg:grid-cols-2">
        <div className="rounded-xl border border-amber-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between gap-3">
            <div><h2 className="font-semibold text-slate-900">Faculty profile reviews</h2><p className="mt-1 text-sm text-slate-500">Faculty profiles waiting for review.</p></div>
            <span className="rounded-lg bg-amber-50 px-3 py-2 text-xl font-bold text-amber-800">{faculty?.pending ?? 0}</span>
          </div>
          <Link href="/reviewer/faculty" className="mt-4 inline-block text-sm font-semibold text-amber-800 hover:underline">Open faculty reviews →</Link>
          <p className="mt-2 text-xs text-slate-400">Review actions use the separate Reviewer sign-in.</p>
        </div>
        <div className="rounded-xl border border-purple-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between gap-3">
            <div><h2 className="font-semibold text-slate-900">Course approval reviews</h2><p className="mt-1 text-sm text-slate-500">Faculty Courses awaiting approval.</p></div>
            <span className="rounded-lg bg-purple-50 px-3 py-2 text-xl font-bold text-purple-800">{pendingCourses.length}</span>
          </div>
          <Link href="/reviewer/batches" className="mt-4 inline-block text-sm font-semibold text-purple-800 hover:underline">Open course reviews →</Link>
          <p className="mt-2 text-xs text-slate-400">Review actions use the separate Reviewer sign-in.</p>
        </div>
      </section>

      <section className="overflow-hidden rounded-xl bg-white shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 px-5 py-4">
          <div><h2 className="font-semibold text-slate-900">Faculty Directory</h2><p className="mt-1 text-sm text-slate-500">Recently created faculty accounts and profile status.</p></div>
          <Link href="/dashboard/faculty" className="text-sm font-semibold text-blue-700 hover:underline">View all faculty →</Link>
        </div>
        {!faculty?.items.length ? <p className="p-6 text-sm text-slate-500">No faculty accounts found.</p> : (
          <div className="overflow-x-auto"><table className="w-full min-w-[620px] text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500"><tr><th className="px-5 py-3">Faculty</th><th className="px-5 py-3">Profile status</th><th className="px-5 py-3">Account</th><th className="px-5 py-3">Created</th></tr></thead>
            <tbody className="divide-y divide-slate-100">{faculty.items.slice(0, 6).map((member) => (
              <tr key={member.faculty_id}>
                <td className="px-5 py-4"><p className="font-semibold text-slate-900">{member.profile?.full_name || member.faculty_email}</p><p className="mt-1 text-xs text-slate-500">{member.faculty_email}</p></td>
                <td className="px-5 py-4 text-slate-600">{member.profile_status.replaceAll("_", " ")}</td>
                <td className="px-5 py-4"><span className={member.account_is_active ? "text-green-700" : "text-red-700"}>{member.account_is_active ? "Active" : "Deactivated"}</span></td>
                <td className="px-5 py-4 text-slate-600">{new Date(member.account_created_at).toLocaleDateString("en-IN")}</td>
              </tr>
            ))}</tbody>
          </table></div>
        )}
      </section>

      <section className="overflow-hidden rounded-xl bg-white shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 px-5 py-4">
          <div><h2 className="font-semibold text-slate-900">Exam Directory</h2><p className="mt-1 text-sm text-slate-500">Exam catalogue and publication status.</p></div>
          <Link href="/dashboard/courses" className="text-sm font-semibold text-blue-700 hover:underline">Manage Exams →</Link>
        </div>
        {!exams.length ? <p className="p-6 text-sm text-slate-500">No Exams created yet.</p> : (
          <div className="overflow-x-auto"><table className="w-full min-w-[560px] text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500"><tr><th className="px-5 py-3">Exam</th><th className="px-5 py-3">Category</th><th className="px-5 py-3">Status</th><th className="px-5 py-3">Created</th></tr></thead>
            <tbody className="divide-y divide-slate-100">{exams.slice(0, 8).map((exam) => (
              <tr key={exam.id}><td className="px-5 py-4 font-semibold text-slate-900">{exam.title}</td><td className="px-5 py-4 text-slate-600">{exam.category}</td><td className="px-5 py-4 text-slate-600">{exam.status}</td><td className="px-5 py-4 text-slate-600">{new Date(exam.created_at).toLocaleDateString("en-IN")}</td></tr>
            ))}</tbody>
          </table></div>
        )}
      </section>

      <section className="overflow-hidden rounded-xl bg-white shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 px-5 py-4">
          <div><h2 className="font-semibold text-slate-900">Recently Created Courses</h2><p className="mt-1 text-sm text-slate-500">Faculty-created Courses with their parent Exam.</p></div>
          <Link href="/dashboard/manage-courses" className="text-sm font-semibold text-blue-700 hover:underline">View all Courses →</Link>
        </div>
        {!courses.length ? <p className="p-6 text-sm text-slate-500">No Courses found.</p> : (
          <div className="overflow-x-auto"><table className="w-full min-w-[680px] text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500"><tr><th className="px-5 py-3">Course</th><th className="px-5 py-3">Exam</th><th className="px-5 py-3">Faculty</th><th className="px-5 py-3">Status</th><th className="px-5 py-3">Materials</th></tr></thead>
            <tbody className="divide-y divide-slate-100">{courses.slice(0, 8).map((course) => (
              <tr key={course.id}><td className="px-5 py-4 font-semibold text-slate-900">{course.name}</td><td className="px-5 py-4 text-slate-600">{course.exam_title}</td><td className="px-5 py-4 text-slate-600">{course.faculty_email}</td><td className="px-5 py-4 text-slate-600">{course.status.replaceAll("_", " ")}</td><td className="px-5 py-4 text-slate-600">{course.materials_count}</td></tr>
            ))}</tbody>
          </table></div>
        )}
      </section>
    </section>
  );
}
