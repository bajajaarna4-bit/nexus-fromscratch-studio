import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { Activity, CheckCircle2, AlertTriangle, Play, Eye, Cpu } from 'lucide-react';
import { getRuns, getSystemHealth } from '../services/api';
import { useAgentStore } from '../store/useAgentStore';

export const DashboardPage: React.FC = () => {
  const loadRunForReplay = useAgentStore((s) => s.loadRunForReplay);
  const setActivePage = useAgentStore((s) => s.setActivePage);

  const { data: health } = useQuery({
    queryKey: ['system-health'],
    queryFn: getSystemHealth,
    refetchInterval: 5000,
  });

  const { data: runs = [] } = useQuery({
    queryKey: ['agent-runs'],
    queryFn: getRuns,
    refetchInterval: 5000,
  });

  const completedCount = runs.filter((r) => r.status === 'COMPLETED').length;
  const degradedCount = runs.filter((r) => r.status === 'DEGRADED_PARTIAL').length;

  return (
    <div className="space-y-6 pb-10">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-white">Mission Control Dashboard</h2>
          <p className="text-xs text-slate-400">
            Real-time system health, execution telemetry, and recent agent trajectories.
          </p>
        </div>
        <button
          type="button"
          onClick={() => setActivePage('console')}
          className="px-4 py-2.5 rounded-xl bg-neon-cyan/20 hover:bg-neon-cyan/30 text-neon-cyan border border-neon-cyan/40 font-mono text-xs font-semibold flex items-center gap-2 transition-colors"
        >
          <Play className="w-3.5 h-3.5" /> New Agent Run
        </button>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="glass-card rounded-xl p-4 border border-white/10">
          <div className="flex items-center justify-between text-xs text-slate-400 mb-2">
            <span className="font-mono">ENGINE STATUS</span>
            <Activity className="w-4 h-4 text-neon-emerald" />
          </div>
          <p className="text-xl font-bold font-mono text-neon-emerald uppercase">
            {health?.status || 'ONLINE'}
          </p>
          <p className="text-[11px] text-slate-500 mt-1">
            Uptime: {health?.uptime_seconds ?? 0}s · Active: {health?.active_runs ?? 0}
          </p>
        </div>

        <div className="glass-card rounded-xl p-4 border border-white/10">
          <div className="flex items-center justify-between text-xs text-slate-400 mb-2">
            <span className="font-mono">TOTAL RUNS</span>
            <Cpu className="w-4 h-4 text-neon-cyan" />
          </div>
          <p className="text-xl font-bold font-mono text-white">{runs.length}</p>
          <p className="text-[11px] text-slate-500 mt-1">
            Includes pre-loaded showcase traces
          </p>
        </div>

        <div className="glass-card rounded-xl p-4 border border-white/10">
          <div className="flex items-center justify-between text-xs text-slate-400 mb-2">
            <span className="font-mono">NOMINAL COMPLETIONS</span>
            <CheckCircle2 className="w-4 h-4 text-neon-emerald" />
          </div>
          <p className="text-xl font-bold font-mono text-white">{completedCount}</p>
          <p className="text-[11px] text-slate-500 mt-1">
            Verified by Critic Pass
          </p>
        </div>

        <div className="glass-card rounded-xl p-4 border border-white/10">
          <div className="flex items-center justify-between text-xs text-slate-400 mb-2">
            <span className="font-mono">GRACEFUL DEGRADATIONS</span>
            <AlertTriangle className="w-4 h-4 text-neon-amber" />
          </div>
          <p className="text-xl font-bold font-mono text-neon-amber">{degradedCount}</p>
          <p className="text-[11px] text-slate-500 mt-1">
            Zero unhandled crashes
          </p>
        </div>
      </div>

      {/* Recent Runs Table */}
      <div className="glass-panel rounded-2xl border border-white/10 overflow-hidden">
        <div className="px-5 py-4 border-b border-white/10 flex items-center justify-between">
          <h3 className="text-sm font-semibold text-white">Recent Execution Trajectories</h3>
          <span className="text-xs font-mono text-slate-400">{runs.length} runs</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-white/5 text-slate-400 font-mono uppercase text-[11px]">
              <tr>
                <th className="px-4 py-3">Task ID</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Degradation</th>
                <th className="px-4 py-3">Confidence</th>
                <th className="px-4 py-3">Iters</th>
                <th className="px-4 py-3">Tokens</th>
                <th className="px-4 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5">
              {runs.map((run) => (
                <tr key={run.task_id} className="hover:bg-white/[0.03] transition-colors">
                  <td className="px-4 py-3 font-mono text-neon-cyan font-medium">
                    {run.task_id}
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className={`px-2 py-0.5 rounded-md font-mono text-[10px] font-bold ${
                        run.status === 'COMPLETED'
                          ? 'bg-neon-emerald/15 text-neon-emerald border border-neon-emerald/30'
                          : 'bg-neon-amber/15 text-neon-amber border border-neon-amber/30'
                      }`}
                    >
                      {run.status}
                    </span>
                  </td>
                  <td className="px-4 py-3 font-mono text-slate-300 text-[11px]">
                    {run.degradation_level}
                  </td>
                  <td className="px-4 py-3 font-mono text-white">
                    {Math.round((run.confidence ?? 0) * 100)}%
                  </td>
                  <td className="px-4 py-3 font-mono text-slate-300">{run.iterations}</td>
                  <td className="px-4 py-3 font-mono text-slate-300">{run.tokens}</td>
                  <td className="px-4 py-3 text-right">
                    <button
                      type="button"
                      onClick={() => loadRunForReplay(run.task_id)}
                      className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-white/5 hover:bg-neon-cyan/20 hover:text-neon-cyan text-slate-300 transition-colors font-mono text-[11px]"
                    >
                      <Eye className="w-3 h-3" /> Replay
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default DashboardPage;
