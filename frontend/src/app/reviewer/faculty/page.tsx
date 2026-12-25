
import Link from "next/link";

import PendingFacultyList from "@/components/reviewer/PendingFacultyList";

export default function ReviewerFacultyPage() {
  return (
    <main className="min-h-screen bg-slate-100">

      <header className="flex flex-wrap items-center justify-between gap-4 bg-white px-8 py-5 shadow-sm">
        <div>
          <h1 className="text-xl font-bold text-slate-900">
            Training Academy
          </h1>

          <p className="text-sm text-slate-500">
            Faculty Management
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
            href="/reviewer/dashboard"
            className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
          >
            Reviewer Dashboard
          </Link>

        </div>
      </header>

      <section className="p-8">
        <div className="mx-auto max-w-7xl">

          <h2 className="mb-2 text-2xl font-bold text-slate-900">
            Faculty Management
          </h2>

          <p className="mb-6 text-sm text-slate-600">
            Review submitted faculty profiles and approve or reject
            applications.
          </p>

          <PendingFacultyList />

        </div>
      </section>

    </main>
  );
}
