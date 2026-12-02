"use client";

import React, { useState } from "react";
import { DashboardSnapshot, triggerBenchmarkRun } from "@/lib/api";
import { TrendingUp, Play, Sparkles } from "lucide-react";

interface LearningProgressChartProps {
  progress?: DashboardSnapshot["learning_progress"];
  onBenchmarkComplete: () => void;
}

export function LearningProgressChart({ progress, onBenchmarkComplete }: LearningProgressChartProps) {
  const [running, setRunning] = useState(false);

  const trend = progress?.benchmark_trend;
  const history = trend?.history ?? [];
  const curriculum = progress?.curriculum;

  const handleRun = async () => {
    setRunning(true);
    try {
      await triggerBenchmarkRun();
      onBenchmarkComplete();
    } finally {
      setRunning(false);
    }
  };

  // Build SVG points for fast zero-dependency area chart
  const width = 460;
  const height = 140;
  const padX = 24;
  const padY = 18;
  const usableW = width - padX * 2;
  const usableH = height - padY * 2;

  const points =
    history.length > 0
      ? history.map((pt, idx) => {
          const x = history.length === 1 ? padX + usableW / 2 : padX + (idx / (history.length - 1)) * usableW;
          const y = padY + (1 - Math.max(0, Math.min(1, pt.overall_score))) * usableH;
          return { x, y, ...pt };
        })
      : [];

  const linePath = points.map((p, i) => `${i === 0 ? "M" : "L"} ${p.x.toFixed(1)} ${p.y.toFixed(1)}`).join(" ");
  const areaPath =
    points.length > 1
      ? `${linePath} L ${points[points.length - 1].x.toFixed(1)} ${height - padY} L ${points[0].x.toFixed(1)} ${height - padY} Z`
      : "";

  return (
    <div className="rounded-2xl bg-slate-900/50 backdrop-blur-md border border-emerald-500/20 p-5 space-y-4 shadow-2xl">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center space-x-2.5">
          <div className="w-8 h-8 rounded-lg bg-emerald-500/15 border border-emerald-500/30 flex items-center justify-center">
            <TrendingUp className="w-4 h-4 text-emerald-300" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-white tracking-wide">Learning Progress & Benchmarks</h3>
            <p className="text-[11px] text-slate-400">Weekly benchmark scores & curriculum gap mastery</p>
          </div>
        </div>

        <button
          onClick={handleRun}
          disabled={running}
          className="inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-emerald-600/80 hover:bg-emerald-500 disabled:opacity-50 text-white text-xs font-semibold transition-colors"
        >
          <Play className={`w-3 h-3 ${running ? "animate-spin" : ""}`} />
          <span>{running ? "Running..." : "Run Benchmark"}</span>
        </button>
      </div>

      {/* KPI Strip */}
      <div className="grid grid-cols-3 gap-3 text-center">
        <div className="rounded-xl bg-slate-950/70 border border-slate-800 p-2.5">
          <div className="text-[10px] uppercase text-slate-400">Latest Score</div>
          <div className="text-lg font-extrabold text-emerald-300">
            {trend ? `${Math.round(trend.latest_score * 100)}%` : "—"}
          </div>
        </div>
        <div className="rounded-xl bg-slate-950/70 border border-slate-800 p-2.5">
          <div className="text-[10px] uppercase text-slate-400">Score Delta</div>
          <div className={`text-lg font-extrabold ${(trend?.score_delta ?? 0) >= 0 ? "text-cyan-300" : "text-rose-300"}`}>
            {trend ? `${trend.score_delta >= 0 ? "+" : ""}${Math.round(trend.score_delta * 100)}%` : "—"}
          </div>
        </div>
        <div className="rounded-xl bg-slate-950/70 border border-slate-800 p-2.5">
          <div className="text-[10px] uppercase text-slate-400">Knowledge Gaps</div>
          <div className="text-lg font-extrabold text-amber-300">{curriculum?.gaps_detected ?? 0}</div>
        </div>
      </div>

      {/* SVG Chart */}
      <div className="rounded-xl bg-slate-950/80 border border-slate-800/90 p-3">
        {points.length === 0 ? (
          <div className="h-[140px] flex flex-col items-center justify-center text-xs text-slate-500 space-y-1">
            <Sparkles className="w-4 h-4 text-emerald-400/70" />
            <span>Click &quot;Run Benchmark&quot; to record the initial score baseline.</span>
          </div>
        ) : (
          <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-[140px] overflow-visible">
            <defs>
              <linearGradient id="benchGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#10b981" stopOpacity="0.35" />
                <stop offset="100%" stopColor="#10b981" stopOpacity="0.0" />
              </linearGradient>
            </defs>
            {/* Grid lines */}
            {[0.25, 0.5, 0.75, 1.0].map((v) => {
              const y = padY + (1 - v) * usableH;
              return (
                <line
                  key={v}
                  x1={padX}
                  y1={y}
                  x2={width - padX}
                  y2={y}
                  stroke="#1e293b"
                  strokeDasharray="3 3"
                  strokeWidth="1"
                />
              );
            })}
            {areaPath && <path d={areaPath} fill="url(#benchGrad)" />}
            {points.length > 1 && (
              <path d={linePath} fill="none" stroke="#34d399" strokeWidth="2.5" strokeLinecap="round" />
            )}
            {points.map((p) => (
              <g key={p.run_id}>
                <circle cx={p.x} cy={p.y} r="4" fill="#06b6d4" stroke="#0f172a" strokeWidth="2" />
                <text x={p.x} y={height - 2} textAnchor="middle" fill="#64748b" fontSize="9">
                  {p.week_label}
                </text>
              </g>
            ))}
          </svg>
        )}
      </div>
    </div>
  );
}
