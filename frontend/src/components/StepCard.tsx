import React from 'react';
import { motion } from 'framer-motion';
import { Brain, Zap, ShieldCheck, Eye, Clock, CheckCircle2, XCircle } from 'lucide-react';
import { StepTrace } from '../types/agent';

interface StepCardProps {
  trace: StepTrace;
  index: number;
}

export const StepCard: React.FC<StepCardProps> = React.memo(({ trace, index }) => {
  const criticPassed = trace.reflection?.passed ?? true;

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25, delay: Math.min(index * 0.04, 0.25) }}
      className="glass-card rounded-xl p-4 border border-white/10 hover:border-neon-cyan/30 transition-colors gpu-layer"
    >
      <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
        <div className="flex items-center gap-2">
          <span className="px-2 py-0.5 rounded-md bg-neon-cyan/15 text-neon-cyan font-mono text-xs font-bold border border-neon-cyan/30">
            STEP #{trace.step_index}
          </span>
          <span className="text-xs font-mono text-slate-400">
            State: <strong className="text-white">{trace.state}</strong>
          </span>
          {trace.degradation_level !== 'LEVEL_0_NOMINAL' && (
            <span className="px-2 py-0.5 rounded-md bg-neon-amber/15 text-neon-amber font-mono text-[10px] border border-neon-amber/30">
              {trace.degradation_level}
            </span>
          )}
        </div>
        <div className="flex items-center gap-3 text-[11px] font-mono text-slate-400">
          <span className="flex items-center gap-1">
            <Clock className="w-3 h-3 text-slate-500" /> {trace.latency_ms.toFixed(1)}ms
          </span>
          <span>{trace.tokens_used} tok</span>
          <span>${trace.cost_usd.toFixed(5)}</span>
        </div>
      </div>

      <div className="space-y-2.5 text-xs">
        {trace.observation && (
          <div className="p-2.5 rounded-lg bg-slate-900/70 border border-white/5">
            <div className="flex items-center gap-1.5 text-neon-cyan font-mono font-semibold mb-1">
              <Eye className="w-3.5 h-3.5" /> OBSERVE
            </div>
            <p className="text-slate-300 font-mono text-[11px] line-clamp-2">
              Elapsed: {trace.observation.elapsed_seconds ?? 0}s · Working memory:{' '}
              {trace.observation.working_memory_items ?? 0} items
            </p>
          </div>
        )}

        {trace.thought && (
          <div className="p-2.5 rounded-lg bg-neon-violet/5 border border-neon-violet/20">
            <div className="flex items-center justify-between mb-1">
              <span className="flex items-center gap-1.5 text-neon-violet font-mono font-semibold">
                <Brain className="w-3.5 h-3.5" /> THINK
              </span>
              <span className="font-mono text-[11px] text-neon-violet">
                Confidence: {Math.round(trace.thought.confidence * 100)}%
              </span>
            </div>
            <p className="text-slate-200 leading-relaxed">{trace.thought.goal_analysis}</p>
          </div>
        )}

        {trace.action && (
          <div className="p-2.5 rounded-lg bg-neon-emerald/5 border border-neon-emerald/20">
            <div className="flex items-center gap-1.5 text-neon-emerald font-mono font-semibold mb-1">
              <Zap className="w-3.5 h-3.5" /> ACT ·{' '}
              {trace.action.tool_name || trace.action.action_type}
            </div>
            <p className="text-slate-300 mb-1">{trace.action.rationale}</p>
            {trace.action.tool_name && (
              <pre className="text-[11px] font-mono text-slate-400 bg-black/40 p-2 rounded overflow-x-auto">
                {JSON.stringify(trace.action.arguments, null, 2)}
              </pre>
            )}
          </div>
        )}

        {trace.reflection && (
          <div
            className={`p-2.5 rounded-lg border ${
              criticPassed
                ? 'bg-neon-amber/5 border-neon-amber/20'
                : 'bg-neon-rose/10 border-neon-rose/30'
            }`}
          >
            <div className="flex items-center justify-between mb-1">
              <span
                className={`flex items-center gap-1.5 font-mono font-semibold ${
                  criticPassed ? 'text-neon-amber' : 'text-neon-rose'
                }`}
              >
                <ShieldCheck className="w-3.5 h-3.5" /> REFLECT (CRITIC PASS)
              </span>
              <span className="flex items-center gap-1 font-mono text-[11px]">
                {criticPassed ? (
                  <CheckCircle2 className="w-3.5 h-3.5 text-neon-emerald" />
                ) : (
                  <XCircle className="w-3.5 h-3.5 text-neon-rose" />
                )}
                Score: {(trace.reflection.overall_score * 100).toFixed(0)}%
              </span>
            </div>
            <p className="text-slate-200">{trace.reflection.feedback}</p>
            <div className="flex gap-4 mt-1.5 text-[10px] font-mono text-slate-400">
              <span>Correctness: {(trace.reflection.correctness * 100).toFixed(0)}%</span>
              <span>Completeness: {(trace.reflection.completeness * 100).toFixed(0)}%</span>
              <span>Grounding: {(trace.reflection.grounding * 100).toFixed(0)}%</span>
            </div>
          </div>
        )}
      </div>
    </motion.div>
  );
});
