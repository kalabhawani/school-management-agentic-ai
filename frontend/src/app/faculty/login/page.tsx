
"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import Image from "next/image";

import { facultyLogin } from "@/services/faculty-auth.service";
import { getFacultyProfile } from "@/services/faculty-profile.service";

export default function FacultyLoginPage() {
  const router = useRouter();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(
    event: FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    setError("");
    setLoading(true);

    try {
      await facultyLogin({
        email: email.trim().toLowerCase(),
        password,
      });

      try {
        const profile = await getFacultyProfile();
        router.replace(
          profile.status === "APPROVED"
            ? "/faculty/dashboard"
            : "/faculty/profile"
        );
      } catch (profileError) {
        if (
          profileError instanceof Error &&
          profileError.message === "Faculty profile not found"
        ) {
          router.replace("/faculty/profile");
        } else {
          throw profileError;
        }
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to log in. Please try again."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="relative flex min-h-screen items-center justify-center bg-gray-50 px-4 py-12">
      <div className="absolute right-6 top-6 z-10 inline-flex rounded-full border border-slate-200 bg-white p-1 shadow-sm" role="group" aria-label="Choose login type">
        <button type="button" aria-pressed={false} onClick={() => router.replace("/")} className="rounded-full bg-transparent px-5 py-2 text-sm font-semibold text-slate-600 transition hover:bg-slate-100">
          Admin Login
        </button>
        <button type="button" aria-pressed={true} className="rounded-full bg-blue-600 px-5 py-2 text-sm font-semibold text-white transition hover:bg-blue-700">
          Faculty Login
        </button>
      </div>
      <div className="w-full max-w-md rounded-xl bg-white p-8 shadow-lg">
        <div className="mb-8 text-left">
          <Image src="/brand/login-log.png" alt="Luv" width={248} height={244} priority className="mx-auto mb-5 h-auto w-52 object-contain" />
          <h1 className="text-2xl font-bold text-gray-900">
            Faculty Login
          </h1>

          <p className="mt-2 text-sm text-gray-600">
            Sign in to manage your faculty profile.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-5">
          <div>
            <label
              htmlFor="email"
              className="mb-2 block text-sm font-medium text-gray-700"
            >
              Email address
            </label>

            <input
              id="email"
              type="email"
              autoComplete="username"
              required
              value={email}
              onChange={(event) =>
                setEmail(event.target.value)
              }
              placeholder="Enter your email"
              className="w-full rounded-lg border border-gray-300 px-4 py-3 text-gray-900 outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
            />
          </div>

          <div>
            <label
              htmlFor="password"
              className="mb-2 block text-sm font-medium text-gray-700"
            >
              Password
            </label>

            <input
              id="password"
              type="password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(event) =>
                setPassword(event.target.value)
              }
              placeholder="Enter your password"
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

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-lg bg-blue-600 px-4 py-3 font-semibold text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {loading ? "Signing in..." : "Sign In"}
          </button>
        </form>
      </div>
    </main>
  );
}
