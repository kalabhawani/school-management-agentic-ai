
"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import FacultyProfileForm from "@/components/faculty/FacultyProfileForm";
import FacultyProfileStatus from "@/components/faculty/FacultyProfileStatus";

import {
  getFacultyProfile,
  submitFacultyProfile,
} from "@/services/faculty-profile.service";

import type { FacultyProfile } from "@/types/faculty";
import { facultyLogout } from "@/services/faculty-auth.service";

export default function FacultyProfilePage() {
  const [profile, setProfile] = useState<FacultyProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [loggingOut, setLoggingOut] = useState(false);

  const router = useRouter();

  async function handleLogout() {
    setLoggingOut(true);

    try {
      await facultyLogout();
    } catch (error) {
      console.error("Faculty logout failed:", error);
    } finally {
      setLoggingOut(false);
      router.replace("/faculty/login");
      router.refresh();
    }
  }

  useEffect(() => {
    let active = true;

    getFacultyProfile()
      .then((result) => {
        if (active) {
          setProfile(result);
        }
      })
      .catch((err: unknown) => {
        if (!active) return;

        if (
          err instanceof Error &&
          err.message === "Faculty profile not found"
        ) {
          setProfile(null);
        } else {
          setError(
            err instanceof Error
              ? err.message
              : "Unable to load faculty profile."
          );
        }
      })
      .finally(() => {
        if (active) {
          setLoading(false);
        }
      });

    return () => {
      active = false;
    };
  }, []);

  async function handleSubmitForReview() {
    setError("");
    setSuccess("");
    setSubmitting(true);

    try {
      const updatedProfile = await submitFacultyProfile();

      setProfile(updatedProfile);
      setSuccess("Your profile has been submitted for review.");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to submit profile."
      );
    } finally {
      setSubmitting(false);
    }
  }

  const canSubmit =
    profile?.status === "DRAFT" ||
    profile?.status === "CHANGES_REQUESTED";

  if (loading) {
    return (
      <main className="flex min-h-screen items-center justify-center">
        <p className="text-gray-600">Loading faculty profile...</p>
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-gray-50 px-4 py-10">
      <div className="mx-auto max-w-3xl">
        <header className="mb-8 flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">
              Faculty Profile
            </h1>

            <p className="mt-2 text-sm text-gray-600">
              Manage your professional information and profile
              approval status.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <Link
              href="/faculty/courses"
              className="rounded-lg bg-blue-600 px-5 py-2.5 font-semibold text-white hover:bg-blue-700"
            >
              My Assigned Courses
            </Link>

            <button
              type="button"
              onClick={handleLogout}
              disabled={loggingOut}
              className="rounded-lg bg-red-600 px-5 py-2.5 font-semibold text-white hover:bg-red-700 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {loggingOut ? "Logging out..." : "Logout"}
            </button>
          </div>
        </header>

        {error && (
          <div
            role="alert"
            className="mb-6 rounded-lg bg-red-50 p-4 text-sm text-red-700"
          >
            {error}
          </div>
        )}

        {success && (
          <div
            role="status"
            className="mb-6 rounded-lg bg-green-50 p-4 text-sm text-green-700"
          >
            {success}
          </div>
        )}

        {profile && <FacultyProfileStatus profile={profile} />}

        <FacultyProfileForm
          profile={profile}
          onSaved={(savedProfile) => {
            setProfile(savedProfile);
            setError("");
            setSuccess("Profile saved successfully.");
          }}
        />

        {profile && canSubmit && (
          <section className="mt-6 rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
            <h2 className="text-lg font-semibold text-gray-900">
              Submit for Review
            </h2>

            <p className="mt-2 text-sm text-gray-600">
              Once submitted, your profile will be sent to the
              reviewer. You will not be able to edit it while it
              is pending review.
            </p>

            <button
              type="button"
              onClick={handleSubmitForReview}
              disabled={submitting}
              className="mt-5 rounded-lg bg-green-600 px-6 py-3 font-semibold text-white hover:bg-green-700 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {submitting
                ? "Submitting..."
                : "Submit Profile for Review"}
            </button>
          </section>
        )}
      </div>
    </main>
  );
}
