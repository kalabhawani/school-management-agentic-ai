
import { Suspense } from "react";

interface FacultyDetailPageProps {
  params: Promise<{
    facultyId: string;
  }>;
}

async function FacultyDetailContent({
  params,
}: FacultyDetailPageProps) {
  const { facultyId } = await params;

  return (
    <main className="min-h-screen bg-slate-100 p-8">
      <div className="mx-auto max-w-7xl">
        <h1 className="text-2xl font-bold text-slate-900">
          Faculty Profile Review
        </h1>

        <p className="mt-2 text-slate-600">
          Faculty Profile ID: {facultyId}
        </p>
      </div>
    </main>
  );
}

export default function FacultyDetailPage(
  props: FacultyDetailPageProps,
) {
  return (
    <Suspense
      fallback={
        <main className="min-h-screen bg-slate-100 p-8">
          Loading faculty profile...
        </main>
      }
    >
      <FacultyDetailContent {...props} />
    </Suspense>
  );
}
