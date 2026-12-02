"use client";

import { useState } from "react";
import { Activity, CheckCircle2, Play, Sparkles } from "lucide-react";
import { GlassCard } from "@/components/ui/GlassCard";
import { useAuraStore } from "@/lib/store";

export default function LearningPage() {
  const { knowledgeGaps, resolveGap, messages } = useAuraStore();
  const [trainingStatus, setTrainingStatus] = useState<string>("Idle (v1.2.0 active)");

  const positiveFeedback = messages.filter((m) => m.feedback === 1).length;
  const negativeFeedback = messages.filter((m) => m.feedback === -1).length;

  const triggerTraining = () => {
    setTrainingStatus("Mining (Query, Positive, Hard Negative) triples...");
    setTimeout(() => {
      setTrainingStatus("Shadow Evaluation passed (+4.2% nDCG@10) — v1.3.0 promoted!");
    }, 900);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-white">Self-Learning Loop</h1>
          <p className="text-sm text-slate-300">
            Knowledge-gap queue, user feedback signals, and contrastive reranker tuning.
          </p>
        </div>
        <button
          onClick={triggerTraining}
          className="inline-flex items-center gap-2 rounded-2xl bg-gradient-to-r from-cyan-400 to-violet-500 px-4 py-2.5 text-xs font-semibold text-slate-950"
        >
          <Play className="h-4 w-4" /> Run Nightly Fine-Tune
        </button>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <GlassCard>
          <p className="font-mono text-xs text-slate-400">OPEN KNOWLEDGE GAPS</p>
          <p className="mt-2 font-display text-3xl font-bold text-amber-300">
            {knowledgeGaps.filter((g) => g.status === "open").length}
          </p>
        </GlassCard>
        <GlassCard>
          <p className="font-mono text-xs text-slate-400">FEEDBACK SIGNALS</p>
          <p className="mt-2 font-display text-3xl font-bold text-emerald-300">
            +{positiveFeedback} / -{negativeFeedback}
          </p>
        </GlassCard>
        <GlassCard>
          <p className="font-mono text-xs text-slate-400">MODEL REGISTRY</p>
          <p className="mt-2 flex items-center gap-2 text-sm font-medium text-cyan-300">
            <Sparkles className="h-4 w-4 shrink-0" />
            {trainingStatus}
          </p>
        </GlassCard>
      </div>

      <GlassCard>
        <div className="mb-4 flex items-center gap-2">
          <Activity className="h-5 w-5 text-cyan-400" />
          <h2 className="font-display text-base font-semibold text-white">
            Knowledge Gap Queue
          </h2>
        </div>
        <div className="space-y-3">
          {knowledgeGaps.map((gap) => (
            <div
              key={gap.id}
              className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-white/10 bg-slate-950/50 p-3.5"
            >
              <div>
                <p className="text-sm font-medium text-white">{gap.query}</p>
                <p className="mt-1 font-mono text-[11px] text-slate-400">
                  Reason: {gap.reason} · Frequency: {gap.frequency} · Status: {gap.status}
                </p>
              </div>
              {gap.status === "open" ? (
                <button
                  onClick={() => resolveGap(gap.id)}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-emerald-400/40 bg-emerald-500/15 px-3 py-1.5 text-xs font-semibold text-emerald-300 hover:bg-emerald-500/25"
                >
                  <CheckCircle2 className="h-3.5 w-3.5" /> Mark Resolved
                </button>
              ) : (
                <span className="rounded-full bg-emerald-500/20 px-2.5 py-0.5 font-mono text-[11px] text-emerald-300">
                  RESOLVED
                </span>
              )}
            </div>
          ))}
        </div>
      </GlassCard>
    </div>
  );
}
