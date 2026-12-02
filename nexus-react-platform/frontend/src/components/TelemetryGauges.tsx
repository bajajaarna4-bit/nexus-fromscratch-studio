import React from 'react';
import { motion } from 'framer-motion';
import { Activity, Cpu, DollarSign, ShieldAlert, Gauge } from 'lucide-react';
import { DegradationLevel } from '../types/agent';

interface TelemetryGaugesProps {
  iteration: number;
  maxIterations?: number;
  confidence: number;
  tokensUsed: number;
  maxTokens?: number;
  costUsd: number;
  degradationLevel: DegradationLevel;
}

const DEGRADATION_LABELS: Record<DegradationLevel, { label: string; color: string; desc: string }> = {
  LEVEL_0_NOMINAL: {
    label: 'L0 · NOMINAL',
    color: 'text-neon-emerald border-neon-emerald/40 bg-neon-emerald/10',
    desc: 'Primary model & tools operating normally',
  },
  LEVEL_1_RETRY: {
    label: 'L1 · BACKOFF RETRY',
    color: 'text-neon-cyan border-neon-cyan/40 bg-neon-cyan/10',
    desc: 'Transient failure: exponential backoff active',
  },
  LEVEL_2_FALLBACK: {
    label: 'L2 · FALLBACK ROUTE',
    color: 'text-neon-amber border-neon-amber/40 bg-neon-amber/10',
    desc: 'Switched to fallback tool / secondary model',
  },
  LEVEL_3_SIMPLIFY: {
    label: 'L3 · PLAN SIMPLIFIED',
    color: 'text-orange-400 border-orange-400/40 bg-orange-400/10',
    desc: 'Pruned secondary sub-goals to preserve core',
  },
  LEVEL_4_PARTIAL: {
    label: 'L4 · PARTIAL DELIVERY',
    color: 'text-neon-rose border-neon-rose/40 bg-neon-rose/10',
    desc: 'Returning best partial answer + diagnostic',
  },
};

export const TelemetryGauges: React.FC<TelemetryGaugesProps> = React.memo(
  ({
    iteration,
    maxIterations = 10,
    confidence,
    tokensUsed,
    maxTokens = 50000,
    costUsd,
    degradationLevel,
  }) => {
    const iterPct = Math.min(100, (iteration / maxIterations) * 100);
    const confPct = Math.round(confidence * 100);
    const tokenPct = Math.min(100, (tokensUsed / maxTokens) * 100);
    const degInfo = DEGRADATION_LABELS[degradationLevel] || DEGRADATION_LABELS.LEVEL_0_NOMINAL;

    return (
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
        {/* Iteration Meter */}
        <div className="glass-card rounded-xl p-3.5 border border-white/10">
          <div className="flex items-center justify-between text-xs text-slate-400 mb-1.5">
            <span className="flex items-center gap-1.5 font-mono">
              <Activity className="w-3.5 h-3.5 text-neon-cyan" /> ITERATIONS
            </span>
            <span className="font-mono text-white font-semibold">
              {iteration} / {maxIterations}
            </span>
          </div>
          <div className="h-1.5 w-full bg-slate-800/80 rounded-full overflow-hidden">
            <motion.div
              className="h-full bg-gradient-to-r from-neon-cyan to-neon-violet origin-left"
              initial={{ scaleX: 0 }}
              animate={{ scaleX: iterPct / 100 }}
              transition={{ duration: 0.35 }}
            />
          </div>
        </div>

        {/* Confidence Gauge */}
        <div className="glass-card rounded-xl p-3.5 border border-white/10">
          <div className="flex items-center justify-between text-xs text-slate-400 mb-1.5">
            <span className="flex items-center gap-1.5 font-mono">
              <Gauge className="w-3.5 h-3.5 text-neon-emerald" /> CONFIDENCE
            </span>
            <span className="font-mono text-neon-emerald font-semibold">{confPct}%</span>
          </div>
          <div className="h-1.5 w-full bg-slate-800/80 rounded-full overflow-hidden">
            <motion.div
              className={`h-full origin-left ${
                confPct >= 80
                  ? 'bg-neon-emerald'
                  : confPct >= 50
                  ? 'bg-neon-amber'
                  : 'bg-neon-rose'
              }`}
              initial={{ scaleX: 0 }}
              animate={{ scaleX: confidence }}
              transition={{ duration: 0.35 }}
            />
          </div>
        </div>

        {/* Token Burn */}
        <div className="glass-card rounded-xl p-3.5 border border-white/10">
          <div className="flex items-center justify-between text-xs text-slate-400 mb-1.5">
            <span className="flex items-center gap-1.5 font-mono">
              <Cpu className="w-3.5 h-3.5 text-neon-violet" /> TOKENS
            </span>
            <span className="font-mono text-white font-semibold">
              {tokensUsed.toLocaleString()}
            </span>
          </div>
          <div className="h-1.5 w-full bg-slate-800/80 rounded-full overflow-hidden">
            <motion.div
              className="h-full bg-neon-violet origin-left"
              initial={{ scaleX: 0 }}
              animate={{ scaleX: tokenPct / 100 }}
              transition={{ duration: 0.35 }}
            />
          </div>
        </div>

        {/* Cost Meter */}
        <div className="glass-card rounded-xl p-3.5 border border-white/10">
          <div className="flex items-center justify-between text-xs text-slate-400 mb-1.5">
            <span className="flex items-center gap-1.5 font-mono">
              <DollarSign className="w-3.5 h-3.5 text-neon-amber" /> RUN COST
            </span>
            <span className="font-mono text-white font-semibold">
              ${costUsd.toFixed(4)}
            </span>
          </div>
          <p className="text-[11px] text-slate-500 font-mono truncate">
            Budget cap: $0.5000
          </p>
        </div>

        {/* Graceful Degradation Ladder Indicator */}
        <div className={`rounded-xl p-3.5 border ${degInfo.color}`}>
          <div className="flex items-center justify-between text-xs font-mono font-bold mb-1">
            <span className="flex items-center gap-1.5">
              <ShieldAlert className="w-3.5 h-3.5" /> {degInfo.label}
            </span>
          </div>
          <p className="text-[11px] opacity-85 truncate">{degInfo.desc}</p>
        </div>
      </div>
    );
  }
);
