
"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import AdminCourseForm from "@/components/courses/AdminCourseForm";
import AdminCourseList from "@/components/courses/AdminCourseList";

import {
  createCourse,
  deleteCourse,
  getCourses,
  publishCourse,
  unpublishCourse,
  updateCourse,
} from "@/services/admin-course.service";

import { getCurrentUser } from "@/services/auth.service";

import type {
  Course,
  CourseCreate,
} from "@/types/course";

export default function AdminCoursesPage() {
  const router = useRouter();

  const [courses, setCourses] = useState<Course[]>([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [busyCourseId, setBusyCourseId] = useState<string | null>(null);
  const [editingCourse, setEditingCourse] = useState<Course | null>(null);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const loadCourses = useCallback(async () => {
    const result = await getCourses();
    setCourses(result);
  }, []);

  useEffect(() => {
    let active = true;

    async function initialize() {
      try {
        await getCurrentUser();

        const result = await getCourses();

        if (active) {
          setCourses(result);
        }
      } catch {
        if (active) {
          router.replace("/");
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
  }, [router]);

  async function handleSave(data: CourseCreate) {
    setError("");
    setSuccess("");
    setSubmitting(true);

    try {
      if (editingCourse) {
        await updateCourse(editingCourse.id, data);
        setSuccess("Course updated successfully.");
        setEditingCourse(null);
      } else {
        await createCourse(data);
        setSuccess("Course created successfully as a draft.");
      }

      await loadCourses();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to save course."
      );
    } finally {
      setSubmitting(false);
    }
  }

  async function handlePublish(course: Course) {
    setError("");
    setSuccess("");
    setBusyCourseId(course.id);

    try {
      await publishCourse(course.id);
      await loadCourses();
      setSuccess("Course published successfully.");
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to publish course."
      );
    } finally {
      setBusyCourseId(null);
    }
  }

  async function handleUnpublish(course: Course) {
    setError("");
    setSuccess("");
    setBusyCourseId(course.id);

    try {
      await unpublishCourse(course.id);
      await loadCourses();
      setSuccess("Course moved back to draft.");
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to unpublish course."
      );
    } finally {
      setBusyCourseId(null);
    }
  }

  async function handleDelete(course: Course) {
    const confirmed = window.confirm(
      `Are you sure you want to delete "${course.title}"?`
    );

    if (!confirmed) return;

    setError("");
    setSuccess("");
    setBusyCourseId(course.id);

    try {
      await deleteCourse(course.id);

      if (editingCourse?.id === course.id) {
        setEditingCourse(null);
      }

      await loadCourses();
      setSuccess("Course deleted successfully.");
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to delete course."
      );
    } finally {
      setBusyCourseId(null);
    }
  }

  if (loading) {
    return (
      <main className="flex min-h-screen items-center justify-center">
        <p className="text-slate-500">Loading courses...</p>
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-slate-100 px-4 py-8 md:px-8">
      <div className="mx-auto max-w-6xl space-y-8">
        <header className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <Link
              href="/dashboard"
              className="text-sm font-medium text-blue-600 hover:underline"
            >
              ← Back to Dashboard
            </Link>

            <h1 className="mt-3 text-2xl font-bold text-slate-900">
              Course Management
            </h1>

            <p className="mt-1 text-sm text-slate-500">
              Create and manage Training Academy courses.
            </p>
          </div>

          <div className="rounded-lg bg-white px-5 py-3 shadow-sm">
            <p className="text-xs text-slate-500">Total Courses</p>
            <p className="text-2xl font-bold text-slate-900">
              {courses.length}
            </p>
          </div>
        </header>

        {error && (
          <div
            role="alert"
            className="rounded-lg bg-red-50 p-4 text-sm text-red-700"
          >
            {error}
          </div>
        )}

        {success && (
          <div
            role="status"
            className="rounded-lg bg-green-50 p-4 text-sm text-green-700"
          >
            {success}
          </div>
        )}

        <section className="grid gap-6 lg:grid-cols-[380px_1fr]">
          <div>
            <AdminCourseForm
                key={editingCourse?.id ?? "new-course"}
                course={editingCourse}
                submitting={submitting}
                onSubmit={handleSave}
                onCancel={() => setEditingCourse(null)}
                />
          </div>

          <div className="space-y-5">
            <div>
              <h2 className="text-xl font-bold text-slate-900">
                Existing Courses
              </h2>
              <p className="mt-1 text-sm text-slate-500">
                Manage your draft and published courses.
              </p>
            </div>

            <AdminCourseList
              courses={courses}
              busyCourseId={busyCourseId}
              onEdit={setEditingCourse}
              onPublish={handlePublish}
              onUnpublish={handleUnpublish}
              onDelete={handleDelete}
            />
          </div>
        </section>
      </div>
    </main>
  );
}
