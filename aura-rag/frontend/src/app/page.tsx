"use client";

import Link from "next/link";
import {
  ArrowRight,
  BookOpen,
  Cpu,
  Globe,
  Layers,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { GlassCard } from "@/components/ui/GlassCard";
import { useAuraStore } from "@/lib/store";

const USE_CASES = [
  {
    title: "Company Knowledge & HR",
    desc: "Policies, PTO rules, and security SOPs answered with strict page-level citations.",
    icon: ShieldCheck,
    accent: "text-cyan-400",
  },
  {
    title: "Research & Scientific PDFs",
    desc: "Hybrid pgvector + BM25 search with RRF fusion and cross-encoder reranking.",
    icon: BookOpen,
    accent: "text-violet-400",
  },
  {
    title: "Finance & Legal Q&A",
    desc: "Composite confidence scoring with automatic amber verification warnings.",
    icon: Layers,
    accent: "text-emerald-400",
  },
  {
    title: "Web-Search Fallback Copilot",
    desc: "Low-confidence queries trigger live web search with KB vs. Web provenance.",
    icon: Globe,
    accent: "text-amber-400",
  },
];

export default function LandingPage() {
  const { loadDemoWorkspace, documents } = useAuraStore();

  return (
    <div className="space-y-12 py-8">
      <section className="mx-auto max-w-4xl text-center">
        <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-cyan-400/30 bg-cyan-500/10 px-4 py-1.5 text-xs font-medium text-cyan-300">
          <Sparkles className="h-3.5 w-3.5" />
          Zero-Gravity Citation-Grounded RAG Platform
        </div>
        <h1 className="font-display text-4xl font-bold tracking-tight text-white sm:text-6xl">
          Every Claim{" "}
          <span className="bg-gradient-to-r from-cyan-400 via-violet-400 to-fuchsia-400 bg-clip-text text-transparent">
            Verified &amp; Grounded
          </span>
        </h1>
        <p className="mx-auto mt-5 max-w-2xl text-base leading-relaxed text-slate-300">
          AURA RAG combines hybrid dense + BM25 retrieval, cross-encoder reranking,
          NLI entailment verification, composite confidence scoring, and a self-learning
          feedback loop inside a zero-gravity glass workspace.
        </p>

        <div className="mt-8 flex flex-wrap items-center justify-center gap-4">
          <Link
            href="/chat"
            className="inline-flex items-center gap-2 rounded-2xl bg-gradient-to-r from-cyan-400 to-violet-500 px-6 py-3 text-sm font-semibold text-slate-950 shadow-lg shadow-cyan-500/25 transition hover:scale-[1.02]"
          >
            Launch Chat Workspace
            <ArrowRight className="h-4 w-4" />
          </Link>
          <button
            onClick={loadDemoWorkspace}
            className="glass-panel inline-flex items-center gap-2 rounded-2xl px-6 py-3 text-sm font-semibold text-cyan-200 transition hover:border-cyan-400/50"
          >
            <Cpu className="h-4 w-4 text-cyan-400" />
            Load Demo Workspace ({documents.length} Docs Ready)
          </button>
        </div>
      </section>

      <section className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
        {USE_CASES.map((uc, idx) => {
          const Icon = uc.icon;
          return (
            <GlassCard key={uc.title} floatDelay={idx * 0.08} hoverTilt>
              <Icon className={`h-7 w-7 ${uc.accent}`} />
              <h2 className="mt-4 font-display text-base font-semibold text-white">
                {uc.title}
              </h2>
              <p className="mt-2 text-xs leading-relaxed text-slate-300">{uc.desc}</p>
            </GlassCard>
          );
        })}
      </section>
    </div>
  );
}
