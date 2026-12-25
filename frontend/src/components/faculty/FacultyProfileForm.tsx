
"use client";

import { useState, type FormEvent } from "react";

import {
  createFacultyProfile,
  updateFacultyProfile,
} from "@/services/faculty-profile.service";

import type {
  FacultyProfile,
  FacultyProfileCreate,
  FacultyProfileUpdate,
} from "@/types/faculty";

interface Props {
  profile: FacultyProfile | null;
  onSaved: (profile: FacultyProfile) => void;
}

interface FormData {
  full_name: string;
  phone: string;
  qualification: string;
  experience: string;
  specialization: string;
  bio: string;
}

export default function FacultyProfileForm({
  profile,
  onSaved,
}: Props) {
  const [formData, setFormData] = useState<FormData>({
    full_name: profile?.full_name ?? "",
    phone: profile?.phone ?? "",
    qualification: profile?.qualification ?? "",
    experience: profile?.experience ?? "",
    specialization: profile?.specialization ?? "",
    bio: profile?.bio ?? "",
  });

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const editable =
    !profile ||
    profile.status === "DRAFT" ||
    profile.status === "CHANGES_REQUESTED";

  function handleChange(
    field: keyof FormData,
    value: string
  ) {
    setFormData((previous) => ({
      ...previous,
      [field]: value,
    }));
  }

  async function handleSubmit(
    event: FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    setError("");
    setSuccess("");
    setLoading(true);

    try {
      const payload: FacultyProfileCreate = {
        full_name: formData.full_name.trim(),
        phone: formData.phone.trim() || null,
        qualification: formData.qualification.trim() || null,
        experience: formData.experience.trim() || null,
        specialization: formData.specialization.trim() || null,
        bio: formData.bio.trim() || null,
      };

      let savedProfile: FacultyProfile;

      if (profile) {
        const updatePayload: FacultyProfileUpdate = payload;

        savedProfile = await updateFacultyProfile(
          updatePayload
        );
      } else {
        savedProfile = await createFacultyProfile(payload);
      }

      onSaved(savedProfile);
      setSuccess("Profile saved successfully.");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to save profile."
      );
    } finally {
      setLoading(false);
    }
  }

  const fields: {
    name: keyof FormData;
    label: string;
    placeholder: string;
  }[] = [
    {
      name: "full_name",
      label: "Full Name",
      placeholder: "Enter your full name",
    },
    {
      name: "phone",
      label: "Phone Number",
      placeholder: "Enter your phone number",
    },
    {
      name: "qualification",
      label: "Qualification",
      placeholder: "e.g. M.Sc, B.Ed, Ph.D",
    },
    {
      name: "experience",
      label: "Experience",
      placeholder: "e.g. 5 years of teaching experience",
    },
    {
      name: "specialization",
      label: "Specialization",
      placeholder: "Enter your subject specialization",
    },
  ];

  if (!editable) {
    return (
      <section className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
        <h2 className="text-lg font-semibold text-gray-900">
          Faculty Profile
        </h2>

        <p className="mt-2 text-sm text-gray-600">
          Your profile cannot be edited while its status is{" "}
          {profile?.status.replaceAll("_", " ").toLowerCase()}.
        </p>

        <div className="mt-5 space-y-4">
          {fields.map((field) => (
            <div key={field.name}>
              <p className="text-sm font-medium text-gray-500">
                {field.label}
              </p>
              <p className="mt-1 text-gray-900">
                {profile?.[field.name] || "Not provided"}
              </p>
            </div>
          ))}

          <div>
            <p className="text-sm font-medium text-gray-500">
              Bio
            </p>
            <p className="mt-1 whitespace-pre-wrap text-gray-900">
              {profile?.bio || "Not provided"}
            </p>
          </div>
        </div>
      </section>
    );
  }

  return (
    <section className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
      <div className="mb-6">
        <h2 className="text-lg font-semibold text-gray-900">
          {profile ? "Edit Faculty Profile" : "Create Faculty Profile"}
        </h2>

        <p className="mt-1 text-sm text-gray-500">
          Provide your professional and academic information.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-5">
        {fields.map((field) => (
          <div key={field.name}>
            <label
              htmlFor={field.name}
              className="mb-2 block text-sm font-medium text-gray-700"
            >
              {field.label}
              {field.name === "full_name" && (
                <span className="text-red-600"> *</span>
              )}
            </label>

            <input
              id={field.name}
              type="text"
              required={field.name === "full_name"}
              value={formData[field.name]}
              onChange={(event) =>
                handleChange(field.name, event.target.value)
              }
              placeholder={field.placeholder}
              className="w-full rounded-lg border border-gray-300 px-4 py-3 text-gray-900 outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
            />
          </div>
        ))}

        <div>
          <label
            htmlFor="bio"
            className="mb-2 block text-sm font-medium text-gray-700"
          >
            Professional Bio
          </label>

          <textarea
            id="bio"
            rows={5}
            value={formData.bio}
            onChange={(event) =>
              handleChange("bio", event.target.value)
            }
            placeholder="Tell us about your teaching experience and professional background."
            className="w-full rounded-lg border border-gray-300 px-4 py-3 text-gray-900 outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
          />
        </div>

        {error && (
          <div
            role="alert"
            className="rounded-lg bg-red-50 p-3 text-sm text-red-700"
          >
            {error}
          </div>
        )}

        {success && (
          <div
            role="status"
            className="rounded-lg bg-green-50 p-3 text-sm text-green-700"
          >
            {success}
          </div>
        )}

        <button
          type="submit"
          disabled={loading}
          className="rounded-lg bg-blue-600 px-6 py-3 font-semibold text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {loading ? "Saving..." : "Save Profile"}
        </button>
      </form>
    </section>
  );
}
