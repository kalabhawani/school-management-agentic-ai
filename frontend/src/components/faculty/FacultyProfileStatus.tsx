
import type { FacultyProfile } from "@/types/faculty";

interface Props {
  profile: FacultyProfile;
}

const statusStyles: Record<string, string> = {
  DRAFT: "bg-gray-100 text-gray-700",
  PENDING: "bg-yellow-100 text-yellow-800",
  APPROVED: "bg-green-100 text-green-800",
  CHANGES_REQUESTED: "bg-orange-100 text-orange-800",
  REJECTED: "bg-red-100 text-red-800",
};

const statusLabels: Record<string, string> = {
  DRAFT: "Draft",
  PENDING: "Pending Review",
  APPROVED: "Approved",
  CHANGES_REQUESTED: "Changes Requested",
  REJECTED: "Rejected",
};

export default function FacultyProfileStatus({
  profile,
}: Props) {
  const status = profile.status;

  return (
    <section className="mb-6 rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-gray-900">
            Profile Review Status
          </h2>

          <p className="mt-1 text-sm text-gray-500">
            Track the review progress of your faculty profile.
          </p>
        </div>

        <span
          className={`rounded-full px-4 py-2 text-sm font-semibold ${
            statusStyles[status] ?? statusStyles.DRAFT
          }`}
        >
          {statusLabels[status] ?? status}
        </span>
      </div>

      {status === "DRAFT" && (
        <p className="mt-5 text-sm text-gray-600">
          Your profile is saved as a draft. Complete your
          information and submit it for review.
        </p>
      )}

      {status === "PENDING" && (
        <p className="mt-5 text-sm text-yellow-800">
          Your profile has been submitted successfully and
          is waiting for reviewer approval.
        </p>
      )}

      {status === "APPROVED" && (
        <p className="mt-5 text-sm text-green-700">
          Congratulations! Your faculty profile has been
          approved.
        </p>
      )}

      {status === "CHANGES_REQUESTED" && (
        <div className="mt-5 rounded-lg bg-orange-50 p-4">
          <h3 className="font-semibold text-orange-900">
            Changes requested by reviewer
          </h3>

          <p className="mt-2 whitespace-pre-wrap text-sm text-orange-800">
            {profile.review_comment ||
              "Please update your profile and resubmit it."}
          </p>

          <p className="mt-3 text-sm text-orange-800">
            You can edit your profile and submit it again.
          </p>
        </div>
      )}

      {status === "REJECTED" && (
        <div className="mt-5 rounded-lg bg-red-50 p-4">
          <h3 className="font-semibold text-red-900">
            Profile rejected
          </h3>

          <p className="mt-2 whitespace-pre-wrap text-sm text-red-800">
            {profile.rejection_reason ||
              "Your profile was rejected. Please contact the administrator for clarification."}
          </p>
        </div>
      )}

      {profile.reviewed_at && (
        <p className="mt-4 text-xs text-gray-500">
          Last reviewed:{" "}
          {new Date(profile.reviewed_at).toLocaleString()}
        </p>
      )}
    </section>
  );
}
