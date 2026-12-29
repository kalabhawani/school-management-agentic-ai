
"use client";

import { useState } from "react";

import type {
  Course,
  CourseCreate,
} from "@/types/course";

interface Props {
  course?: Course | null;
  submitting: boolean;
  onSubmit: (data: CourseCreate) => Promise<void>;
  onCancel?: () => void;
}

const initialForm: CourseCreate = {
  title: "",
  description: "",
  category: "",
  price: "0.00",
  thumbnail_url: null,
  banner_url: null,
};

export default function AdminCourseForm({
  course,
  submitting,
  onSubmit,
  onCancel,
}: Props) {
  const [form, setForm] = useState<CourseCreate>(() =>
    course
      ? {
          title: course.title,
          description: course.description,
          category: course.category,
          price: String(course.price),
          thumbnail_url: course.thumbnail_url,
          banner_url: course.banner_url,
        }
      : initialForm
  );

  function updateField(
    field: keyof CourseCreate,
    value: string
  ) {
    setForm((current) => ({
      ...current,
      [field]:
        field === "thumbnail_url" || field === "banner_url"
          ? value || null
          : value,
    }));
  }

  async function handleSubmit(
    event: React.FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    await onSubmit({
      ...form,
      title: form.title.trim(),
      description: form.description.trim(),
      category: form.category.trim(),
      price: form.price.trim(),
    });
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="space-y-5 rounded-xl border border-slate-200 bg-white p-6 shadow-sm"
    >
      <div>
        <h2 className="text-xl font-bold text-slate-900">
          {course ? "Edit Exam" : "Create New Exam"}
        </h2>

        <p className="mt-1 text-sm text-slate-500">
          Add exam information for Career Luv students.
        </p>
      </div>

      <div>
        <label className="mb-2 block text-sm font-medium text-slate-700">
          Exam Title
        </label>

        <input
          required
          minLength={3}
          maxLength={200}
          value={form.title}
          onChange={(event) =>
            updateField("title", event.target.value)
          }
          placeholder="e.g. RAS Exam"
          className="w-full rounded-lg border border-slate-300 px-4 py-3 text-sm outline-none focus:border-blue-500"
        />
      </div>

      <div>
        <label className="mb-2 block text-sm font-medium text-slate-700">
          Category
        </label>

        <select
          required
          value={form.category}
          onChange={(event) =>
            updateField("category", event.target.value)
          }
          className="w-full rounded-lg border border-slate-300 bg-white px-4 py-3 text-sm outline-none focus:border-blue-500"
        >
          <option value="">Select category</option>
          <option value="RAS Exam">RAS Exam</option>
          <option value="UPSC Exam">UPSC Exam</option>
          <option value="Bank Exam">Bank Exam</option>
          <option value="Railway Exam">Railway Exam</option>
          <option value="SSC Exam">SSC Exam</option>
          <option value="Lab Attendant">Lab Attendant</option>
          <option value="Foundation">Foundation</option>
          <option value="Police Exams">Police Exams</option>
          <option value="Clerk/LDC">Clerk/LDC</option>
          <option value="CET">CET</option>
          <option value="Commerce">Commerce</option>
          <option value="Computer">Computer</option>
          <option value="Patwar & VDO">Patwar & VDO</option>
          <option value="Lab Assistant">Lab Assistant</option>
          <option value="4th Grade & Driver">4th Grade & Driver</option>
          <option value="Current Affairs">Current Affairs</option>
          <option value="Judiciary">Judiciary</option>
          <option value="Safai Karamchari">Safai Karamchari</option>
          <option value="General">General</option>
          <option value="Free content">Free content</option>
          <option value="Other Exams">Other Exams</option>
        </select>
      </div>

      <div>
        <label className="mb-2 block text-sm font-medium text-slate-700">
          Description
        </label>

        <textarea
          required
          rows={5}
          value={form.description}
          onChange={(event) =>
            updateField("description", event.target.value)
          }
          placeholder="Describe the exam..."
          className="w-full rounded-lg border border-slate-300 px-4 py-3 text-sm outline-none focus:border-blue-500"
        />
      </div>

      <div>
        <label className="mb-2 block text-sm font-medium text-slate-700">
          Exam Price (₹)
        </label>

        <input
          type="number"
          required
          min="0"
          step="0.01"
          value={form.price}
          onChange={(event) =>
            updateField("price", event.target.value)
          }
          className="w-full rounded-lg border border-slate-300 px-4 py-3 text-sm outline-none focus:border-blue-500"
        />

        <p className="mt-1 text-xs text-slate-500">
          Enter 0 for a free exam.
        </p>
      </div>

      <div>
        <label className="mb-2 block text-sm font-medium text-slate-700">
          Exam Banner Image URL (Optional)
        </label>

        <input
          type="url"
          value={form.banner_url ?? ""}
          onChange={(event) =>
            updateField("banner_url", event.target.value)
          }
          placeholder="https://example.com/ras-exam-banner.jpg"
          className="w-full rounded-lg border border-slate-300 px-4 py-3 text-sm outline-none focus:border-blue-500"
        />
        <p className="mt-1 text-xs text-slate-500">
          Use a wide landscape image. This banner appears in the student app home-page slider.
        </p>
        {form.banner_url && (
          <div className="mt-3 overflow-hidden rounded-lg border border-slate-200">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={form.banner_url}
              alt="Exam banner preview"
              className="h-36 w-full object-cover"
            />
          </div>
        )}
      </div>

      <div className="flex flex-wrap gap-3">
        <button
          type="submit"
          disabled={submitting}
          className="rounded-lg bg-blue-600 px-6 py-3 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-60"
        >
          {submitting
            ? "Saving..."
            : course
              ? "Update Exam"
              : "Create Exam"}
        </button>

        {course && onCancel && (
          <button
            type="button"
            onClick={onCancel}
            disabled={submitting}
            className="rounded-lg border border-slate-300 px-6 py-3 text-sm font-semibold text-slate-700 hover:bg-slate-50"
          >
            Cancel
          </button>
        )}
      </div>
    </form>
  );
}
