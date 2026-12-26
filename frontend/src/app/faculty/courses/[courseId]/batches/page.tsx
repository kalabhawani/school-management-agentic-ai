
"use client";

import { use, useCallback, useEffect, useState } from "react";
import Link from "next/link";

import { getMyAssignedCourses } from "@/services/faculty-course.service";
import FacultyCourseMaterials from "@/components/faculty/FacultyCourseMaterials";

import {
  createFacultyBatch,
  getFacultyBatches,
  submitFacultyBatch,
  updateFacultyBatch,
} from "@/services/faculty-batch.service";

import type { Course } from "@/types/course";

import type {
  CourseBatch,
  CourseBatchCreate,
  CourseBatchStatus,
} from "@/types/course-batch";

interface PageProps {
  params: Promise<{
    courseId: string;
  }>;
}

interface BatchFormData {
  name: string;
  description: string;
  schedule: string;
  duration: string;
  price: string;
}

const INITIAL_FORM: BatchFormData = {
  name: "",
  description: "",
  schedule: "",
  duration: "",
  price: "0",
};

const EDITABLE_STATUSES: CourseBatchStatus[] = [
  "DRAFT",
  "CHANGES_REQUESTED",
  "REJECTED",
];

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

function getStatusClasses(status: CourseBatchStatus): string {
  switch (status) {
    case "DRAFT":
      return "bg-slate-100 text-slate-700";

    case "PENDING":
      return "bg-amber-100 text-amber-800";

    case "APPROVED":
      return "bg-green-100 text-green-800";

    case "REJECTED":
      return "bg-red-100 text-red-800";

    case "CHANGES_REQUESTED":
      return "bg-orange-100 text-orange-800";

    default:
      return "bg-slate-100 text-slate-700";
  }
}

function canEditBatch(status: CourseBatchStatus): boolean {
  return EDITABLE_STATUSES.includes(status);
}

export default function FacultyCourseBatchesPage({
  params,
}: PageProps) {
  const { courseId } = use(params);

  const [course, setCourse] = useState<Course | null>(null);
  const [batches, setBatches] = useState<CourseBatch[]>([]);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [submittingId, setSubmittingId] = useState<string | null>(
    null
  );

  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [showForm, setShowForm] = useState(false);
  const [editingBatch, setEditingBatch] =
    useState<CourseBatch | null>(null);

  const [form, setForm] = useState<BatchFormData>(INITIAL_FORM);


  const loadData = useCallback(async () => {
    try {
      // Load assigned courses independently.
      const assignedCourses = await getMyAssignedCourses();

      const selectedCourse =
        assignedCourses.find((item) => item.id === courseId) ?? null;

      setCourse(selectedCourse);

      if (!selectedCourse) {
        setBatches([]);
        setError(
          "This course is not available in your assigned courses. Please contact the administrator."
        );
        return;
      }

      // Load batches separately so a batch API failure
      // does not incorrectly make the course unavailable.
      try {
        const courseBatches = await getFacultyBatches(courseId);
        setBatches(courseBatches);
        setError("");
      } catch (batchError) {
        setBatches([]);
        setError(
          batchError instanceof Error
            ? `Unable to load batches: ${batchError.message}`
            : "Unable to load batches. Please try again."
        );
      }
    } catch (err) {
      setCourse(null);
      setBatches([]);

      setError(
        err instanceof Error
          ? err.message
          : "Unable to load your assigned courses."
      );
    } finally {
      setLoading(false);
    }
  }, [courseId]);

  useEffect(() => {
    let cancelled = false;

    async function fetchData() {
      try {
        const assignedCourses = await getMyAssignedCourses();

        if (cancelled) return;

        const selectedCourse =
          assignedCourses.find((item) => item.id === courseId) ?? null;

        setCourse(selectedCourse);

        if (!selectedCourse) {
          setBatches([]);
          setError(
            "This course is not available in your assigned courses. Please contact the administrator."
          );
          return;
        }

        try {
          const courseBatches = await getFacultyBatches(courseId);

          if (cancelled) return;

          setBatches(courseBatches);
          setError("");
        } catch (batchError) {
          if (cancelled) return;

          setBatches([]);
          setError(
            batchError instanceof Error
              ? `Unable to load batches: ${batchError.message}`
              : "Unable to load batches. Please try again."
          );
        }
      } catch (err) {
        if (cancelled) return;

        setCourse(null);
        setBatches([]);
        setError(
          err instanceof Error
            ? err.message
            : "Unable to load your assigned courses."
        );
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    void fetchData();

    return () => {
      cancelled = true;
    };
  }, [courseId]);

  function openCreateForm() {
    setEditingBatch(null);
    setForm(INITIAL_FORM);
    setError("");
    setSuccess("");
    setShowForm(true);
  }

  function openEditForm(batch: CourseBatch) {
    setEditingBatch(batch);

    setForm({
      name: batch.name,
      description: batch.description,
      schedule: batch.schedule,
      duration: batch.duration,
      price: String(batch.price),
    });

    setError("");
    setSuccess("");
    setShowForm(true);
  }

  function closeForm() {
    setShowForm(false);
    setEditingBatch(null);
    setForm(INITIAL_FORM);
  }

  function handleFormChange(
    field: keyof BatchFormData,
    value: string
  ) {
    setForm((previous) => ({
      ...previous,
      [field]: value,
    }));
  }

  async function handleSaveBatch(
    event: React.FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    setError("");
    setSuccess("");

    const payload: CourseBatchCreate = {
      course_id: courseId,
      name: form.name.trim(),
      description: form.description.trim(),
      schedule: form.schedule.trim(),
      duration: form.duration.trim(),
      price: form.price || "0",
    };

    if (
      !payload.name ||
      !payload.description ||
      !payload.schedule ||
      !payload.duration
    ) {
      setError("Please complete all required batch details.");
      return;
    }

    if (Number(payload.price) < 0 || !Number.isFinite(Number(payload.price))) {
      setError("Please enter a valid non-negative batch price.");
      return;
    }

    setSaving(true);

    try {
      if (editingBatch) {
        await updateFacultyBatch(editingBatch.id, {
          name: payload.name,
          description: payload.description,
          schedule: payload.schedule,
          duration: payload.duration,
          price: payload.price,
        });

        setSuccess("Batch updated successfully.");
      } else {
        await createFacultyBatch(payload);

        setSuccess("Batch saved as draft successfully.");
      }

      closeForm();
      await loadData();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to save batch."
      );
    } finally {
      setSaving(false);
    }
  }

  async function handleSubmitForApproval(batch: CourseBatch) {
    const confirmed = window.confirm(
      `Submit "${batch.name}" for admin approval?`
    );

    if (!confirmed) {
      return;
    }

    setSubmittingId(batch.id);
    setError("");
    setSuccess("");

    try {
      await submitFacultyBatch(batch.id);

      setSuccess(
        `"${batch.name}" has been submitted for admin approval.`
      );

      await loadData();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to submit batch for approval."
      );
    } finally {
      setSubmittingId(null);
    }
  }

  if (loading) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-slate-50">
        <p className="text-sm text-slate-600">
          Loading course batches...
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
              href="/faculty/courses"
              className="text-sm font-medium text-blue-600 hover:underline"
            >
              ← Back to My Assigned Courses
            </Link>

            <h1 className="mt-3 text-2xl font-bold text-slate-900">
              Manage Courses
            </h1>

            <p className="mt-1 text-sm text-slate-500">
              {course
                ? `Manage batches for ${course.title}`
                : "Manage your assigned course batches"}
            </p>
          </div>

          {course && (
            <button
              type="button"
              onClick={openCreateForm}
              disabled={showForm}
              className="rounded-lg bg-blue-600 px-5 py-3 text-sm font-semibold text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
            >
              + Add New Course
            </button>
          )}
        </header>

        {error && (
          <div
            role="alert"
            className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700"
          >
            {error}
          </div>
        )}

        {success && (
          <div
            role="status"
            className="rounded-lg border border-green-200 bg-green-50 p-4 text-sm text-green-700"
          >
            {success}
          </div>
        )}

        {!course && (
          <section className="rounded-xl border border-red-200 bg-white p-6">
            <h2 className="font-semibold text-slate-900">
              Course unavailable
            </h2>

            <p className="mt-2 text-sm text-slate-600">
              This course is not available in your assigned courses.
              Please contact the administrator if you believe this is
              an error.
            </p>
          </section>
        )}

        {course && showForm && (
          <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-xl font-bold text-slate-900">
                  {editingBatch ? "Edit Batch" : "Create New Batch"}
                </h2>

                <p className="mt-1 text-sm text-slate-500">
                  Course: {course.title}
                </p>
              </div>

              <button
                type="button"
                onClick={closeForm}
                disabled={saving}
                className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-600 hover:bg-slate-50 disabled:opacity-50"
              >
                Cancel
              </button>
            </div>

            <form onSubmit={handleSaveBatch} className="space-y-5">
              <div>
                <label
                  htmlFor="batch-name"
                  className="mb-2 block text-sm font-medium text-slate-700"
                >
                  Batch Name *
                </label>

                <input
                  id="batch-name"
                  type="text"
                  required
                  minLength={2}
                  maxLength={200}
                  value={form.name}
                  onChange={(event) =>
                    handleFormChange("name", event.target.value)
                  }
                  placeholder="Example: RAS Foundation Batch 2027"
                  className="w-full rounded-lg border border-slate-300 px-4 py-3 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
                />
              </div>

              <div>
                <label
                  htmlFor="batch-description"
                  className="mb-2 block text-sm font-medium text-slate-700"
                >
                  Description *
                </label>

                <textarea
                  id="batch-description"
                  required
                  rows={4}
                  value={form.description}
                  onChange={(event) =>
                    handleFormChange("description", event.target.value)
                  }
                  placeholder="Describe the batch, topics and learning objectives..."
                  className="w-full rounded-lg border border-slate-300 px-4 py-3 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
                />
              </div>

              <div>
                <label
                  htmlFor="batch-schedule"
                  className="mb-2 block text-sm font-medium text-slate-700"
                >
                  Schedule / Timing *
                </label>

                <input
                  id="batch-schedule"
                  type="text"
                  required
                  value={form.schedule}
                  onChange={(event) =>
                    handleFormChange("schedule", event.target.value)
                  }
                  placeholder="Example: Monday to Friday, 6 PM to 8 PM"
                  className="w-full rounded-lg border border-slate-300 px-4 py-3 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
                />
              </div>

              <div className="grid gap-5 sm:grid-cols-2">
                <div>
                  <label
                    htmlFor="batch-duration"
                    className="mb-2 block text-sm font-medium text-slate-700"
                  >
                    Duration *
                  </label>

                  <input
                    id="batch-duration"
                    type="text"
                    required
                    maxLength={100}
                    value={form.duration}
                    onChange={(event) =>
                      handleFormChange("duration", event.target.value)
                    }
                    placeholder="Example: 6 Months"
                    className="w-full rounded-lg border border-slate-300 px-4 py-3 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
                  />
                </div>

                <div>
                  <label
                    htmlFor="batch-price"
                    className="mb-2 block text-sm font-medium text-slate-700"
                  >
                    Batch Price (INR)
                  </label>

                  <input
                    id="batch-price"
                    type="number"
                    min="0"
                    step="0.01"
                    required
                    value={form.price}
                    onChange={(event) =>
                      handleFormChange("price", event.target.value)
                    }
                    className="w-full rounded-lg border border-slate-300 px-4 py-3 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
                  />

                  <p className="mt-1 text-xs text-slate-500">
                    Enter 0 for a free batch.
                  </p>
                </div>
              </div>

              <div className="flex flex-wrap gap-3 border-t border-slate-100 pt-5">
                <button
                  type="submit"
                  disabled={saving}
                  className="rounded-lg bg-blue-600 px-6 py-3 text-sm font-semibold text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {saving
                    ? "Saving..."
                    : editingBatch
                      ? "Update Batch"
                      : "Save as Draft"}
                </button>

                <button
                  type="button"
                  onClick={closeForm}
                  disabled={saving}
                  className="rounded-lg border border-slate-300 px-6 py-3 text-sm font-semibold text-slate-600 hover:bg-slate-50 disabled:opacity-50"
                >
                  Cancel
                </button>
              </div>
            </form>
          </section>
        )}

        {course && (
          <section className="space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-xl font-bold text-slate-900">
                  Your Courses
                </h2>

                <p className="mt-1 text-sm text-slate-500">
                  {batches.length} batch{batches.length !== 1 ? "es" : ""}{" "}
                  created for this course.
                </p>
              </div>

              <button
                type="button"
                onClick={() => void loadData()}
                disabled={loading}
                className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-600 hover:bg-slate-50 disabled:opacity-50"
              >
                Refresh
              </button>
            </div>

            {batches.length === 0 ? (
              <div className="rounded-xl border border-dashed border-slate-300 bg-white px-6 py-16 text-center">
                <h3 className="text-lg font-semibold text-slate-800">
                  No batches created yet
                </h3>

                <p className="mx-auto mt-2 max-w-md text-sm text-slate-500">
                  Create your first batch for this course. You can save
                  it as a draft and submit it for administrator approval
                  when ready.
                </p>

                {!showForm && (
                  <button
                    type="button"
                    onClick={openCreateForm}
                    className="mt-5 rounded-lg bg-blue-600 px-5 py-3 text-sm font-semibold text-white hover:bg-blue-700"
                  >
                    + Create First Batch
                  </button>
                )}
              </div>
            ) : (
              <div className="grid gap-5 md:grid-cols-2">
                {batches.map((batch) => {
                  const editable = canEditBatch(batch.status);

                  return (
                    <article
                      key={batch.id}
                      className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
                    >
                      <div className="flex flex-wrap items-start justify-between gap-3">
                        <div>
                          <h3 className="text-lg font-bold text-slate-900">
                            {batch.name}
                          </h3>

                          <p className="mt-1 text-sm text-slate-500">
                            {course.title}
                          </p>
                        </div>

                        <span
                          className={`rounded-full px-3 py-1 text-xs font-semibold ${getStatusClasses(
                            batch.status
                          )}`}
                        >
                          {batch.status.replaceAll("_", " ")}
                        </span>
                      </div>

                      <p className="mt-4 text-sm leading-6 text-slate-600">
                        {batch.description}
                      </p>

                      <div className="mt-5 grid grid-cols-2 gap-4 border-t border-slate-100 pt-4">
                        <div>
                          <p className="text-xs text-slate-500">
                            Schedule
                          </p>

                          <p className="mt-1 text-sm font-medium text-slate-800">
                            {batch.schedule}
                          </p>
                        </div>

                        <div>
                          <p className="text-xs text-slate-500">
                            Duration
                          </p>

                          <p className="mt-1 text-sm font-medium text-slate-800">
                            {batch.duration}
                          </p>
                        </div>

                        <div>
                          <p className="text-xs text-slate-500">
                            Batch Price
                          </p>

                          <p className="mt-1 text-sm font-semibold text-slate-900">
                            {formatPrice(batch.price)}
                          </p>
                        </div>

                        <div>
                          <p className="text-xs text-slate-500">
                            Created
                          </p>

                          <p className="mt-1 text-sm font-medium text-slate-800">
                            {new Date(batch.created_at).toLocaleDateString(
                              "en-IN"
                            )}
                          </p>
                        </div>
                      </div>

                      {batch.review_comment && (
                        <div className="mt-5 rounded-lg border border-orange-200 bg-orange-50 p-3">
                          <p className="text-xs font-semibold text-orange-800">
                            Admin Review Comment
                          </p>

                          <p className="mt-1 text-sm text-orange-900">
                            {batch.review_comment}
                          </p>
                        </div>
                      )}

                      <div className="mt-5 flex flex-wrap gap-3 border-t border-slate-100 pt-4">
                        {editable && (
                          <>
                            <button
                              type="button"
                              onClick={() => openEditForm(batch)}
                              disabled={showForm || saving || submittingId !== null}
                              className="rounded-lg border border-blue-200 bg-blue-50 px-4 py-2 text-sm font-semibold text-blue-700 hover:bg-blue-100 disabled:cursor-not-allowed disabled:opacity-50"
                            >
                              Edit Course
                            </button>

                            <button
                              type="button"
                              onClick={() =>
                                void handleSubmitForApproval(batch)
                              }
                              disabled={
                                showForm ||
                                saving ||
                                submittingId !== null
                              }
                              className="rounded-lg bg-green-600 px-4 py-2 text-sm font-semibold text-white hover:bg-green-700 disabled:cursor-not-allowed disabled:opacity-50"
                            >
                              {submittingId === batch.id
                                ? "Submitting..."
                                : "Submit for Approval"}
                            </button>
                          </>
                        )}

                        {batch.status === "PENDING" && (
                          <p className="text-sm font-medium text-amber-700">
                            Waiting for administrator approval.
                          </p>
                        )}

                        {batch.status === "APPROVED" && (
                          <p className="text-sm font-medium text-green-700">
                            This course has been approved.
                          </p>
                        )}
                      </div>
                    </article>
                  );
                })}
              </div>
            )}
          </section>
        )}

        {course && batches.length > 0 && (
          <section className="space-y-4">
            <div>
              <h2 className="text-xl font-bold text-slate-900">Course Learning Materials</h2>
              <p className="mt-1 text-sm text-slate-500">Upload study PDFs and recorded lessons to a course batch. Every upload is reviewed before students can access it.</p>
            </div>
            {batches.map((batch) => (
              <div key={batch.id} className="space-y-3">
                <div className="rounded-lg bg-slate-100 px-4 py-2 text-sm font-semibold text-slate-800">{batch.name}</div>
                <FacultyCourseMaterials batchId={batch.id} />
              </div>
            ))}
          </section>
        )}
      </div>
    </main>
  );
}
