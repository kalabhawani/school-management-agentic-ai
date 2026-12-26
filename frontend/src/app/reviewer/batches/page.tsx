
"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";

import {
  getCurrentReviewer,
  reviewerLogout,
} from "@/services/reviewer-auth.service";

import type { ReviewerUser } from "@/types/reviewer";

import PendingBatchList from "@/components/reviewer/PendingBatchList";
import CourseMaterialReview from "@/components/reviewer/CourseMaterialReview";

export default function ReviewerBatchesPage() {
  const router = useRouter();

  const [reviewer, setReviewer] = useState<ReviewerUser | null>(null);
  const [loading, setLoading] = useState(true);
  const [loggingOut, setLoggingOut] = useState(false);

  useEffect(() => {
    let mounted = true;

    async function restoreSession() {
      try {
        const currentReviewer = await getCurrentReviewer();

        if (mounted) {
          setReviewer(currentReviewer);
        }
      } catch {
        if (mounted) {
          router.replace("/reviewer/login");
        }
      } finally {
        if (mounted) {
          setLoading(false);
        }
      }
    }

    void restoreSession();

    return () => {
      mounted = false;
    };
  }, [router]);

  async function handleLogout() {
    setLoggingOut(true);

    try {
      await reviewerLogout();
    } finally {
      router.replace("/reviewer/login");
    }
  }

  if (loading) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-slate-100">
        <p className="text-slate-500">
          Restoring reviewer session...
        </p>
      </main>
    );
  }

  if (!reviewer) {
    return null;
  }

  return (
    <main className="min-h-screen bg-slate-100">
      <header className="flex flex-wrap items-center justify-between gap-4 bg-white px-8 py-5 shadow-sm">
        <div>
          <h1 className="text-xl font-bold text-slate-900">
            Career Luv
          </h1>

          <p className="text-sm text-slate-500">
            Batch Review Management
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <Link
            href="/reviewer/dashboard"
            className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
          >
            Reviewer Dashboard
          </Link>

          <Link
            href="/reviewer/faculty"
            className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
          >
            Faculty Reviews
          </Link>

          <button
            type="button"
            onClick={handleLogout}
            disabled={loggingOut}
            className="rounded-lg bg-red-600 px-5 py-2 text-sm font-medium text-white hover:bg-red-700 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loggingOut ? "Logging out..." : "Logout"}
          </button>
        </div>
      </header>

      <section className="mx-auto max-w-7xl space-y-6 p-8">
        <div className="rounded-xl bg-white p-6 shadow-sm">
          <h2 className="text-2xl font-bold text-slate-900">
            Course Reviews
          </h2>

          <p className="mt-2 text-sm text-slate-600">
            Review faculty-submitted batches, inspect their details,
            and approve, reject, or request changes.
          </p>

          <p className="mt-3 text-sm text-slate-500">
            Logged in as {reviewer.email} ({reviewer.role})
          </p>
        </div>

        <PendingBatchList />
        <CourseMaterialReview />
      </section>
    </main>
  );
}
