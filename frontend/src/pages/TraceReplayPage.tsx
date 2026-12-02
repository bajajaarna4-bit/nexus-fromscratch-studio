import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { History, ChevronLeft, ChevronRight, Play } from 'lucide-react';
import { getRuns } from '../services/api';
import { useAgentStore } from '../store/useAgentStore';
import { StepCard } from '../components/StepCard';
import { TelemetryGauges } from '../components/TelemetryGauges';

export const TraceReplayPage: React.FC = () => {
  const {
    selectedRunForReplay,
    replayStepIndex,
    setReplayStepIndex,
    loadRunForReplay,
  } = useAgentStore();

  const { data: runs = [] } = useQuery({
    queryKey: ['agent-runs'],
    queryFn: getRuns,
  });

  const trace = selectedRunForReplay?.trace || [];
  const visibleSteps = trace.slice(0, replayStepIndex + 1);

  return (
    <div className="space-y-6 pb-12">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-white">Trace Replay & Scrubber</h2>
          <p className="text-xs text-slate-400">
            Inspect persisted trajectories, critic evaluations, and degradation transitions step by step.
          </p>
        </div>

        <select
          aria-label="Select run to replay"
          value={selectedRunForReplay?.task_id || ''}
          onChange={(e) => e.target.value && loadRunForReplay(e.target.value)}
          className="bg-slate-900 border border-white/15 rounded-xl px-3 py-2 text-xs font-mono text-white outline-none focus:border-neon-cyan"
        >
          <option value="" disabled>
            Select an execution run...
          </option>
          {runs.map((r) => (
            <option key={r.task_id} value={r.task_id}>
              {r.task_id} ({r.status})
            </option>
          ))}
        </select>
      </div>

      {!selectedRunForReplay ? (
        <div className="glass-panel rounded-2xl p-10 text-center border border-white/10 space-y-3">
          <History className="w-10 h-10 text-neon-cyan mx-auto opacity-80" />
          <p className="text-sm text-slate-300">Select any run above or from the Dashboard to replay its trace.</p>
          {runs[0] && (
            <button
              type="button"
              onClick={() => loadRunForReplay(runs[0].task_id)}
              className="px-4 py-2 rounded-xl bg-neon-cyan/20 text-neon-cyan border border-neon-cyan/30 font-mono text-xs inline-flex items-center gap-2"
            >
              <Play className="w-3.5 h-3.5" /> Load {runs[0].task_id}
            </button>
          )}
        </div>
      ) : (
        <>
          <TelemetryGauges
            iteration={selectedRunForReplay.total_iterations}
            confidence={selectedRunForReplay.confidence}
            tokensUsed={selectedRunForReplay.total_tokens}
            costUsd={selectedRunForReplay.total_cost_usd}
            degradationLevel={selectedRunForReplay.degradation_level}
          />

          {trace.length > 0 && (
            <div className="glass-panel rounded-2xl p-4 border border-white/10 flex flex-wrap items-center justify-between gap-4">
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => setReplayStepIndex(Math.max(0, replayStepIndex - 1))}
                  disabled={replayStepIndex <= 0}
                  className="p-2 rounded-lg glass-card border border-white/10 disabled:opacity-40"
                  aria-label="Previous step"
                >
                  <ChevronLeft className="w-4 h-4" />
                </button>
                <span className="font-mono text-xs text-white px-2">
                  Step {replayStepIndex + 1} of {trace.length}
                </span>
                <button
                  type="button"
                  onClick={() => setReplayStepIndex(Math.min(trace.length - 1, replayStepIndex + 1))}
                  disabled={replayStepIndex >= trace.length - 1}
                  className="p-2 rounded-lg glass-card border border-white/10 disabled:opacity-40"
                  aria-label="Next step"
                >
                  <ChevronRight className="w-4 h-4" />
                </button>
              </div>
              <input
                type="range"
                min={0}
                max={trace.length - 1}
                value={replayStepIndex}
                onChange={(e) => setReplayStepIndex(Number(e.target.value))}
                aria-label="Step scrubber"
                className="flex-1 min-w-[200px] accent-neon-cyan"
              />
            </div>
          )}

          <div className="glass-panel rounded-2xl p-5 border border-neon-emerald/30">
            <h3 className="text-xs font-mono text-neon-emerald uppercase mb-2">Final Output</h3>
            <div className="text-sm text-slate-200 whitespace-pre-wrap">
              {selectedRunForReplay.final_answer}
            </div>
          </div>

          <div className="space-y-3">
            {visibleSteps.map((st, idx) => (
              <StepCard key={st.step_index} trace={st} index={idx} />
            ))}
          </div>
        </>
      )}
    </div>
  );
};

export default TraceReplayPage;
