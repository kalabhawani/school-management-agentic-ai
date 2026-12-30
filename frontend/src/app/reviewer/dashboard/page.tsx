
"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import Image from "next/image";

import {
  getCurrentReviewer,
  reviewerLogout,
} from "@/services/reviewer-auth.service";

import type { ReviewerUser } from "@/types/reviewer";
import PendingFacultyList from "@/components/reviewer/PendingFacultyList";

export default function ReviewerDashboardPage() {
  const router = useRouter();

  const [reviewer, setReviewer] = useState<ReviewerUser | null>(null);
  const [loading, setLoading] = useState(true);
  const [loggingOut, setLoggingOut] = useState(false);

  useEffect(() => {
    let mounted = true;

    async function restoreReviewerSession() {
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

    restoreReviewerSession();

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
      <div className="flex min-h-screen items-center justify-center">
        <p className="text-slate-500">
          Restoring reviewer session...
        </p>
      </div>
    );
  }

  if (!reviewer) {
    return null;
  }

  return (
    <main className="min-h-screen bg-slate-100">

      <header className="flex flex-wrap items-center justify-between gap-4 bg-white px-8 py-5 shadow-sm">
        <div>
          <Image src="/brand/logo.webp" alt="Luv" width={128} height={56} priority className="h-12 w-32 object-contain object-left" />

          <p className="text-sm text-slate-500">
            Faculty Reviewer Dashboard
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <Link
            href="/dashboard"
            className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
          >
            ← Admin Dashboard
          </Link>

          <Link
            href="/reviewer/faculty"
            className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
          >
            Faculty Reviews
          </Link>

          <Link
            href="/reviewer/batches"
            className="rounded-lg bg-purple-600 px-4 py-2 text-sm font-medium text-white hover:bg-purple-700"
          >
            Course Reviews
          </Link>

          <Link
            href="/reviewer/materials"
            className="rounded-lg bg-emerald-600 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-700"
          >
            Storage Management
          </Link>

          <button
            onClick={handleLogout}
            disabled={loggingOut}
            className="rounded-lg bg-red-600 px-5 py-2 text-sm font-medium text-white hover:bg-red-700 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loggingOut ? "Logging out..." : "Logout"}
          </button>
        </div>
      </header>

      <section className="space-y-8 p-8">

        <div className="rounded-xl bg-white p-8 shadow-sm">
          <h2 className="text-2xl font-bold text-slate-900">
            Welcome, Reviewer!
          </h2>

          <p className="mt-2 text-slate-500">
            Your reviewer session is active.
          </p>

          <div className="mt-8 grid gap-4 md:grid-cols-3">

            <div className="rounded-lg bg-blue-50 p-5">
              <p className="text-sm text-slate-500">
                Logged-in User
              </p>

              <p className="mt-2 font-semibold text-slate-900">
                {reviewer.email}
              </p>
            </div>

            <div className="rounded-lg bg-green-50 p-5">
              <p className="text-sm text-slate-500">
                Reviewer Role
              </p>

              <p className="mt-2 font-semibold text-slate-900">
                {reviewer.role}
              </p>
            </div>

            <div className="rounded-lg bg-purple-50 p-5">
              <p className="text-sm text-slate-500">
                Account Status
              </p>

              <p className="mt-2 font-semibold text-slate-900">
                {reviewer.is_active ? "Active" : "Inactive"}
              </p>
            </div>

          </div>
        </div>

        <PendingFacultyList />

      </section>
    </main>
  );
}
