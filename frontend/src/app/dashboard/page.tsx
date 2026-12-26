
"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";

import {
  getCurrentUser,
  logout,
} from "@/services/auth.service";

import type { User } from "@/types/auth";
import { getCourses, getFacultyDirectory, getFacultyCourses } from "@/services/admin-course.service";
import { getPendingFacultyProfiles } from "@/services/faculty-review.service";
import { getPendingBatches } from "@/services/admin-batch.service";
import type { AdminFacultyCourse } from "@/services/admin-course.service";

interface DashboardCourse extends AdminFacultyCourse {
  faculty_email: string;
}

export default function DashboardPage() {
  const router = useRouter();

  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [examCount, setExamCount] = useState(0);
  const [facultyCount, setFacultyCount] = useState(0);
  const [pendingFacultyCount, setPendingFacultyCount] = useState(0);
  const [pendingCourseCount, setPendingCourseCount] = useState(0);
  const [dashboardCourses, setDashboardCourses] = useState<DashboardCourse[]>([]);
  const [coursesLoading, setCoursesLoading] = useState(true);
  const [coursesError, setCoursesError] = useState("");

  useEffect(() => {
    let mounted = true;

    async function loadDashboard() {
      try {
        const currentUser = await getCurrentUser();

        if (mounted) setUser(currentUser);

        try {
          const [exams, facultyDirectory] = await Promise.all([
            getCourses(),
            getFacultyDirectory(),
          ]);
          const [pendingFaculty, pendingCourses] = await Promise.all([
            getPendingFacultyProfiles().catch(() => []),
            getPendingBatches().catch(() => []),
          ]);
          if (mounted) {
            setPendingFacultyCount(pendingFaculty.length);
            setPendingCourseCount(pendingCourses.length);
          }
          const facultyCourseGroups = await Promise.all(
            facultyDirectory.items.map(async (faculty) => ({
              faculty_email: faculty.faculty_email,
              courses: await getFacultyCourses(faculty.faculty_id).catch(() => []),
            }))
          );
          if (mounted) {
            setExamCount(exams.length);
            setFacultyCount(facultyDirectory.total_faculty);
            setDashboardCourses(
              facultyCourseGroups.flatMap((group) =>
                group.courses.map((course) => ({
                  ...course,
                  faculty_email: group.faculty_email,
                }))
              ).sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime())
            );
          }
        } catch (dashboardError) {
          if (mounted) setCoursesError(
            dashboardError instanceof Error ? dashboardError.message : "Unable to load dashboard course summary."
          );
        } finally {
          if (mounted) setCoursesLoading(false);
        }
      } catch {
        if (mounted) {
          router.replace("/");
        }
      } finally {
        if (mounted) {
          setLoading(false);
        }
      }
    }

    loadDashboard();

    return () => {
      mounted = false;
    };
  }, [router]);


  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <p className="text-slate-500">
          Loading dashboard...
        </p>
      </div>
    );
  }

  if (!user) {
    return null;
  }

  return (
    <main className="min-h-screen bg-slate-100">
      <section className="mx-auto max-w-[1600px] space-y-8 p-4 md:p-8">
        <div className="rounded-xl bg-white p-6 shadow-sm md:p-8">
          <h2 className="text-2xl font-bold text-slate-900">Welcome, Super Admin</h2>
          <p className="mt-2 text-sm text-slate-500">Here is the current overview of your Training Academy.</p>
        </div>

        <section className="space-y-5">
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <div className="rounded-xl border border-purple-100 bg-white p-5 shadow-sm">
              <p className="text-sm text-slate-500">Total Exams</p>
              <p className="mt-2 text-3xl font-bold text-slate-900">{coursesLoading ? "—" : examCount}</p>
              <Link href="/dashboard/courses" className="mt-2 inline-block text-sm font-semibold text-purple-700 hover:underline">Manage Exams</Link>
            </div>
            <div className="rounded-xl border border-blue-100 bg-white p-5 shadow-sm">
              <p className="text-sm text-slate-500">Total Courses</p>
              <p className="mt-2 text-3xl font-bold text-slate-900">{coursesLoading ? "—" : dashboardCourses.length}</p>
              <p className="mt-2 text-xs text-slate-500">Faculty-created courses across all Exams</p>
            </div>
            <div className="rounded-xl border border-green-100 bg-white p-5 shadow-sm">
              <p className="text-sm text-slate-500">Published Courses</p>
              <p className="mt-2 text-3xl font-bold text-slate-900">{coursesLoading ? "—" : dashboardCourses.filter((course) => course.status === "APPROVED").length}</p>
              <p className="mt-2 text-xs text-slate-500">Approved and available to students</p>
            </div>
            <div className="rounded-xl border border-indigo-100 bg-white p-5 shadow-sm">
              <p className="text-sm text-slate-500">Total Faculty</p>
              <p className="mt-2 text-3xl font-bold text-slate-900">{coursesLoading ? "—" : facultyCount}</p>
              <Link href="/dashboard/faculty" className="mt-2 inline-block text-sm font-semibold text-indigo-700 hover:underline">Manage Faculty</Link>
            </div>
          </div>

          <div className="overflow-hidden rounded-xl bg-white shadow-sm">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 px-5 py-4">
              <div>
                <h2 className="text-lg font-bold text-slate-900">Courses Overview</h2>
                <p className="mt-1 text-sm text-slate-500">Courses created by faculty and their parent Exam.</p>
              </div>
              <Link href="/dashboard/courses" className="text-sm font-semibold text-blue-600 hover:underline">Manage Exams</Link>
            </div>
            {coursesError && <p role="alert" className="m-5 rounded-lg bg-amber-50 p-3 text-sm text-amber-800">{coursesError}</p>}
            {coursesLoading ? (
              <p className="p-6 text-sm text-slate-500">Loading courses...</p>
            ) : dashboardCourses.length === 0 ? (
              <p className="p-6 text-sm text-slate-500">No faculty-created courses found yet.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full min-w-[760px] text-left text-sm">
                  <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                    <tr>
                      <th className="px-5 py-3">Course</th>
                      <th className="px-5 py-3">Exam</th>
                      <th className="px-5 py-3">Faculty</th>
                      <th className="px-5 py-3">Status</th>
                      <th className="px-5 py-3">Created</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {dashboardCourses.map((course) => (
                      <tr key={course.id}>
                        <td className="px-5 py-4 font-semibold text-slate-900">{course.name}</td>
                        <td className="px-5 py-4 text-slate-600">{course.exam_title}</td>
                        <td className="px-5 py-4 text-slate-600">{course.faculty_email}</td>
                        <td className="px-5 py-4"><span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs font-semibold text-slate-700">{course.status.replaceAll("_", " ")}</span></td>
                        <td className="px-5 py-4 text-slate-600">{new Date(course.created_at).toLocaleDateString("en-IN")}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </section>

        <section className="grid gap-4 md:grid-cols-2">
          <Link href="/reviewer/faculty" className="rounded-xl border border-amber-200 bg-white p-5 shadow-sm transition hover:border-amber-400">
            <p className="text-sm font-medium text-slate-500">Faculty profile reviews</p>
            <p className="mt-2 text-3xl font-bold text-slate-900">{coursesLoading ? "—" : pendingFacultyCount}</p>
            <p className="mt-2 text-sm text-amber-700">Open pending faculty reviews →</p>
          </Link>
          <Link href="/reviewer/batches" className="rounded-xl border border-purple-200 bg-white p-5 shadow-sm transition hover:border-purple-400">
            <p className="text-sm font-medium text-slate-500">Course approval reviews</p>
            <p className="mt-2 text-3xl font-bold text-slate-900">{coursesLoading ? "—" : pendingCourseCount}</p>
            <p className="mt-2 text-sm text-purple-700">Open pending course reviews →</p>
          </Link>
        </section>

        <div className="rounded-xl bg-white p-8 shadow-sm">
          <div className="mb-6">
            <h2 className="text-xl font-bold text-slate-900">
              Faculty Management
            </h2>

            <p className="mt-2 text-sm text-slate-500">
              Review faculty applications and manage faculty accounts.
            </p>
          </div>

          <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-2">

            <div className="mb-6 rounded-xl border border-purple-200 bg-purple-50 p-6">

              <h3 className="text-lg font-semibold text-slate-900">
                Exam Management
              </h3>

              <p className="mt-2 text-sm text-slate-600">
                Create courses, manage course details, and publish
                courses for students.
              </p>

              <Link
                href="/dashboard/courses"
                className="mt-5 inline-block rounded-lg bg-purple-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-purple-700"
              >
                Manage Exams
              </Link>
            </div>


            <div className="mb-6 rounded-xl border border-indigo-200 bg-indigo-50 p-6">
              <h3 className="text-lg font-semibold text-slate-900">
                Faculty Directory
              </h3>
              <p className="mt-2 text-sm text-slate-600">
                View faculty profiles, inspect Courses they created, and deactivate faculty accounts.
              </p>
              <Link
                href="/dashboard/faculty"
                className="mt-5 inline-block rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-indigo-700"
              >
                Manage Faculty
              </Link>
            </div>

          </div>

          <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">

            <div className="rounded-xl border border-blue-200 bg-blue-50 p-6">
              <h3 className="text-lg font-semibold text-slate-900">
                Reviewer Dashboard
              </h3>

              <p className="mt-2 text-sm text-slate-600">
                Access the separate faculty reviewer dashboard.
              </p>

              <Link
                href="/reviewer/dashboard"
                className="mt-5 inline-block rounded-lg bg-blue-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-blue-700"
              >
                Open Reviewer Dashboard
              </Link>
            </div>


            <div className="rounded-xl border border-amber-200 bg-amber-50 p-6">
              <h3 className="text-lg font-semibold text-slate-900">
                Faculty Review
              </h3>

              <p className="mt-2 text-sm text-slate-600">
                View submitted faculty profiles and approve
                or reject applications.
              </p>

              <Link
                href="/reviewer/faculty"
                className="mt-5 inline-block rounded-lg bg-amber-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-amber-700"
              >
                Open Faculty Reviews
              </Link>
            </div>

           
            <div className="rounded-xl border border-purple-200 bg-purple-50 p-6">
              <h3 className="text-lg font-semibold text-slate-900">
                Course Reviews
              </h3>

              <p className="mt-2 text-sm text-slate-600">
                Review courses submitted by faculty and approve,
                reject, or request changes.
              </p>

              <Link
                href="/reviewer/batches"
                className="mt-5 inline-block rounded-lg bg-purple-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-purple-700"
              >
                Open Course Reviews
              </Link>
            </div>

          </div>
        </div>
      </section>
    </main>
  );
}
