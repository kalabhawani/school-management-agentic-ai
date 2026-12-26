"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { apiRequest } from "@/lib/api";
import type {
  CreateFacultyAccountRequest,
  CreateFacultyAccountResponse,
  FacultyDirectoryItem,
  FacultyDirectoryResponse,
  FacultyProfileStatus,
} from "@/types/faculty-account";

const statusLabel: Record<FacultyProfileStatus, string> = {
  NOT_SUBMITTED: "Not submitted",
  DRAFT: "Draft",
  PENDING: "Pending review",
  APPROVED: "Approved",
  CHANGES_REQUESTED: "Changes requested",
  REJECTED: "Rejected",
};

function statusClass(status: FacultyProfileStatus) {
  if (status === "APPROVED") return "bg-green-100 text-green-800";
  if (status === "PENDING") return "bg-amber-100 text-amber-800";
  if (status === "REJECTED") return "bg-red-100 text-red-800";
  return "bg-slate-100 text-slate-700";
}

export default function AdminFacultyPage() {
  const router = useRouter();
  const [directory, setDirectory] = useState<FacultyDirectoryResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [busyId, setBusyId] = useState<string | null>(null);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [creating, setCreating] = useState(false);
  const [createError, setCreateError] = useState("");
  const [createSuccess, setCreateSuccess] = useState("");

  const load = useCallback(async () => {
    setError("");
    const result = await apiRequest<FacultyDirectoryResponse>("/api/admin/faculty/directory");
    setDirectory(result);
  }, []);

  useEffect(() => {
    let active = true;
    async function initialize() {
      try {
        const result = await apiRequest<FacultyDirectoryResponse>("/api/admin/faculty/directory");
        if (active) setDirectory(result);
      } catch {
        if (active) router.replace("/");
      } finally {
        if (active) setLoading(false);
      }
    }
    void initialize();
    return () => { active = false; };
  }, [router]);

  async function createFaculty(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setCreateError("");
    setCreateSuccess("");
    setCreating(true);
    try {
      const payload: CreateFacultyAccountRequest = {
        email: email.trim().toLowerCase(),
        password,
      };
      const response = await apiRequest<CreateFacultyAccountResponse>(
        "/api/admin/faculty",
        { method: "POST", body: JSON.stringify(payload) },
      );
      setCreateSuccess(`Faculty account created for ${response.email}. The faculty member must submit their profile for approval.`);
      setEmail("");
      setPassword("");
      await load();
    } catch (err) {
      setCreateError(err instanceof Error ? err.message : "Unable to create faculty account.");
    } finally {
      setCreating(false);
    }
  }

  async function deactivate(faculty: FacultyDirectoryItem) {
    const displayName = faculty.profile?.full_name || faculty.faculty_email;
    if (!window.confirm(
      `Deactivate ${displayName}? They will no longer be able to sign in. Their Courses and history will be retained.`
    )) return;

    setBusyId(faculty.faculty_id);
    setError("");
    try {
      await apiRequest(`/api/admin/faculty/${faculty.faculty_id}`, { method: "DELETE" });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to deactivate faculty.");
    } finally {
      setBusyId(null);
    }
  }

  if (loading) {
    return <main className="flex min-h-screen items-center justify-center text-slate-500">Loading faculty...</main>;
  }

  return (
    <main className="min-h-screen bg-slate-100 px-4 py-8 md:px-8">
      <div className="mx-auto max-w-7xl space-y-6">
        <header className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <Link href="/dashboard" className="text-sm font-medium text-blue-600 hover:underline">← Back to Dashboard</Link>
            <h1 className="mt-3 text-2xl font-bold text-slate-900">Faculty Management</h1>
            <p className="mt-1 text-sm text-slate-500">Faculty accounts, profile status and Courses created by each faculty member.</p>
          </div>

        </header>

        <section className="rounded-xl bg-white p-5 shadow-sm">
          <div className="mb-4">
            <h2 className="text-lg font-semibold text-slate-900">Create Faculty Account</h2>
            <p className="mt-1 text-sm text-slate-500">Create login credentials. Faculty will complete their profile after signing in.</p>
          </div>
          <form onSubmit={createFaculty} className="grid gap-4 md:grid-cols-[1fr_1fr_auto] md:items-end">
            <div>
              <label htmlFor="faculty-email" className="mb-1.5 block text-sm font-medium text-slate-700">Faculty email</label>
              <input id="faculty-email" type="email" required autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} disabled={creating} placeholder="faculty@example.com" className="w-full rounded-lg border border-slate-300 px-3 py-2.5 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100 disabled:bg-slate-100" />
            </div>
            <div>
              <label htmlFor="faculty-password" className="mb-1.5 block text-sm font-medium text-slate-700">Initial password</label>
              <input id="faculty-password" type="password" required minLength={8} autoComplete="new-password" value={password} onChange={(event) => setPassword(event.target.value)} disabled={creating} placeholder="At least 8 characters" className="w-full rounded-lg border border-slate-300 px-3 py-2.5 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100 disabled:bg-slate-100" />
            </div>
            <button type="submit" disabled={creating} className="rounded-lg bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50">{creating ? "Creating..." : "Create Faculty"}</button>
          </form>
          {createError && <p role="alert" className="mt-3 rounded-lg bg-red-50 p-3 text-sm text-red-700">{createError}</p>}
          {createSuccess && <p role="status" className="mt-3 rounded-lg bg-green-50 p-3 text-sm text-green-700">{createSuccess}</p>}
        </section>

        {error && <div role="alert" className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">{error}</div>}

        {directory && (
          <>
            <section className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {[
                ["Total faculty", directory.total_faculty],
                ["Approved", directory.approved],
                ["Pending review", directory.pending],
                ["Not submitted", directory.not_submitted],
              ].map(([label, value]) => (
                <div key={label} className="rounded-xl bg-white p-5 shadow-sm">
                  <p className="text-sm text-slate-500">{label}</p>
                  <p className="mt-2 text-2xl font-bold text-slate-900">{value}</p>
                </div>
              ))}
            </section>

            <section className="overflow-hidden rounded-xl bg-white shadow-sm">
              <div className="border-b border-slate-200 px-5 py-4">
                <h2 className="font-semibold text-slate-900">Faculty directory</h2>
              </div>
              {directory.items.length === 0 ? (
                <p className="p-8 text-center text-sm text-slate-500">No faculty accounts have been created yet.</p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full min-w-[850px] text-left text-sm">
                    <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                      <tr>
                        <th className="px-5 py-3">Faculty</th>
                        <th className="px-5 py-3">Profile status</th>
                        <th className="px-5 py-3">Account</th>
                        <th className="px-5 py-3">Created</th>
                        <th className="px-5 py-3 text-right">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {directory.items.map((faculty) => (
                        <tr key={faculty.faculty_id}>
                          <td className="px-5 py-4">
                            <p className="font-semibold text-slate-900">{faculty.profile?.full_name || faculty.faculty_email}</p>
                            {faculty.profile?.full_name ? (
                              <p className="mt-1 text-xs text-slate-500">{faculty.faculty_email}</p>
                            ) : (
                              <p className="mt-1 text-xs text-amber-700">Name not added yet</p>
                            )}
                          </td>
                          <td className="px-5 py-4">
                            <span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${statusClass(faculty.profile_status)}`}>
                              {statusLabel[faculty.profile_status]}
                            </span>
                          </td>
                          <td className="px-5 py-4">
                            <span className={faculty.account_is_active ? "text-green-700" : "text-red-700"}>
                              {faculty.account_is_active ? "Active" : "Deactivated"}
                            </span>
                          </td>
                          <td className="px-5 py-4 text-slate-600">{new Date(faculty.account_created_at).toLocaleDateString()}</td>
                          <td className="px-5 py-4">
                            <div className="flex justify-end gap-3">
                              <Link href={`/dashboard/faculty/${faculty.faculty_id}`} className="font-semibold text-blue-600 hover:underline">View details</Link>
                              {faculty.account_is_active && (
                                <button type="button" disabled={busyId === faculty.faculty_id} onClick={() => void deactivate(faculty)} className="font-semibold text-red-600 hover:underline disabled:opacity-50">
                                  {busyId === faculty.faculty_id ? "Deactivating..." : "Deactivate"}
                                </button>
                              )}
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
          </>
        )}
      </div>
    </main>
  );
}
