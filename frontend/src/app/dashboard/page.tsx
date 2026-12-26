
"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";

import {
  getCurrentUser,
  logout,
} from "@/services/auth.service";

import type { User } from "@/types/auth";

export default function DashboardPage() {
  const router = useRouter();

  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [isLoggingOut, setIsLoggingOut] = useState(false);

  useEffect(() => {
    let mounted = true;

    async function loadDashboard() {
      try {
        const currentUser = await getCurrentUser();

        if (mounted) {
          setUser(currentUser);
        }
      } catch {
        if (mounted) {
          router.replace("/");
        }
      } finally {
        if (mounted) {
          setLoading(false);
        }
      }
    }

    loadDashboard();

    return () => {
      mounted = false;
    };
  }, [router]);

  async function handleLogout() {
    if (isLoggingOut) return;

    setIsLoggingOut(true);

    try {
      await logout();
      router.replace("/");
    } catch (error) {
      console.error("Logout failed:", error);

      setIsLoggingOut(false);
    }
  }

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <p className="text-slate-500">
          Loading dashboard...
        </p>
      </div>
    );
  }

  if (!user) {
    return null;
  }

  return (
    <main className="min-h-screen bg-slate-100">
      <header className="flex items-center justify-between bg-white px-8 py-5 shadow-sm">
        <div>
          <h1 className="text-xl font-bold text-slate-900">
            Career Luv
          </h1>

          <p className="text-sm text-slate-500">
            Super Admin Dashboard
          </p>
        </div>

        <button
          type="button"
          onClick={handleLogout}
          disabled={isLoggingOut}
          className="rounded-lg bg-red-600 px-5 py-2 text-sm font-medium text-white transition-colors hover:bg-red-700 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {isLoggingOut ? "Logging out..." : "Logout"}
        </button>
      </header>

      <section className="space-y-8 p-8">
        <div className="rounded-xl bg-white p-8 shadow-sm">
          <h2 className="text-2xl font-bold text-slate-900">
            Welcome, Super Admin!
          </h2>

          <p className="mt-2 text-slate-500">
            Authentication successful.
          </p>

          <div className="mt-8 grid gap-4 md:grid-cols-3">
            <div className="rounded-lg bg-blue-50 p-5">
              <p className="text-sm text-slate-500">
                Logged-in User
              </p>

              <p className="mt-2 font-semibold text-slate-900">
                {user.email}
              </p>
            </div>

            <div className="rounded-lg bg-green-50 p-5">
              <p className="text-sm text-slate-500">
                User Role
              </p>

              <p className="mt-2 font-semibold text-slate-900">
                {user.role}
              </p>
            </div>

            <div className="rounded-lg bg-purple-50 p-5">
              <p className="text-sm text-slate-500">
                Account Status
              </p>

              <p className="mt-2 font-semibold text-slate-900">
                {user.is_active ? "Active" : "Inactive"}
              </p>
            </div>
          </div>
        </div>

        <div className="rounded-xl bg-white p-8 shadow-sm">
          <div className="mb-6">
            <h2 className="text-xl font-bold text-slate-900">
              Faculty Management
            </h2>

            <p className="mt-2 text-sm text-slate-500">
              Create faculty accounts, review applications,
              and manage faculty approvals.
            </p>
          </div>

          <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-2">

            <div className="mb-6 rounded-xl border border-purple-200 bg-purple-50 p-6">

              <h3 className="text-lg font-semibold text-slate-900">
                Exam Management
              </h3>

              <p className="mt-2 text-sm text-slate-600">
                Create courses, manage course details, and publish
                courses for students.
              </p>

              <Link
                href="/dashboard/courses"
                className="mt-5 inline-block rounded-lg bg-purple-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-purple-700"
              >
                Manage Exams
              </Link>
            </div>


            <div className="mb-6 rounded-xl border border-indigo-200 bg-indigo-50 p-6">
              <h3 className="text-lg font-semibold text-slate-900">
                Faculty Directory
              </h3>
              <p className="mt-2 text-sm text-slate-600">
                View faculty profiles, inspect Courses they created, and deactivate faculty accounts.
              </p>
              <Link
                href="/dashboard/faculty"
                className="mt-5 inline-block rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-indigo-700"
              >
                Manage Faculty
              </Link>
            </div>

            <div className="mb-6 rounded-xl border border-green-200 bg-green-50 p-6">
              <h3 className="text-lg font-semibold text-slate-900">
                Create Faculty Account
              </h3>

              <p className="mt-2 text-sm text-slate-600">
                Create faculty login credentials using their
                email and an initial password.
              </p>

              <Link
                href="/dashboard/faculty/create"
                className="mt-5 inline-block rounded-lg bg-green-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-green-700"
              >
                Create Faculty
              </Link>
            </div>

          </div>

          <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">

            <div className="rounded-xl border border-blue-200 bg-blue-50 p-6">
              <h3 className="text-lg font-semibold text-slate-900">
                Reviewer Dashboard
              </h3>

              <p className="mt-2 text-sm text-slate-600">
                Access the separate faculty reviewer dashboard.
              </p>

              <Link
                href="/reviewer/dashboard"
                className="mt-5 inline-block rounded-lg bg-blue-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-blue-700"
              >
                Open Reviewer Dashboard
              </Link>
            </div>


            <div className="rounded-xl border border-amber-200 bg-amber-50 p-6">
              <h3 className="text-lg font-semibold text-slate-900">
                Faculty Review
              </h3>

              <p className="mt-2 text-sm text-slate-600">
                View submitted faculty profiles and approve
                or reject applications.
              </p>

              <Link
                href="/reviewer/faculty"
                className="mt-5 inline-block rounded-lg bg-amber-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-amber-700"
              >
                Open Faculty Reviews
              </Link>
            </div>

           
            <div className="rounded-xl border border-purple-200 bg-purple-50 p-6">
              <h3 className="text-lg font-semibold text-slate-900">
                Course Reviews
              </h3>

              <p className="mt-2 text-sm text-slate-600">
                Review courses submitted by faculty and approve,
                reject, or request changes.
              </p>

              <Link
                href="/reviewer/batches"
                className="mt-5 inline-block rounded-lg bg-purple-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-purple-700"
              >
                Open Course Reviews
              </Link>
            </div>

          </div>
        </div>
      </section>
    </main>
  );
}
