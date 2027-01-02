"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Image from "next/image";

import { login } from "@/services/auth.service";
import { facultyLogin } from "@/services/faculty-auth.service";
import { getFacultyProfile } from "@/services/faculty-profile.service";

type LoginRole = "admin" | "faculty";

export default function LoginForm() {
  const router = useRouter();

  const [role, setRole] = useState<LoginRole>("admin");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(
    event: React.FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    setError("");
    setLoading(true);

    try {
      if (role === "admin") {
        const response = await login({
          email: email.trim(),
          password,
        });

        if (
          !response.user.is_active ||
          response.user.role !== "SUPER_ADMIN"
        ) {
          throw new Error("Unauthorized account.");
        }

        router.replace("/dashboard");
        return;
      }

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
    } catch (error) {
      setError(
        error instanceof Error
          ? error.message
          : "Unable to login. Please try again."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="relative flex min-h-screen items-center justify-center bg-slate-100 px-4">
      <div
        className="absolute right-6 top-6 z-10 inline-flex rounded-full border border-slate-200 bg-white p-1 shadow-sm"
        role="group"
        aria-label="Choose login type"
      >
        <button
          type="button"
          aria-pressed={role === "admin"}
          onClick={() => {
            setRole("admin");
            setError("");
          }}
          className={`rounded-full px-5 py-2 text-sm font-semibold transition ${role === "admin" ? "bg-blue-600 text-white" : "bg-transparent text-slate-600 hover:bg-slate-100"}`}
        >
          Admin Login
        </button>
        <button
          type="button"
          aria-pressed={role === "faculty"}
          onClick={() => {
            setRole("faculty");
            setError("");
          }}
          className={`rounded-full px-5 py-2 text-sm font-semibold transition ${role === "faculty" ? "bg-blue-600 text-white" : "bg-transparent text-slate-600 hover:bg-slate-100"}`}
        >
          Faculty Login
        </button>
      </div>

      <div className="w-full max-w-md rounded-2xl bg-white p-8 shadow-xl">
        <div className="mb-8 text-center">
          <Image src="/brand/login-log.png" alt="Luv" width={248} height={244} priority className="mx-auto h-auto w-52 object-contain" />
          <p className="mt-1 text-sm text-slate-500">
            {role === "admin" ? "Super Admin Portal" : "Faculty Portal"}
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-5">
          <div>
            <label
              htmlFor="email"
              className="mb-2 block text-sm font-medium text-slate-700"
            >
              Email Address
            </label>
            <input
              id="email"
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              placeholder={role === "admin" ? "admin@example.com" : "faculty@example.com"}
              autoComplete="username"
              required
              className="w-full rounded-lg border border-slate-300 px-4 py-3 text-slate-900 outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
            />
          </div>

          <div>
            <label
              htmlFor="password"
              className="mb-2 block text-sm font-medium text-slate-700"
            >
              Password
            </label>
            <input
              id="password"
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              placeholder="Enter your password"
              autoComplete="current-password"
              required
              className="w-full rounded-lg border border-slate-300 px-4 py-3 text-slate-900 outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
            />
          </div>

          {error && (
            <div
              role="alert"
              className="rounded-lg bg-red-50 p-3 text-sm text-red-600"
            >
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-lg bg-blue-600 py-3 font-semibold text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {loading ? "Signing in..." : "Sign In"}
          </button>
        </form>

        <p className="mt-8 text-center text-xs text-slate-400">
          {role === "admin" ? "Secure Super Admin Access" : "Secure Faculty Access"}
        </p>
      </div>
    </main>
  );
}