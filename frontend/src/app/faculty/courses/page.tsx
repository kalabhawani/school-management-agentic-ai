
"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";

import { getMyAssignedCourses } from "@/services/faculty-course.service";
import { getFacultyBatches } from "@/services/faculty-batch.service";

import type { Course } from "@/types/course";
import type {
  CourseBatch,
  CourseBatchStatus,
} from "@/types/course-batch";

interface DashboardData {
  courses: Course[];
  batches: CourseBatch[];
  courseError: string;
  batchError: string;
}

const statusLabels: Record<CourseBatchStatus, string> = {
  DRAFT: "Draft",
  PENDING: "Pending Approval",
  APPROVED: "Approved",
  REJECTED: "Rejected",
  CHANGES_REQUESTED: "Changes Requested",
};

function formatPrice(price: string | number): string {
  const amount = Number(price);

  if (!Number.isFinite(amount)) {
    return String(price);
  }

  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 2,
  }).format(amount);
}

function getErrorMessage(
  error: unknown,
  fallback: string
): string {
  return error instanceof Error ? error.message : fallback;
}

function getBatchCounts(batches: CourseBatch[]) {
  return {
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
}

export default function FacultyCoursesPage() {
  const [courses, setCourses] = useState<Course[]>([]);
  const [batches, setBatches] = useState<CourseBatch[]>([]);

  const [loading, setLoading] = useState(true);
  const [courseError, setCourseError] = useState("");
  const [batchError, setBatchError] = useState("");

  // Fetch courses and batches independently.
  // A failure in one API must not hide successful data from the other.
  const loadData = useCallback(async (): Promise<DashboardData> => {
    const [courseResult, batchResult] = await Promise.allSettled([
      getMyAssignedCourses(),
      getFacultyBatches(),
    ]);

    const courseData: DashboardData = {
      courses: [],
      batches: [],
      courseError: "",
      batchError: "",
    };

    if (courseResult.status === "fulfilled") {
      courseData.courses = courseResult.value;
    } else {
      courseData.courseError = getErrorMessage(
        courseResult.reason,
        "Unable to load your assigned courses."
      );
    }

    if (batchResult.status === "fulfilled") {
      courseData.batches = batchResult.value;
    } else {
      courseData.batchError = getErrorMessage(
        batchResult.reason,
        "Unable to load your batches."
      );
    }

    return courseData;
  }, []);

  function applyData(data: DashboardData) {
    setCourses(data.courses);
    setBatches(data.batches);
    setCourseError(data.courseError);
    setBatchError(data.batchError);
  }

  // Initial loading.
  useEffect(() => {
    let active = true;

    void loadData().then((data) => {
      if (!active) return;

      applyData(data);
      setLoading(false);
    });

    return () => {
      active = false;
    };
  }, [loadData]);

  // Retry / refresh.
  async function handleRefresh() {
    setLoading(true);

    try {
      const data = await loadData();
      applyData(data);
    } finally {
      setLoading(false);
    }
  }

  const counts = getBatchCounts(batches);

  const summaryCards = [
    {
      label: "Assigned Courses",
      value: courses.length,
    },
    {
      label: "Total Batches",
      value: batchError ? "—" : counts.total,
    },
    {
      label: "Draft Batches",
      value: batchError ? "—" : counts.draft,
    },
    {
      label: "Pending Approval",
      value: batchError ? "—" : counts.pending,
    },
    {
      label: "Approved Batches",
      value: batchError ? "—" : counts.approved,
    },
    {
      label: "Needs Attention",
      value: batchError ? "—" : counts.attention,
    },
  ];

  if (loading) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-slate-50">
        <p className="text-sm text-slate-600">
          Loading your assigned courses...
        </p>
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-slate-50 px-4 py-8 md:px-8">
      <div className="mx-auto max-w-7xl space-y-8">

        {/* Page Header */}
        <header className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <Link
              href="/faculty/dashboard"
              className="text-sm font-medium text-blue-600 hover:underline"
            >
              ← Back to Faculty Dashboard
            </Link>

            <h1 className="mt-3 text-2xl font-bold text-slate-900">
              My Assigned Courses
            </h1>

            <p className="mt-1 text-sm text-slate-500">
              View your assigned courses and manage their batches.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <button
              type="button"
              onClick={() => void handleRefresh()}
              disabled={loading}
              className="rounded-lg border border-slate-300 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
            >
              Refresh
            </button>

            <Link
              href="/faculty/profile"
              className="rounded-lg border border-slate-300 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              My Profile
            </Link>
          </div>
        </header>

        {/* Course API Error */}
        {courseError && (
          <div
            role="alert"
            className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-red-200 bg-red-50 p-4"
          >
            <p className="text-sm text-red-700">
              Unable to load assigned courses: {courseError}
            </p>

            <button
              type="button"
              onClick={() => void handleRefresh()}
              className="rounded-lg bg-red-100 px-4 py-2 text-sm font-medium text-red-700 hover:bg-red-200"
            >
              Retry
            </button>
          </div>
        )}

        {/* Batch API Error */}
        {batchError && (
          <div
            role="alert"
            className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-amber-200 bg-amber-50 p-4"
          >
            <div>
              <p className="text-sm font-semibold text-amber-800">
                Batch statistics are temporarily unavailable.
              </p>
              <p className="mt-1 text-sm text-amber-700">
                {batchError}
              </p>
              <p className="mt-1 text-xs text-amber-700">
                Your assigned courses are still available.
              </p>
            </div>

            <button
              type="button"
              onClick={() => void handleRefresh()}
              className="rounded-lg bg-amber-100 px-4 py-2 text-sm font-medium text-amber-800 hover:bg-amber-200"
            >
              Retry
            </button>
          </div>
        )}

        {/* Dashboard Statistics */}
        <section>
          <div className="mb-4">
            <h2 className="text-lg font-bold text-slate-900">
              Faculty Overview
            </h2>
            <p className="mt-1 text-sm text-slate-500">
              Summary of your assigned courses and batch progress.
            </p>
          </div>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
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
          </div>
        </section>

        {/* Assigned Courses */}
        <section className="space-y-5">
          <div>
            <h2 className="text-xl font-bold text-slate-900">
              My Assigned Courses
            </h2>

            <p className="mt-1 text-sm text-slate-500">
              Select a course to view and manage its batches.
            </p>
          </div>

          {!courseError && courses.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-300 bg-white px-6 py-16 text-center">
              <h2 className="text-lg font-semibold text-slate-800">
                No courses assigned yet
              </h2>

              <p className="mx-auto mt-2 max-w-md text-sm text-slate-500">
                Your assigned courses will appear here once the
                administrator assigns courses to your faculty account.
              </p>
            </div>
          ) : (
            courses.length > 0 && (
              <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
                {courses.map((course) => {
                  const courseBatches = batches.filter(
                    (batch) => batch.course_id === course.id
                  );

                  const courseCounts = getBatchCounts(courseBatches);

                  return (
                    <article
                      key={course.id}
                      className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm"
                    >
                      {course.thumbnail_url ? (
                        // eslint-disable-next-line @next/next/no-img-element
                        <img
                          src={course.thumbnail_url}
                          alt={course.title}
                          className="h-44 w-full object-cover"
                        />
                      ) : (
                        <div className="flex h-44 items-center justify-center bg-slate-100">
                          <span className="text-4xl font-bold text-slate-300">
                            {course.title.charAt(0).toUpperCase()}
                          </span>
                        </div>
                      )}

                      <div className="space-y-4 p-5">
                        <div className="flex items-start justify-between gap-2">
                          <h3 className="text-lg font-bold text-slate-900">
                            {course.title}
                          </h3>

                          <span className="shrink-0 rounded-full bg-green-50 px-3 py-1 text-xs font-medium text-green-700">
                            Assigned
                          </span>
                        </div>

                        <p className="text-xs font-medium uppercase tracking-wide text-blue-600">
                          {course.category}
                        </p>

                        <p className="line-clamp-3 text-sm leading-6 text-slate-600">
                          {course.description}
                        </p>

                        <div className="flex items-center justify-between border-t border-slate-100 pt-4">
                          <div>
                            <p className="text-xs text-slate-500">
                              Course Price
                            </p>

                            <p className="mt-1 font-semibold text-slate-900">
                              {formatPrice(course.price)}
                            </p>
                          </div>

                          <span className="rounded-md bg-slate-100 px-3 py-1.5 text-xs font-medium text-slate-600">
                            {course.status}
                          </span>
                        </div>

                        {/* Per-course Batch Statistics */}
                        <div className="grid grid-cols-2 gap-3 border-t border-slate-100 pt-4">
                          <div className="rounded-lg bg-slate-50 p-3">
                            <p className="text-xs text-slate-500">
                              Total Batches
                            </p>
                            <p className="mt-1 text-xl font-bold text-slate-900">
                              {batchError ? "—" : courseCounts.total}
                            </p>
                          </div>

                          <div className="rounded-lg bg-green-50 p-3">
                            <p className="text-xs text-green-700">
                              Approved
                            </p>
                            <p className="mt-1 text-xl font-bold text-green-800">
                              {batchError ? "—" : courseCounts.approved}
                            </p>
                          </div>

                          <div className="rounded-lg bg-amber-50 p-3">
                            <p className="text-xs text-amber-700">
                              Pending
                            </p>
                            <p className="mt-1 text-xl font-bold text-amber-800">
                              {batchError ? "—" : courseCounts.pending}
                            </p>
                          </div>

                          <div className="rounded-lg bg-slate-100 p-3">
                            <p className="text-xs text-slate-600">
                              Draft
                            </p>
                            <p className="mt-1 text-xl font-bold text-slate-800">
                              {batchError ? "—" : courseCounts.draft}
                            </p>
                          </div>
                        </div>

                        {!batchError && courseCounts.attention > 0 && (
                          <p className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">
                            {courseCounts.attention} batch(es) need attention.
                          </p>
                        )}

                        <Link
                          href={`/faculty/courses/${course.id}/batches`}
                          className="block w-full rounded-lg bg-blue-600 px-4 py-3 text-center text-sm font-semibold text-white transition hover:bg-blue-700"
                        >
                          Manage Batches
                        </Link>
                      </div>
                    </article>
                  );
                })}
              </div>
            )
          )}
        </section>

        {/* Overall Batch Status */}
        {!batchError && batches.length > 0 && (
          <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <h2 className="text-lg font-bold text-slate-900">
              Batch Status Overview
            </h2>

            <p className="mt-1 text-sm text-slate-500">
              Overall status of all your batches across assigned courses.
            </p>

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
