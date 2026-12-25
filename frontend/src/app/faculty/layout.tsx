
"use client";

import { useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";

import {
  getCurrentFaculty,
  refreshFacultySession,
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

export default function FacultyLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  const pathname = usePathname();
  const router = useRouter();

  const [authState, setAuthState] =
    useState<AuthState | null>(null);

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

  // A new pathname is checked independently.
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

  return <>{children}</>;
}
