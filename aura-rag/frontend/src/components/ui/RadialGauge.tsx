"use client";

import type { ConfidenceTier } from "@/types";
import { cn } from "@/lib/utils";

interface RadialGaugeProps {
  score: number;
  tier: ConfidenceTier;
  size?: number;
}

export function RadialGauge({ score, tier, size = 54 }: RadialGaugeProps) {
  const radius = (size - 8) / 2;
  const circumference = 2 * Math.PI * radius;
  const clamped = Math.max(0, Math.min(1, score));
  const offset = circumference * (1 - clamped);

  const strokeColor =
    tier === "HIGH" ? "#10b981" : tier === "MEDIUM" ? "#f59e0b" : "#ef4444";

  const badgeClass =
    tier === "HIGH"
      ? "bg-emerald-500/15 text-emerald-300 border-emerald-400/30"
      : tier === "MEDIUM"
      ? "bg-amber-500/15 text-amber-300 border-amber-400/30"
      : "bg-rose-500/15 text-rose-300 border-rose-400/30";

  return (
    <div className="flex items-center gap-2.5">
      <div className="relative flex items-center justify-center" style={{ width: size, height: size }}>
        <svg width={size} height={size} className="-rotate-90">
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            stroke="rgba(148, 163, 184, 0.2)"
            strokeWidth="4"
            fill="transparent"
          />
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            stroke={strokeColor}
            strokeWidth="4"
            strokeLinecap="round"
            fill="transparent"
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            className="transition-all duration-700 ease-out"
          />
        </svg>
        <span className="absolute font-mono text-[11px] font-semibold text-slate-100">
          {Math.round(clamped * 100)}%
        </span>
      </div>
      <span
        className={cn(
          "rounded-full border px-2.5 py-0.5 text-[11px] font-semibold tracking-wider uppercase",
          badgeClass
        )}
      >
        {tier} CONFIDENCE
      </span>
    </div>
  );
}
