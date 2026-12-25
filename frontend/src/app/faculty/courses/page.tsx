
"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";

import { getMyAssignedCourses } from "@/services/faculty-course.service";
import type { Course } from "@/types/course";

function formatPrice(price: string): string {
  const amount = Number(price);

  if (!Number.isFinite(amount)) {
    return price;
  }

  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 2,
  }).format(amount);
}

export default function FacultyCoursesPage() {
  const [courses, setCourses] = useState<Course[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadCourses = useCallback(async () => {
    setError("");

    try {
      const result = await getMyAssignedCourses();
      setCourses(result);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to load your assigned courses."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;

    async function initialize() {
      try {
        const result = await getMyAssignedCourses();

        if (active) {
          setCourses(result);
          setError("");
        }
      } catch (err) {
        if (active) {
          setError(
            err instanceof Error
              ? err.message
              : "Unable to load your assigned courses."
          );
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    void initialize();

    return () => {
      active = false;
    };
  }, []);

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
      <div className="mx-auto max-w-6xl space-y-8">

        <header className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <Link
              href="/faculty/profile"
              className="text-sm font-medium text-blue-600 hover:underline"
            >
              ← Back to Faculty Profile
            </Link>

            <h1 className="mt-3 text-2xl font-bold text-slate-900">
              My Assigned Courses
            </h1>

            <p className="mt-1 text-sm text-slate-500">
              View the courses assigned to you by Training Academy
              administration.
            </p>
          </div>

          <div className="rounded-xl bg-white px-6 py-4 shadow-sm">
            <p className="text-xs font-medium text-slate-500">
              Assigned Courses
            </p>
            <p className="mt-1 text-2xl font-bold text-slate-900">
              {courses.length}
            </p>
          </div>
        </header>

        {error && (
          <div
            role="alert"
            className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-red-200 bg-red-50 p-4"
          >
            <p className="text-sm text-red-700">{error}</p>

            <button
              type="button"
              onClick={() => {
                setLoading(true);
                void loadCourses();
              }}
              className="rounded-lg bg-red-100 px-4 py-2 text-sm font-medium text-red-700 hover:bg-red-200"
            >
              Retry
            </button>
          </div>
        )}

        {!error && courses.length === 0 && (
          <section className="rounded-xl border border-dashed border-slate-300 bg-white px-6 py-16 text-center">
            <h2 className="text-lg font-semibold text-slate-800">
              No courses assigned yet
            </h2>

            <p className="mx-auto mt-2 max-w-md text-sm text-slate-500">
              Your assigned courses will appear here once the
              administrator assigns courses to your faculty account.
            </p>
          </section>
        )}

        {courses.length > 0 && (
          <section className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {courses.map((course) => (
              <article
                key={course.id}
                className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm"
              >
                {course.thumbnail_url ? (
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
                    <h2 className="text-lg font-bold text-slate-900">
                      {course.title}
                    </h2>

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
                </div>
              </article>
            ))}
          </section>
        )}

      </div>
    </main>
  );
}
