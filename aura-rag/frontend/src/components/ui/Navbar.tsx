"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  Activity,
  BarChart3,
  BookOpen,
  Command,
  MessageSquare,
  Moon,
  Settings,
  Sparkles,
  Sun,
} from "lucide-react";
import { useAuraStore } from "@/lib/store";
import { cn } from "@/lib/utils";

const NAV_ITEMS = [
  { href: "/", label: "Overview", icon: Sparkles },
  { href: "/chat", label: "Chat", icon: MessageSquare },
  { href: "/knowledge", label: "Knowledge", icon: BookOpen },
  { href: "/learning", label: "Learning", icon: Activity },
  { href: "/eval", label: "Eval", icon: BarChart3 },
  { href: "/admin", label: "Admin", icon: Settings },
];

export function Navbar() {
  const pathname = usePathname();
  const router = useRouter();
  const { theme, toggleTheme, orbState } = useAuraStore();
  const [cmdOpen, setCmdOpen] = useState(false);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setCmdOpen((prev) => !prev);
      } else if (e.key === "Escape") {
        setCmdOpen(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  return (
    <>
      <header className="sticky top-3 z-40 mx-auto max-w-7xl px-4">
        <nav className="glass-panel glass-panel-glow flex items-center justify-between rounded-2xl px-4 py-2.5">
          <Link href="/" className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-gradient-to-br from-cyan-400 to-violet-600 shadow-lg shadow-cyan-500/25">
              <Sparkles className="h-4 w-4 text-slate-950" />
            </div>
            <div>
              <span className="font-display text-sm font-bold tracking-wider text-white">
                AURA <span className="text-cyan-400">RAG</span>
              </span>
              <span className="ml-2 hidden rounded-full border border-cyan-400/30 bg-cyan-500/10 px-2 py-0.5 font-mono text-[10px] uppercase text-cyan-300 sm:inline-block">
                {orbState}
              </span>
            </div>
          </Link>

          <div className="hidden items-center gap-1 md:flex">
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon;
              const active = pathname === item.href;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={cn(
                    "flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-medium transition-all",
                    active
                      ? "bg-cyan-500/20 text-cyan-300 shadow-inner shadow-cyan-400/20"
                      : "text-slate-300 hover:bg-white/5 hover:text-white"
                  )}
                >
                  <Icon className="h-3.5 w-3.5" />
                  {item.label}
                </Link>
              );
            })}
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => setCmdOpen(true)}
              className="hidden items-center gap-1.5 rounded-xl border border-white/10 bg-white/5 px-2.5 py-1.5 text-xs text-slate-300 hover:border-cyan-400/40 sm:flex"
              aria-label="Open command palette"
            >
              <Command className="h-3 w-3 text-cyan-400" />
              <span className="font-mono text-[11px]">⌘K</span>
            </button>
            <button
              onClick={toggleTheme}
              className="rounded-xl border border-white/10 bg-white/5 p-1.5 text-slate-300 hover:border-cyan-400/40 hover:text-cyan-300"
              aria-label="Toggle theme"
            >
              {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
          </div>
        </nav>
      </header>

      {cmdOpen && (
        <div
          className="fixed inset-0 z-50 flex items-start justify-center bg-black/70 pt-24 backdrop-blur-sm"
          onClick={() => setCmdOpen(false)}
        >
          <div
            className="glass-panel glass-panel-glow w-full max-w-md rounded-2xl p-4"
            onClick={(e) => e.stopPropagation()}
          >
            <p className="mb-3 font-mono text-xs uppercase tracking-wider text-cyan-400">
              Quick Navigation (Cmd+K)
            </p>
            <div className="space-y-1">
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                return (
                  <button
                    key={item.href}
                    onClick={() => {
                      router.push(item.href);
                      setCmdOpen(false);
                    }}
                    className="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-sm text-slate-200 hover:bg-cyan-500/15 hover:text-cyan-300"
                  >
                    <Icon className="h-4 w-4 text-cyan-400" />
                    {item.label}
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      )}
    </>
  );
}
