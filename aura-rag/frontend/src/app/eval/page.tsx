"use client";

import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { GlassCard } from "@/components/ui/GlassCard";

const EVAL_SERIES = [
  { version: "v1.0", recall: 0.74, ndcg: 0.71, faithfulness: 0.82 },
  { version: "v1.1", recall: 0.81, ndcg: 0.78, faithfulness: 0.88 },
  { version: "v1.2", recall: 0.88, ndcg: 0.85, faithfulness: 0.93 },
  { version: "v1.3", recall: 0.92, ndcg: 0.89, faithfulness: 0.96 },
];

export default function EvalPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-white">Evaluation Harness</h1>
        <p className="text-sm text-slate-300">
          Automated golden-set benchmarks: Recall@10, MRR, nDCG, Faithfulness, and Citation Precision.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-4">
        {[
          { label: "RECALL@10", value: "92.0%", color: "text-cyan-300" },
          { label: "nDCG@10", value: "0.89", color: "text-violet-300" },
          { label: "FAITHFULNESS", value: "96.0%", color: "text-emerald-300" },
          { label: "CITATION PRECISION", value: "94.5%", color: "text-fuchsia-300" },
        ].map((m) => (
          <GlassCard key={m.label}>
            <p className="font-mono text-xs text-slate-400">{m.label}</p>
            <p className={`mt-2 font-display text-3xl font-bold ${m.color}`}>{m.value}</p>
          </GlassCard>
        ))}
      </div>

      <GlassCard>
        <h2 className="mb-4 font-display text-base font-semibold text-white">
          Model &amp; Prompt Version Progression
        </h2>
        <div className="h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={EVAL_SERIES}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.15)" />
              <XAxis dataKey="version" stroke="#94a3b8" />
              <YAxis domain={[0.6, 1]} stroke="#94a3b8" />
              <Tooltip
                contentStyle={{
                  backgroundColor: "#0f172a",
                  border: "1px solid rgba(34,211,238,0.3)",
                  borderRadius: "12px",
                }}
              />
              <Line type="monotone" dataKey="recall" stroke="#22d3ee" strokeWidth={2.5} />
              <Line type="monotone" dataKey="ndcg" stroke="#8b5cf6" strokeWidth={2.5} />
              <Line type="monotone" dataKey="faithfulness" stroke="#10b981" strokeWidth={2.5} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </GlassCard>
    </div>
  );
}
