"use client";

import { CheckCircle2, Clock } from "lucide-react";
import type { AgentTraceStep } from "@/types";

export function AgentTraceTimeline({ trace }: { trace: AgentTraceStep[] }) {
  if (!trace.length) return null;

  return (
    <div className="mt-3 rounded-xl border border-white/10 bg-slate-950/50 p-3">
      <p className="mb-2 font-mono text-[10px] font-semibold uppercase tracking-widest text-violet-300">
        Agent Pipeline Trace
      </p>
      <div className="flex flex-wrap items-center gap-2">
        {trace.map((step, idx) => (
          <div
            key={`${step.step}-${idx}`}
            className="flex items-center gap-1.5 rounded-lg border border-cyan-400/20 bg-cyan-500/5 px-2.5 py-1 text-[11px]"
            title={step.detail}
          >
            <CheckCircle2 className="h-3 w-3 text-emerald-400" />
            <span className="font-mono font-semibold uppercase text-cyan-200">{step.step}</span>
            <span className="flex items-center gap-0.5 font-mono text-[10px] text-slate-400">
              <Clock className="h-2.5 w-2.5" />
              {step.duration_ms}ms
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
