"use client";

import { useEffect, useState } from "react";
import Link from "next/link";

import { getMyAssignedCourses } from "@/services/faculty-course.service";
import type { Course } from "@/types/course";

export default function FacultyMaterialsPage() {
  const [courses, setCourses] = useState<Course[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;

    getMyAssignedCourses()
      .then((assignedCourses) => {
        if (active) setCourses(assignedCourses);
      })
      .catch((err: unknown) => {
        if (!active) return;
        setError(
          err instanceof Error
            ? err.message
            : "Unable to load your assigned courses."
        );
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  return (
    <main className="min-h-screen bg-slate-50 px-4 py-8 md:px-8">
      <div className="mx-auto max-w-7xl space-y-6">
        <header>
          <h1 className="text-2xl font-bold text-slate-900">
            Upload Learning Materials
          </h1>
          <p className="mt-2 text-sm text-slate-500">
            Choose one of your assigned Exams to manage its Courses and upload PDFs or recorded lessons.
          </p>
        </header>

        <section className="rounded-xl border border-blue-100 bg-blue-50 p-4">
          <p className="text-sm text-blue-800">
            Materials are attached to an individual Course. Select an Exam below, then use the Upload Learning Materials section on the relevant Course card.
          </p>
        </section>

        {loading && (
          <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-600">
            Loading your assigned Exams...
          </div>
        )}

        {error && (
          <div role="alert" className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            Unable to load assigned Exams: {error}
          </div>
        )}

        {!loading && !error && courses.length === 0 && (
          <div className="rounded-xl border border-dashed border-slate-300 bg-white px-6 py-16 text-center">
            <h2 className="text-lg font-semibold text-slate-800">
              No Exams assigned yet
            </h2>
            <p className="mx-auto mt-2 max-w-md text-sm text-slate-500">
              Exams assigned by the administrator will appear here. Once assigned, you can open an Exam and upload materials to its Courses.
            </p>
          </div>
        )}

        {!loading && courses.length > 0 && (
          <section className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
            {courses.map((course) => (
              <article key={course.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h2 className="text-lg font-bold text-slate-900">{course.title}</h2>
                    <p className="mt-1 text-xs font-medium uppercase tracking-wide text-blue-600">{course.category}</p>
                  </div>
                  <span className="shrink-0 rounded-full bg-green-50 px-3 py-1 text-xs font-medium text-green-700">
                    Assigned
                  </span>
                </div>

                {course.description && (
                  <p className="mt-4 line-clamp-3 text-sm leading-6 text-slate-600">
                    {course.description}
                  </p>
                )}

                <Link
                  href={`/faculty/courses/${course.id}/batches`}
                  className="mt-5 block rounded-lg bg-blue-600 px-4 py-3 text-center text-sm font-semibold text-white transition hover:bg-blue-700"
                >
                  Open Courses & Upload Materials
                </Link>
              </article>
            ))}
          </section>
        )}
      </div>
    </main>
  );
}
