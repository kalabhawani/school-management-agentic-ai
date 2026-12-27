
"use client";

import { useEffect, useState } from "react";
import Link from "next/link";

import { getMyAssignedCourses } from "@/services/faculty-course.service";
import { getFacultyBatches } from "@/services/faculty-batch.service";
import { getFacultyProfile } from "@/services/faculty-profile.service";
import { useRouter } from "next/navigation";
import type { Course } from "@/types/course";
import type {
  CourseBatch,
  CourseBatchStatus,
} from "@/types/course-batch";

const statusLabels: Record<CourseBatchStatus, string> = {
  DRAFT: "Draft",
  PENDING: "Pending Approval",
  APPROVED: "Approved",
  REJECTED: "Rejected",
  CHANGES_REQUESTED: "Changes Requested",
};

export default function FacultyDashboardPage() {
  const router = useRouter();
  const [courses, setCourses] = useState<Course[]>([]);
  const [batches, setBatches] = useState<CourseBatch[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [facultyName, setFacultyName] = useState("");

  useEffect(() => {
    let active = true;

    async function loadDashboard() {
      try {
        const profile = await getFacultyProfile();

        if (active) {
          setFacultyName(profile.full_name);
        }

        if (profile.status !== "APPROVED") {
          router.replace("/faculty/profile");
          return;
        }

        const [courseResult, batchResult] = await Promise.all([
          getMyAssignedCourses(),
          getFacultyBatches(),
        ]);

        if (active) {
          setCourses(courseResult);
          setBatches(batchResult);
        }
      } catch (err: unknown) {
        if (!active) return;

        if (
          err instanceof Error &&
          err.message === "Faculty profile not found"
        ) {
          router.replace("/faculty/profile");
          return;
        }

        setError(
          err instanceof Error
            ? err.message
            : "Unable to load your faculty dashboard."
        );
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    void loadDashboard();

    return () => {
      active = false;
    };
  }, [router]);

  const counts = {
    total: batches.length,
    draft: batches.filter((batch) => batch.status === "DRAFT").length,
    pending: batches.filter((batch) => batch.status === "PENDING").length,
    approved: batches.filter((batch) => batch.status === "APPROVED").length,
    attention: batches.filter(
      (batch) =>
        batch.status === "REJECTED" ||
        batch.status === "CHANGES_REQUESTED"
    ).length,
  };

  if (loading) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-slate-50">
        <p className="text-sm text-slate-600">
          Loading your faculty dashboard...
        </p>
      </main>
    );
  }

  if (error) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-slate-50 px-4">
        <div className="w-full max-w-lg rounded-xl border border-red-200 bg-white p-6 text-center">
          <h1 className="text-lg font-semibold text-slate-900">
            Unable to load dashboard
          </h1>
          <p role="alert" className="mt-2 text-sm text-red-600">
            {error}
          </p>
          <button
            type="button"
            onClick={() => window.location.reload()}
            className="mt-5 rounded-lg bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-700"
          >
            Reload Dashboard
          </button>
        </div>
      </main>
    );
  }

  const summaryCards = [
    { label: "Assigned Exams", value: courses.length },
    { label: "Total Courses", value: counts.total },
    { label: "Draft Batches", value: counts.draft },
    { label: "Pending Approval", value: counts.pending },
    { label: "Approved Courses", value: counts.approved },
    { label: "Needs Attention", value: counts.attention },
  ];

  return (
    <main className="min-h-screen bg-slate-50 px-4 py-8 md:px-8">
      <div className="mx-auto max-w-7xl space-y-8">
        <header className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">
              {facultyName || "Faculty"}
            </h1>
            <p className="mt-1 text-sm text-slate-500">
              Overview of your assigned courses and batches.
            </p>
          </div>

          <div className="flex flex-wrap gap-3">
            <Link
              href="/faculty/profile"
              className="rounded-lg border border-slate-300 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              My Profile
            </Link>
            <Link
              href="/faculty/courses"
              className="rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-700"
            >
              My Courses
            </Link>
          </div>
        </header>

        <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {summaryCards.map((item) => (
            <article
              key={item.label}
              className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
            >
              <p className="text-sm font-medium text-slate-500">
                {item.label}
              </p>
              <p className="mt-2 text-3xl font-bold text-slate-900">
                {item.value}
              </p>
            </article>
          ))}
        </section>

        <section className="space-y-4">
          <div>
            <h2 className="text-xl font-bold text-slate-900">
              My Assigned Courses
            </h2>
            <p className="mt-1 text-sm text-slate-500">
              Select a course to view and manage its batches.
            </p>
          </div>

          {courses.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-300 bg-white px-6 py-12 text-center">
              <h3 className="font-semibold text-slate-800">
                No courses assigned yet
              </h3>
              <p className="mt-2 text-sm text-slate-500">
                Courses assigned by the administrator will appear here.
              </p>
            </div>
          ) : (
            <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
              {courses.map((course) => {
                const courseBatches = batches.filter(
                  (batch) => batch.course_id === course.id
                );

                const approved = courseBatches.filter(
                  (batch) => batch.status === "APPROVED"
                ).length;

                const pending = courseBatches.filter(
                  (batch) => batch.status === "PENDING"
                ).length;

                const draft = courseBatches.filter(
                  (batch) => batch.status === "DRAFT"
                ).length;

                const attention = courseBatches.filter(
                  (batch) =>
                    batch.status === "REJECTED" ||
                    batch.status === "CHANGES_REQUESTED"
                ).length;

                return (
                  <article
                    key={course.id}
                    className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <h3 className="text-lg font-bold text-slate-900">
                          {course.title}
                        </h3>
                        <p className="mt-1 text-xs font-medium uppercase tracking-wide text-blue-600">
                          {course.category}
                        </p>
                      </div>
                      <span className="rounded-full bg-green-50 px-3 py-1 text-xs font-medium text-green-700">
                        Assigned
                      </span>
                    </div>

                    <div className="mt-5 grid grid-cols-2 gap-3">
                      <div className="rounded-lg bg-slate-50 p-3">
                        <p className="text-xs text-slate-500">
                          Total Batches
                        </p>
                        <p className="mt-1 text-xl font-bold text-slate-900">
                          {courseBatches.length}
                        </p>
                      </div>
                      <div className="rounded-lg bg-green-50 p-3">
                        <p className="text-xs text-green-700">
                          Approved
                        </p>
                        <p className="mt-1 text-xl font-bold text-green-800">
                          {approved}
                        </p>
                      </div>
                      <div className="rounded-lg bg-amber-50 p-3">
                        <p className="text-xs text-amber-700">
                          Pending
                        </p>
                        <p className="mt-1 text-xl font-bold text-amber-800">
                          {pending}
                        </p>
                      </div>
                      <div className="rounded-lg bg-slate-100 p-3">
                        <p className="text-xs text-slate-600">
                          Draft
                        </p>
                        <p className="mt-1 text-xl font-bold text-slate-800">
                          {draft}
                        </p>
                      </div>
                    </div>

                    {attention > 0 && (
                      <p className="mt-3 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">
                        {attention} batch(es) need attention.
                      </p>
                    )}

                    <Link
                      href={`/faculty/courses/${course.id}/batches`}
                      className="mt-5 block rounded-lg bg-blue-600 px-4 py-3 text-center text-sm font-semibold text-white hover:bg-blue-700"
                    >
                      Manage Courses
                    </Link>
                  </article>
                );
              })}
            </div>
          )}
        </section>

        {batches.length > 0 && (
          <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <h2 className="text-lg font-bold text-slate-900">
              Courses Status Overview
            </h2>
            <div className="mt-4 flex flex-wrap gap-2">
              {(Object.keys(statusLabels) as CourseBatchStatus[]).map(
                (status) => {
                  const count = batches.filter(
                    (batch) => batch.status === status
                  ).length;

                  return (
                    <span
                      key={status}
                      className="rounded-full bg-slate-100 px-3 py-2 text-sm text-slate-700"
                    >
                      {statusLabels[status]}:{" "}
                      <strong>{count}</strong>
                    </span>
                  );
                }
              )}
            </div>
          </section>
        )}
      </div>
    </main>
  );
}
