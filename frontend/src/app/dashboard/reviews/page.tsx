import Link from "next/link";

const reviewSections = [
  {
    title: "Faculty Profile Reviews",
    description: "Review submitted faculty profiles and approve, request changes, or reject applications.",
    href: "/reviewer/faculty",
    action: "Open Faculty Reviews",
    tone: "border-amber-200 bg-amber-50 text-amber-800",
  },
  {
    title: "Course Approval Reviews",
    description: "Review faculty-submitted Courses and take the appropriate approval action.",
    href: "/reviewer/batches",
    action: "Open Course Reviews",
    tone: "border-purple-200 bg-purple-50 text-purple-800",
  },
];

export default function AdminReviewsPage() {
  return (
    <section className="mx-auto max-w-[1400px] space-y-6 p-4 md:p-8">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Reviews</h1>
        <p className="mt-1 text-sm text-slate-500">
          Choose the type of submission you want to review.
        </p>
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        {reviewSections.map((section) => (
          <article key={section.title} className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className={`inline-flex rounded-lg border px-3 py-1.5 text-xs font-semibold ${section.tone}`}>
              Review queue
            </div>
            <h2 className="mt-4 text-lg font-semibold text-slate-900">{section.title}</h2>
            <p className="mt-2 min-h-12 text-sm leading-6 text-slate-600">{section.description}</p>
            <Link
              href={section.href}
              className="mt-5 inline-flex rounded-lg bg-blue-700 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-blue-800"
            >
              {section.action}
            </Link>
          </article>
        ))}
      </div>

      <p className="rounded-lg border border-blue-100 bg-blue-50 p-4 text-sm text-blue-800">
        Review actions continue to use the separate Reviewer sign-in and permissions. The Admin navigation remains available on this Reviews page.
      </p>
    </section>
  );
}
