"use client";

import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import Image from "next/image";
import { useRouter, usePathname } from "next/navigation";
import { getCurrentUser, logout } from "@/services/auth.service";
import type { User } from "@/types/auth";

const navigation = [
  { label: "Dashboard", href: "/dashboard", icon: "▦" },
  { label: "Manage Faculty", href: "/dashboard/faculty", icon: "♙" },
  { label: "Manage Courses", href: "/dashboard/manage-courses", icon: "▤" },
  { label: "Manage Exams", href: "/dashboard/courses", icon: "⌂" },
  { label: "Reviews", href: "/dashboard/reviews", icon: "✓" },
];

function AdminLayoutContent({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const [user, setUser] = useState<User | null>(null);
  const [checking, setChecking] = useState(true);
  const [loggingOut, setLoggingOut] = useState(false);

  useEffect(() => {
    let active = true;
    getCurrentUser()
      .then((currentUser) => { if (active) setUser(currentUser); })
      .catch(() => { if (active) router.replace("/"); })
      .finally(() => { if (active) setChecking(false); });
    return () => { active = false; };
  }, [router]);

  async function handleLogout() {
    if (loggingOut) return;
    setLoggingOut(true);
    try {
      await logout();
    } catch (error) {
      // Always end the local desktop session, even if the remote
      // refresh-cookie revocation request cannot reach the API.
      console.error("Remote logout failed; clearing the local session:", error);
    } finally {
      router.replace("/");
      router.refresh();
    }
  }

  if (checking) {
    return <div className="flex min-h-screen items-center justify-center bg-slate-50 text-sm text-slate-500">Loading admin panel...</div>;
  }
  if (!user) return null;

  return (
    <div className="min-h-screen bg-slate-100">
      <header className="fixed inset-x-0 top-0 z-30 flex h-[72px] items-center border-b border-slate-200 bg-white shadow-sm">
        <div className="flex h-full w-[248px] shrink-0 items-center border-r border-slate-200 px-4">
          <Image src="/brand/logo.png" alt="Luv" width={128} height={56} priority className="h-12 w-32 shrink-0 object-contain object-left" />
        </div>
        <div className="min-w-0 flex-1 px-6">
          <span className="hidden text-lg font-semibold text-slate-800 sm:inline">Dashboard</span>
        </div>
        <div className="flex shrink-0 items-center gap-3 pr-4 md:pr-7">
          <span className="hidden text-sm text-slate-500 md:inline">{user.email}</span>
          <button type="button" onClick={handleLogout} disabled={loggingOut} className="rounded-lg bg-red-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-red-700 disabled:opacity-60">
            {loggingOut ? "Logging out..." : "Logout"}
          </button>
        </div>
      </header>

      <aside className="fixed bottom-0 left-0 top-[72px] z-20 hidden w-[248px] border-r border-slate-200 bg-white px-4 py-6 md:block">
        <p className="mb-3 px-3 text-[11px] font-bold uppercase tracking-wider text-slate-400">Main menu</p>
        <nav className="space-y-1">
          {navigation.map((item) => {
            const active = item.href === "/dashboard"
              ? pathname === item.href
              : pathname === item.href || pathname.startsWith(`${item.href}/`);
            return (
              <Link key={item.label} href={item.href} aria-current={active ? "page" : undefined} className={`flex items-center gap-3 rounded-lg px-3 py-3 text-sm font-medium transition ${active ? "bg-blue-50 text-blue-700" : "text-slate-600 hover:bg-slate-50 hover:text-slate-900"}`}>
                <span className="flex h-6 w-6 items-center justify-center text-base">{item.icon}</span>
                {item.label}
              </Link>
            );
          })}
        </nav>
        <div className="absolute bottom-6 left-4 right-4 rounded-xl bg-slate-50 p-4">
          <p className="text-xs font-semibold text-slate-700">Signed in as</p>
          <p className="mt-1 truncate text-xs text-slate-500">{user.email}</p>
          <p className="mt-2 text-[11px] text-slate-400">{user.role}</p>
        </div>
      </aside>

      <main className="min-h-screen pt-[72px] md:pl-[248px]">
        <div className="border-b border-slate-200 bg-white px-4 py-3 md:hidden">
          <nav className="flex gap-2 overflow-x-auto">
            {navigation.map((item) => {
              const active = item.href === "/dashboard"
                ? pathname === item.href
                : pathname === item.href || pathname.startsWith(`${item.href}/`);
              return (
                <Link key={item.label} href={item.href} aria-current={active ? "page" : undefined} className={`whitespace-nowrap rounded-lg px-3 py-2 text-xs font-semibold ${active ? "bg-blue-50 text-blue-700" : "text-slate-600 hover:bg-slate-100"}`}>{item.label}</Link>
              );
            })}
          </nav>
        </div>
        {children}
      </main>
    </div>
  );
}


function AdminLayoutFallback() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 text-sm text-slate-500">
      Loading admin panel...
    </div>
  );
}

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  return (
    <Suspense fallback={<AdminLayoutFallback />}>
      <AdminLayoutContent>{children}</AdminLayoutContent>
    </Suspense>
  );
}
