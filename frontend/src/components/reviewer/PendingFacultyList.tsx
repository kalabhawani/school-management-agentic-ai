
"use client";

import { useCallback, useEffect, useState } from "react";

import FacultyReviewActions from "@/components/reviewer/FacultyReviewActions";
import { getPendingFacultyProfiles } from "@/services/faculty-review.service";

import type { FacultyProfileReviewItem } from "@/types/reviewer";

export default function PendingFacultyList() {
  const [profiles, setProfiles] = useState<FacultyProfileReviewItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadProfiles = useCallback(async () => {
    try {
      const result = await getPendingFacultyProfiles();
      setProfiles(result);
      setError("");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to load pending faculty profiles."
      );
    } finally {
      setLoading(false);
    }
  }, []);

 useEffect(() => {
  let isMounted = true;

  async function fetchProfiles() {
    try {
      const data = await getPendingFacultyProfiles();

      if (isMounted) {
        setProfiles(data);
      }
    } catch {
      if (isMounted) {
        setProfiles([]);
      }
    } finally {
      if (isMounted) {
        setLoading(false);
      }
    }
  }

  void fetchProfiles();

  return () => {
    isMounted = false;
  };
}, []);

  function handleRefresh() {
    setLoading(true);
    void loadProfiles();
  }

  function handleReviewSuccess(profileId: string) {
    setProfiles((current) =>
      current.filter((item) => item.profile.id !== profileId)
    );
  }

  if (loading) {
    return (
      <div className="rounded-xl bg-white p-8 shadow-sm">
        <p className="text-slate-500">
          Loading pending faculty profiles...
        </p>
      </div>
    );
  }

  return (
    <section className="mt-8">
      <div className="mb-5 flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold text-slate-900">
            Pending Faculty Reviews
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            Review and manage faculty profile submissions.
          </p>
        </div>

        <button
          type="button"
          onClick={handleRefresh}
          disabled={loading}
          className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
        >
          Refresh
        </button>
      </div>

      {error && (
        <div className="mb-5 rounded-lg border border-red-200 bg-red-50 p-4">
          <p className="text-sm text-red-700">{error}</p>
          <button
            type="button"
            onClick={handleRefresh}
            className="mt-2 text-sm font-medium text-red-700 underline"
          >
            Try again
          </button>
        </div>
      )}

      {!error && profiles.length === 0 && (
        <div className="rounded-xl border border-slate-200 bg-white p-10 text-center shadow-sm">
          <h3 className="text-lg font-semibold text-slate-800">
            No Pending Reviews
          </h3>
          <p className="mt-2 text-sm text-slate-500">
            There are currently no faculty profiles awaiting review.
          </p>
        </div>
      )}

      <div className="space-y-6">
        {profiles.map((item) => {
          const profile = item.profile;

          return (
            <article
              key={profile.id}
              className="rounded-xl bg-white p-6 shadow-sm"
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h3 className="text-lg font-bold text-slate-900">
                    {profile.full_name}
                  </h3>
                  <p className="mt-1 text-sm text-slate-500">
                    {item.faculty_email}
                  </p>
                </div>

                <span className="rounded-full bg-amber-100 px-3 py-1 text-xs font-semibold text-amber-800">
                  {profile.status}
                </span>
              </div>

              <div className="mt-6 grid gap-5 md:grid-cols-2">
                <div>
                  <p className="text-xs font-medium uppercase text-slate-400">
                    Phone
                  </p>
                  <p className="mt-1 text-sm text-slate-800">
                    {profile.phone || "Not provided"}
                  </p>
                </div>

                <div>
                  <p className="text-xs font-medium uppercase text-slate-400">
                    Qualification
                  </p>
                  <p className="mt-1 text-sm text-slate-800">
                    {profile.qualification || "Not provided"}
                  </p>
                </div>

                <div>
                  <p className="text-xs font-medium uppercase text-slate-400">
                    Experience
                  </p>
                  <p className="mt-1 text-sm text-slate-800">
                    {profile.experience || "Not provided"}
                  </p>
                </div>

                <div>
                  <p className="text-xs font-medium uppercase text-slate-400">
                    Specialization
                  </p>
                  <p className="mt-1 text-sm text-slate-800">
                    {profile.specialization || "Not provided"}
                  </p>
                </div>
              </div>

              <div className="mt-5">
                <p className="text-xs font-medium uppercase text-slate-400">
                  Bio
                </p>
                <p className="mt-2 whitespace-pre-wrap text-sm leading-6 text-slate-700">
                  {profile.bio || "No biography provided."}
                </p>
              </div>

              <FacultyReviewActions
                profileId={profile.id}
                onSuccess={() => handleReviewSuccess(profile.id)}
              />
            </article>
          );
        })}
      </div>
    </section>
  );
}
