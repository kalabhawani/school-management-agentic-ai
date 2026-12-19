"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import {
  getCurrentUser,
  logout,
} from "@/services/auth.service";

import type { User } from "@/types/auth";

export default function DashboardPage() {
  const router = useRouter();

  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let mounted = true;

    async function loadDashboard() {
      try {
        const currentUser = await getCurrentUser();

        if (mounted) {
          setUser(currentUser);
        }
      } catch {
        router.replace("/");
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
    await logout();
    router.replace("/");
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
            School Management System
          </h1>

          <p className="text-sm text-slate-500">
            Super Admin Dashboard
          </p>
        </div>

        <button
          onClick={handleLogout}
          className="rounded-lg bg-red-600 px-5 py-2 text-sm font-medium text-white hover:bg-red-700"
        >
          Logout
        </button>

      </header>

      <section className="p-8">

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

      </section>

    </main>
  );
}