import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Award, Play, Download, CheckCircle2, XCircle } from 'lucide-react';
import { getBenchmarks, getTrajectories, runBenchmarks } from '../services/api';

export const EvaluationPage: React.FC = () => {
  const { data: benchmarks = [] } = useQuery({
    queryKey: ['benchmarks'],
    queryFn: getBenchmarks,
  });

  const { data: trajectories = [] } = useQuery({
    queryKey: ['trajectories'],
    queryFn: getTrajectories,
  });

  const [evalReport, setEvalReport] = useState<any>(null);
  const [running, setRunning] = useState(false);

  const handleRunAll = async () => {
    setRunning(true);
    try {
      const report = await runBenchmarks();
      setEvalReport(report);
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="space-y-6 pb-12">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-white">Evaluation & Trajectory Learning</h2>
          <p className="text-xs text-slate-400">
            Execute ground-truth planning benchmarks, audit critic scores, and export SFT/DPO fine-tuning trajectories.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <a
            href="/api/v1/evaluation/export-training-data?format_type=sft"
            download="nexus_sft_trajectories.jsonl"
            className="px-4 py-2.5 rounded-xl glass-card border border-white/15 text-slate-200 font-mono text-xs flex items-center gap-2 hover:border-neon-violet/40"
          >
            <Download className="w-3.5 h-3.5 text-neon-violet" /> Export SFT JSONL
          </a>
          <button
            type="button"
            onClick={handleRunAll}
            disabled={running}
            className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-neon-emerald to-teal-500 text-slate-950 font-semibold text-xs font-mono flex items-center gap-2 shadow-glow-emerald disabled:opacity-50"
          >
            <Play className="w-3.5 h-3.5" /> {running ? 'Running Suite...' : 'Run All Benchmarks'}
          </button>
        </div>
      </div>

      {/* Benchmark Results Summary */}
      {evalReport && (
        <div className="glass-panel rounded-2xl p-5 border border-neon-emerald/40 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2">
              <Award className="w-4 h-4 text-neon-emerald" /> Benchmark Suite Report
            </h3>
            <span className="px-3 py-1 rounded-full bg-neon-emerald/15 text-neon-emerald font-mono text-xs font-bold">
              SUCCESS RATE: {evalReport.success_rate_percent}% ({evalReport.passed_count}/{evalReport.benchmarks_executed})
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            {evalReport.results?.map((r: any) => (
              <div key={r.benchmark_id} className="glass-card rounded-xl p-4 border border-white/10 space-y-1.5">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-xs font-bold text-neon-cyan">{r.benchmark_id}</span>
                  {r.passed ? (
                    <CheckCircle2 className="w-4 h-4 text-neon-emerald" />
                  ) : (
                    <XCircle className="w-4 h-4 text-neon-rose" />
                  )}
                </div>
                <p className="text-[11px] text-slate-400">{r.category}</p>
                <div className="text-[11px] font-mono text-slate-300 pt-1">
                  Conf: {Math.round(r.confidence * 100)}% · {r.iterations} iters · {r.degradation_level}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Registered Benchmarks */}
      <div className="glass-panel rounded-2xl p-5 border border-white/10 space-y-3">
        <h3 className="text-sm font-semibold text-white">Benchmark Suite Specifications</h3>
        <div className="space-y-2.5">
          {benchmarks.map((b: any) => (
            <div key={b.benchmark_id} className="p-3.5 rounded-xl bg-white/[0.03] border border-white/10 flex flex-col md:flex-row md:items-center justify-between gap-3">
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-mono text-xs font-bold text-neon-cyan">{b.benchmark_id}</span>
                  <span className="px-2 py-0.5 rounded bg-white/5 text-[10px] font-mono text-slate-300">
                    {b.category}
                  </span>
                </div>
                <p className="text-xs text-slate-300 mt-1">{b.goal}</p>
              </div>
              <span className="text-[11px] font-mono text-slate-400 shrink-0">
                Expected tools: {b.expected_tools?.join(', ')}
              </span>
            </div>
          ))}
        </div>
      </div>

      {/* High-Reward Trajectories */}
      <div className="glass-panel rounded-2xl p-5 border border-white/10 space-y-3">
        <h3 className="text-sm font-semibold text-white">
          High-Reward Distilled Trajectories (Confidence ≥ 90%)
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {trajectories.map((t: any) => (
            <div key={t.task_id} className="glass-card rounded-xl p-4 border border-white/10 space-y-1.5">
              <div className="flex items-center justify-between font-mono text-xs">
                <span className="text-neon-violet font-bold">{t.task_id}</span>
                <span className="text-neon-emerald">Reward: {Math.round(t.confidence * 100)}%</span>
              </div>
              <p className="text-xs text-slate-400 line-clamp-2">{t.final_answer_preview}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default EvaluationPage;
