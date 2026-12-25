
"use client";

import { useEffect, useState } from "react";
import Image from "next/image";

import type { Course } from "@/types/course";

import {
  assignFaculty,
  getApprovedFaculty,
  getAssignedFaculty,
  unassignFaculty,
} from "@/services/admin-course.service";

import type {
  CourseFacultyAssignment,
  FacultyDirectoryItem,
} from "@/services/admin-course.service";

interface Props {
  courses: Course[];
  busyCourseId: string | null;
  onEdit: (course: Course) => void;
  onPublish: (course: Course) => void;
  onUnpublish: (course: Course) => void;
  onDelete: (course: Course) => void;
}

interface CourseFacultyState {
  items: CourseFacultyAssignment[];
  loading: boolean;
  error?: string;
}

export default function AdminCourseList({
  courses,
  busyCourseId,
  onEdit,
  onPublish,
  onUnpublish,
  onDelete,
}: Props) {
  const [selectedCourse, setSelectedCourse] =
    useState<Course | null>(null);

  const [approvedFaculty, setApprovedFaculty] =
    useState<FacultyDirectoryItem[]>([]);

  const [assignments, setAssignments] =
    useState<CourseFacultyAssignment[]>([]);

  // Faculty assignments displayed on existing course cards.
  const [courseFaculty, setCourseFaculty] =
    useState<Record<string, CourseFacultyState>>({});

  const [selectedFacultyId, setSelectedFacultyId] =
    useState("");

  const [loadingAssignments, setLoadingAssignments] =
    useState(false);

  const [savingAssignment, setSavingAssignment] =
    useState(false);

  const [assignmentError, setAssignmentError] =
    useState("");

  const [assignmentSuccess, setAssignmentSuccess] =
    useState("");

  // Load assigned faculty for all existing courses.
  useEffect(() => {
    let active = true;

    async function loadCourseFaculty() {
      const initialState: Record<string, CourseFacultyState> = {};

      courses.forEach((course) => {
        initialState[course.id] = {
          items: [],
          loading: true,
        };
      });

      setCourseFaculty(initialState);

      const results = await Promise.all(
        courses.map(async (course) => {
          try {
            const faculty = await getAssignedFaculty(course.id);

            return {
              courseId: course.id,
              items: faculty,
              error: undefined,
            };
          } catch (error) {
            return {
              courseId: course.id,
              items: [],
              error:
                error instanceof Error
                  ? error.message
                  : "Unable to load faculty.",
            };
          }
        })
      );

      if (!active) return;

      setCourseFaculty((current) => {
        const updated = { ...current };

        results.forEach((result) => {
          updated[result.courseId] = {
            items: result.items,
            loading: false,
            error: result.error,
          };
        });

        return updated;
      });
    }

    void loadCourseFaculty();

    return () => {
      active = false;
    };
  }, [courses]);

  async function openAssignmentDialog(course: Course) {
    setSelectedCourse(course);
    setSelectedFacultyId("");
    setAssignmentError("");
    setAssignmentSuccess("");
    setLoadingAssignments(true);

    try {
      const [faculty, assigned] = await Promise.all([
        getApprovedFaculty(),
        getAssignedFaculty(course.id),
      ]);

      setApprovedFaculty(faculty);
      setAssignments(assigned);

      setCourseFaculty((current) => ({
        ...current,
        [course.id]: {
          items: assigned,
          loading: false,
        },
      }));
    } catch (error) {
      setAssignmentError(
        error instanceof Error
          ? error.message
          : "Unable to load faculty assignments."
      );
    } finally {
      setLoadingAssignments(false);
    }
  }

  async function refreshAssignments(courseId: string) {
    const result = await getAssignedFaculty(courseId);

    setAssignments(result);

    setCourseFaculty((current) => ({
      ...current,
      [courseId]: {
        items: result,
        loading: false,
      },
    }));
  }

  async function handleAssignFaculty() {
    if (!selectedCourse || !selectedFacultyId) {
      setAssignmentError("Please select a faculty member.");
      return;
    }

    setAssignmentError("");
    setAssignmentSuccess("");
    setSavingAssignment(true);

    try {
      await assignFaculty(
        selectedCourse.id,
        selectedFacultyId
      );

      await refreshAssignments(selectedCourse.id);

      setSelectedFacultyId("");
      setAssignmentSuccess("Faculty assigned successfully.");
    } catch (error) {
      setAssignmentError(
        error instanceof Error
          ? error.message
          : "Unable to assign faculty."
      );
    } finally {
      setSavingAssignment(false);
    }
  }

  async function handleUnassignFaculty(facultyId: string) {
    if (!selectedCourse) return;

    const confirmed = window.confirm(
      "Are you sure you want to remove this faculty assignment?"
    );

    if (!confirmed) return;

    setAssignmentError("");
    setAssignmentSuccess("");
    setSavingAssignment(true);

    try {
      await unassignFaculty(
        selectedCourse.id,
        facultyId
      );

      await refreshAssignments(selectedCourse.id);

      setAssignmentSuccess(
        "Faculty assignment removed successfully."
      );
    } catch (error) {
      setAssignmentError(
        error instanceof Error
          ? error.message
          : "Unable to remove faculty assignment."
      );
    } finally {
      setSavingAssignment(false);
    }
  }

  if (courses.length === 0) {
    return (
      <div className="rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center">
        <h3 className="font-semibold text-slate-800">
          No courses found
        </h3>

        <p className="mt-2 text-sm text-slate-500">
          Create your first course to get started.
        </p>
      </div>
    );
  }

  return (
    <>
      <div className="space-y-4">
        {courses.map((course) => {
          const busy = busyCourseId === course.id;

          const facultyState = courseFaculty[course.id];

          const assignedFaculty = facultyState?.items ?? [];

          return (
            <article
              key={course.id}
              className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
            >
              <div className="flex flex-col justify-between gap-4 md:flex-row">
                <div className="flex gap-4">
                  {course.thumbnail_url && (
                    <Image
                      src={course.thumbnail_url}
                      alt={`${course.title} thumbnail`}
                      width={96}
                      height={80}
                      unoptimized
                      className="h-20 w-24 rounded-lg object-cover"
                    />
                  )}

                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <h3 className="text-lg font-bold text-slate-900">
                        {course.title}
                      </h3>

                      <span
                        className={`rounded-full px-3 py-1 text-xs font-semibold ${
                          course.status === "PUBLISHED"
                            ? "bg-green-100 text-green-700"
                            : "bg-amber-100 text-amber-700"
                        }`}
                      >
                        {course.status}
                      </span>
                    </div>

                    <p className="mt-1 text-sm text-slate-500">
                      {course.category}
                    </p>

                    <p className="mt-2 line-clamp-2 text-sm text-slate-600">
                      {course.description}
                    </p>

                    <p className="mt-2 font-semibold text-slate-900">
                      {Number(course.price) === 0
                        ? "Free"
                        : `₹${Number(course.price).toLocaleString(
                            "en-IN",
                            {
                              minimumFractionDigits: 2,
                              maximumFractionDigits: 2,
                            }
                          )}`}
                    </p>
                  </div>
                </div>

                <div className="flex flex-wrap items-start gap-2">
                  <button
                    type="button"
                    onClick={() => onEdit(course)}
                    disabled={busy}
                    className="rounded-lg border border-slate-300 px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
                  >
                    Edit
                  </button>

                  {course.status === "DRAFT" ? (
                    <button
                      type="button"
                      onClick={() => onPublish(course)}
                      disabled={busy}
                      className="rounded-lg bg-green-600 px-3 py-2 text-sm font-medium text-white hover:bg-green-700 disabled:opacity-50"
                    >
                      Publish
                    </button>
                  ) : (
                    <button
                      type="button"
                      onClick={() => onUnpublish(course)}
                      disabled={busy}
                      className="rounded-lg bg-amber-600 px-3 py-2 text-sm font-medium text-white hover:bg-amber-700 disabled:opacity-50"
                    >
                      Unpublish
                    </button>
                  )}

                  <button
                    type="button"
                    onClick={() => onDelete(course)}
                    disabled={busy}
                    className="rounded-lg bg-red-50 px-3 py-2 text-sm font-medium text-red-700 hover:bg-red-100 disabled:opacity-50"
                  >
                    Delete
                  </button>
                </div>
              </div>

              {/* Assigned faculty displayed on the course card */}
              <div className="mt-5 rounded-lg border border-slate-100 bg-slate-50 p-4">
                <h4 className="text-sm font-semibold text-slate-800">
                  Assigned Faculty
                </h4>

                {facultyState?.loading || !facultyState ? (
                  <p className="mt-2 text-sm text-slate-500">
                    Loading faculty assignments...
                  </p>
                ) : facultyState.error ? (
                  <p className="mt-2 text-sm text-red-600">
                    Unable to load assigned faculty: {facultyState.error}
                  </p>
                ) : assignedFaculty.length === 0 ? (
                  <p className="mt-2 text-sm text-slate-500">
                    No faculty assigned.
                  </p>
                ) : (
                  <div className="mt-3 flex flex-wrap gap-2">
                    {assignedFaculty.map((faculty) => (
                      <span
                        key={faculty.id}
                        className="inline-flex items-center gap-2 rounded-full border border-purple-200 bg-purple-50 px-3 py-1.5 text-xs font-medium text-purple-800"
                      >
                        <span className="h-2 w-2 rounded-full bg-purple-500" />
                        {faculty.faculty_email}
                      </span>
                    ))}
                  </div>
                )}
              </div>

              <div className="mt-4 border-t border-slate-100 pt-4">
                <button
                  type="button"
                  onClick={() => void openAssignmentDialog(course)}
                  disabled={busy}
                  className="rounded-lg bg-purple-600 px-4 py-2 text-sm font-medium text-white hover:bg-purple-700 disabled:opacity-50"
                >
                  Assign Faculty / Manage Assignments
                </button>
              </div>

              {busy && (
                <p className="mt-3 text-xs text-slate-500">
                  Processing...
                </p>
              )}
            </article>
          );
        })}
      </div>

      {/* Faculty assignment dialog */}
      {selectedCourse && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-black/50 p-4"
          onClick={(event) => {
            if (event.target === event.currentTarget) {
              setSelectedCourse(null);
            }
          }}
        >
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby="faculty-dialog-title"
            className="my-8 w-full max-w-lg rounded-2xl bg-white p-6 shadow-xl"
          >
            <div className="flex items-start justify-between gap-4">
              <div>
                <h2
                  id="faculty-dialog-title"
                  className="text-xl font-bold text-slate-900"
                >
                  Faculty Assignments
                </h2>

                <p className="mt-1 text-sm text-slate-500">
                  Course: {selectedCourse.title}
                </p>
              </div>

              <button
                type="button"
                onClick={() => setSelectedCourse(null)}
                className="rounded-lg px-3 py-1 text-xl text-slate-500 hover:bg-slate-100"
                aria-label="Close dialog"
              >
                ×
              </button>
            </div>

            {assignmentError && (
              <div
                role="alert"
                className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700"
              >
                {assignmentError}
              </div>
            )}

            {assignmentSuccess && (
              <div
                role="status"
                className="mt-4 rounded-lg bg-green-50 p-3 text-sm text-green-700"
              >
                {assignmentSuccess}
              </div>
            )}

            {loadingAssignments ? (
              <p className="py-8 text-center text-sm text-slate-500">
                Loading faculty information...
              </p>
            ) : (
              <div className="mt-6 space-y-6">
                <section>
                  <h3 className="mb-3 font-semibold text-slate-900">
                    Assign Approved Faculty
                  </h3>

                  {approvedFaculty.length === 0 ? (
                    <p className="rounded-lg bg-amber-50 p-3 text-sm text-amber-700">
                      No active, approved faculty members are available.
                    </p>
                  ) : (
                    <div className="space-y-3">
                      <select
                        value={selectedFacultyId}
                        onChange={(event) =>
                          setSelectedFacultyId(event.target.value)
                        }
                        disabled={savingAssignment}
                        className="w-full rounded-lg border border-slate-300 px-3 py-2.5 text-sm text-slate-700 outline-none focus:border-purple-500 focus:ring-2 focus:ring-purple-100"
                      >
                        <option value="">
                          Select approved faculty
                        </option>

                        {approvedFaculty.map((faculty) => {
                          const alreadyAssigned = assignments.some(
                            (assignment) =>
                              assignment.faculty_id === faculty.faculty_id
                          );

                          return (
                            <option
                              key={faculty.faculty_id}
                              value={faculty.faculty_id}
                              disabled={alreadyAssigned}
                            >
                              {faculty.faculty_email}
                              {alreadyAssigned
                                ? " (Already assigned)"
                                : ""}
                            </option>
                          );
                        })}
                      </select>

                      <button
                        type="button"
                        onClick={() => void handleAssignFaculty()}
                        disabled={!selectedFacultyId || savingAssignment}
                        className="w-full rounded-lg bg-purple-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-purple-700 disabled:cursor-not-allowed disabled:opacity-50"
                      >
                        {savingAssignment
                          ? "Processing..."
                          : "Assign Faculty"}
                      </button>
                    </div>
                  )}
                </section>

                <section>
                  <h3 className="mb-3 font-semibold text-slate-900">
                    Currently Assigned Faculty
                  </h3>

                  {assignments.length === 0 ? (
                    <p className="rounded-lg bg-slate-50 p-4 text-sm text-slate-500">
                      No faculty assigned to this course yet.
                    </p>
                  ) : (
                    <div className="space-y-3">
                      {assignments.map((assignment) => (
                        <div
                          key={assignment.id}
                          className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-200 p-3"
                        >
                          <div className="min-w-0">
                            <p className="break-all text-sm font-medium text-slate-800">
                              {assignment.faculty_email}
                            </p>

                            <p className="mt-1 text-xs text-slate-500">
                              Assigned{" "}
                              {new Date(
                                assignment.created_at
                              ).toLocaleDateString("en-IN")}
                            </p>
                          </div>

                          <button
                            type="button"
                            onClick={() =>
                              void handleUnassignFaculty(
                                assignment.faculty_id
                              )
                            }
                            disabled={savingAssignment}
                            className="rounded-lg bg-red-50 px-3 py-2 text-xs font-medium text-red-700 hover:bg-red-100 disabled:opacity-50"
                          >
                            Remove
                          </button>
                        </div>
                      ))}
                    </div>
                  )}
                </section>
              </div>
            )}

            <div className="mt-6 flex justify-end border-t border-slate-100 pt-4">
              <button
                type="button"
                onClick={() => setSelectedCourse(null)}
                className="rounded-lg border border-slate-300 px-5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
