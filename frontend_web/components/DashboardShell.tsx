"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { useState } from "react";
import { Menu, X } from "lucide-react";

const nav = [
  { label: "Command Center", href: "/command-center" },
  { label: "Journal", href: "/journal" },
  { label: "Risk", href: "/risk" },
  { label: "Learning Reports", href: "/learning-reports" },
  { label: "Settings", href: "/settings" }
];

export default function DashboardShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);

  return (
    <main className="relative min-h-screen overflow-hidden bg-paper text-ink">
      <div className="pointer-events-none absolute -left-32 top-16 h-80 w-80 rounded-full bg-ember/15 blur-3xl" />
      <div className="pointer-events-none absolute right-0 top-10 h-96 w-96 rounded-full bg-teal/15 blur-[100px]" />
      <div className="pointer-events-none absolute bottom-0 left-1/2 h-72 w-[38rem] -translate-x-1/2 rounded-full bg-amber/20 blur-3xl" />

      <div className="relative z-10 flex min-h-screen">
        <aside
          className={`fixed inset-y-0 left-0 z-40 w-64 border-r border-ink/10 bg-night/95 text-mist backdrop-blur-md transition-transform lg:static lg:translate-x-0 ${
            open ? "translate-x-0" : "-translate-x-full"
          }`}
        >
          <div className="flex h-16 items-center justify-between px-5 lg:justify-start lg:gap-3">
            <div className="flex items-center gap-2">
              <span className="h-2.5 w-2.5 rounded-full bg-ember shadow-[0_0_12px_rgba(232,107,79,0.7)]" />
              <span className="font-serif text-lg tracking-tight">Apex AI</span>
            </div>
            <button
              type="button"
              className="rounded-lg p-2 text-mist/80 hover:bg-white/10 lg:hidden"
              onClick={() => setOpen(false)}
              aria-label="Close menu"
            >
              <X className="h-5 w-5" />
            </button>
          </div>
          <nav className="mt-6 flex flex-col gap-1 px-3 pb-8">
            {nav.map((item) => {
              const active =
                pathname === item.href || pathname.startsWith(`${item.href}/`);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={() => setOpen(false)}
                  className={`rounded-xl px-4 py-3 text-sm font-medium transition ${
                    active
                      ? "bg-white/15 text-mist shadow-inner"
                      : "text-mist/70 hover:bg-white/10 hover:text-mist"
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
          </nav>
        </aside>

        {open ? (
          <button
            type="button"
            className="fixed inset-0 z-30 bg-ink/40 lg:hidden"
            aria-label="Close overlay"
            onClick={() => setOpen(false)}
          />
        ) : null}

        <div className="flex min-h-screen flex-1 flex-col lg:pl-0">
          <header className="sticky top-0 z-20 flex items-center justify-between border-b border-ink/10 bg-paper/90 px-4 py-4 backdrop-blur-md lg:px-8">
            <div className="flex items-center gap-3">
              <button
                type="button"
                className="rounded-lg border border-ink/10 p-2 text-ink lg:hidden"
                onClick={() => setOpen(true)}
                aria-label="Open menu"
              >
                <Menu className="h-5 w-5" />
              </button>
              <p className="text-xs uppercase tracking-[0.35em] text-ink/50">
                Trading assistant
              </p>
            </div>
            <Link
              href="/login"
              className="text-xs uppercase tracking-[0.2em] text-ink/60 hover:text-ink"
            >
              Account
            </Link>
          </header>
          <div className="flex-1">{children}</div>
        </div>
      </div>
    </main>
  );
}
