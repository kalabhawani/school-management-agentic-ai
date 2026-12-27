
"use client";

import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";

import {
  getCurrentFaculty,
  refreshFacultySession,
  facultyLogout,
} from "@/services/faculty-auth.service";

import { getFacultyAccessToken } from "@/lib/api";

type AuthStatus = "checking" | "authenticated";

type AuthState = {
  pathname: string;
  status: AuthStatus;
};

let facultySessionPromise: Promise<boolean> | null = null;

async function validateFacultySession(): Promise<boolean> {
  if (!facultySessionPromise) {
    facultySessionPromise = (async () => {
      if (getFacultyAccessToken()) {
        try {
          await getCurrentFaculty();
          return true;
        } catch {
          // Attempt session restoration below.
        }
      }

      const refreshed = await refreshFacultySession();

      if (!refreshed) {
        return false;
      }

      try {
        await getCurrentFaculty();
        return true;
      } catch {
        return false;
      }
    })().finally(() => {
      facultySessionPromise = null;
    });
  }

  return facultySessionPromise;
}

function FacultyLayoutContent({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  const pathname = usePathname();
  const router = useRouter();

  const [authState, setAuthState] =
    useState<AuthState | null>(null);
  const [coursesExpanded, setCoursesExpanded] =
    useState(pathname.startsWith("/faculty/courses"));

  const isLoginRoute = pathname === "/faculty/login";

  useEffect(() => {
    if (isLoginRoute) {
      return;
    }

    let active = true;

    validateFacultySession()
      .then((authenticated) => {
        if (!active) {
          return;
        }

        if (!authenticated) {
          router.replace("/faculty/login");
          return;
        }

        setAuthState({
          pathname,
          status: "authenticated",
        });
      })
      .catch(() => {
        if (active) {
          router.replace("/faculty/login");
        }
      });

    return () => {
      active = false;
    };
  }, [pathname, isLoginRoute, router]);

  if (isLoginRoute) {
    return <>{children}</>;
  }

  const authenticated =
    authState?.pathname === pathname &&
    authState.status === "authenticated";

  if (!authenticated) {
    return (
      <main className="flex min-h-screen items-center justify-center">
        <div className="text-center">
          <div className="mx-auto mb-4 h-8 w-8 animate-spin rounded-full border-4 border-blue-600 border-t-transparent" />

          <p className="text-sm text-gray-600">
            Verifying faculty session...
          </p>
        </div>
      </main>
    );
  }

  const navigation = [
    { label: "Dashboard", href: "/faculty/dashboard", icon: "▦" },
    { label: "My Profile", href: "/faculty/profile", icon: "♙" },
    { label: "Upload Materials", href: "/faculty/materials", icon: "⇧" },
  ];

  async function handleLogout() {
    try {
      await facultyLogout();
    } catch (error) {
      console.error("Faculty logout failed:", error);
    } finally {
      router.replace("/faculty/login");
      router.refresh();
    }
  }

  const pageTitle = pathname.startsWith("/faculty/courses")
    ? "My Courses"
    : pathname.startsWith("/faculty/materials")
      ? "Upload Materials"
      : pathname === "/faculty/profile"
        ? "My Profile"
        : "Dashboard";

  return (
    <div className="min-h-screen bg-slate-100">
      <header className="fixed inset-x-0 top-0 z-30 flex h-[72px] items-center justify-between border-b border-slate-200 bg-white px-4 shadow-sm md:px-7">
        <div className="flex min-w-0 items-center gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-blue-700 text-lg font-bold text-white">T</div>
          <div className="min-w-0">
            <p className="truncate text-base font-bold text-slate-900">Training Academy</p>
            <p className="text-xs text-slate-500">Faculty Portal</p>
          </div>
          <span className="ml-3 hidden border-l border-slate-200 pl-5 text-lg font-semibold text-slate-800 sm:inline">{pageTitle}</span>
        </div>
        <div className="flex items-center gap-3">
          <span className="hidden text-sm text-slate-500 md:inline">Faculty Workspace</span>
          <button type="button" onClick={handleLogout} className="rounded-lg bg-red-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-red-700">Logout</button>
        </div>
      </header>

      <aside className="fixed bottom-0 left-0 top-[72px] z-20 hidden w-[248px] border-r border-slate-200 bg-white px-4 py-6 md:block">
        <p className="mb-3 px-3 text-[11px] font-bold uppercase tracking-wider text-slate-400">Faculty menu</p>
        <nav className="space-y-1">
          {navigation.slice(0, 2).map((item) => {
            const active = pathname === item.href;
            return (
              <Link key={item.label} href={item.href} className={`flex items-center gap-3 rounded-lg px-3 py-3 text-sm font-medium transition ${active ? "bg-blue-50 text-blue-700" : "text-slate-600 hover:bg-slate-50 hover:text-slate-900"}`}>
                <span className="flex h-6 w-6 items-center justify-center text-base">{item.icon}</span>
                {item.label}
              </Link>
            );
          })}
          <div>
            <button
              type="button"
              onClick={() => setCoursesExpanded((expanded) => !expanded)}
              aria-expanded={coursesExpanded}
              aria-controls="faculty-courses-submenu"
              className={`flex w-full items-center justify-between rounded-lg px-3 py-3 text-left text-sm font-medium transition ${pathname.startsWith("/faculty/courses") ? "bg-blue-50 text-blue-700" : "text-slate-600 hover:bg-slate-50 hover:text-slate-900"}`}
            >
              <span className="flex items-center gap-3">
                <span className="flex h-6 w-6 items-center justify-center text-base">▤</span>
                My Courses
              </span>
              <span className={`text-xs transition-transform ${coursesExpanded ? "rotate-180" : ""}`}>⌄</span>
            </button>
            {coursesExpanded && (
              <div id="faculty-courses-submenu" className="ml-9 mt-1 border-l border-slate-200 pl-3">
                <Link
                  href="/faculty/courses"
                  className={`block rounded-lg px-3 py-2 text-sm font-medium transition ${pathname.startsWith("/faculty/courses") ? "bg-blue-50 text-blue-700" : "text-slate-500 hover:bg-slate-50 hover:text-slate-900"}`}
                >
                  Manage Courses
                </Link>
              </div>
            )}
          </div>
          {navigation.slice(2).map((item) => {
            const active = pathname === item.href;
            return (
              <Link key={item.label} href={item.href} className={`flex items-center gap-3 rounded-lg px-3 py-3 text-sm font-medium transition ${active ? "bg-blue-50 text-blue-700" : "text-slate-600 hover:bg-slate-50 hover:text-slate-900"}`}>
                <span className="flex h-6 w-6 items-center justify-center text-base">{item.icon}</span>
                {item.label}
              </Link>
            );
          })}
        </nav>
        <div className="absolute bottom-6 left-4 right-4 rounded-xl bg-slate-50 p-4">
          <p className="text-xs font-semibold text-slate-700">Faculty access</p>
          <p className="mt-1 text-xs text-slate-500">Manage your assigned Exams, Courses and learning materials.</p>
        </div>
      </aside>

      <main className="min-h-screen pt-[72px] md:pl-[248px]">
        <div className="border-b border-slate-200 bg-white px-4 py-3 md:hidden">
          <nav className="flex gap-2 overflow-x-auto">
            {navigation.map((item) => (
              <Link key={item.label} href={item.href} className={`whitespace-nowrap rounded-lg px-3 py-2 text-xs font-semibold ${(item.href === "/faculty/dashboard" ? pathname === item.href : pathname.startsWith(item.href)) ? "bg-blue-50 text-blue-700" : "text-slate-600 hover:bg-slate-100"}`}>{item.label}</Link>
            ))}
          </nav>
        </div>
        {children}
      </main>
    </div>
  );
}

function FacultyLayoutFallback() {
  return (
    <main className="flex min-h-screen items-center justify-center">
      <div className="text-center">
        <div className="mx-auto mb-4 h-8 w-8 animate-spin rounded-full border-4 border-blue-600 border-t-transparent" />

        <p className="text-sm text-gray-600">
          Loading faculty portal...
        </p>
      </div>
    </main>
  );
}

export default function FacultyLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <Suspense fallback={<FacultyLayoutFallback />}>
      <FacultyLayoutContent>
        {children}
      </FacultyLayoutContent>
    </Suspense>
  );
}
