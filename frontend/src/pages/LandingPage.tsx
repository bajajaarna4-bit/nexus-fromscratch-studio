import React from 'react';
import { motion } from 'framer-motion';
import { Play, ShieldCheck, AlertTriangle, Sparkles, ArrowRight, Cpu, Lock, Layers } from 'lucide-react';
import { useAgentStore } from '../store/useAgentStore';

export const LandingPage: React.FC = () => {
  const startNewRun = useAgentStore((s) => s.startNewRun);
  const setActivePage = useAgentStore((s) => s.setActivePage);

  const launchDemo = async (goal: string, context: Record<string, any> = {}) => {
    await startNewRun(goal, context);
  };

  return (
    <div className="space-y-8 pb-10">
      {/* Hero Banner */}
      <motion.section
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.45 }}
        className="glass-panel rounded-2xl p-8 md:p-12 border border-neon-cyan/25 relative overflow-hidden"
      >
        <div className="absolute -top-24 -right-24 w-72 h-72 bg-neon-cyan/15 rounded-full blur-3xl pointer-events-none" />
        <div className="absolute -bottom-24 -left-24 w-72 h-72 bg-neon-violet/15 rounded-full blur-3xl pointer-events-none" />

        <div className="relative z-10 max-w-3xl space-y-5">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-neon-cyan/10 border border-neon-cyan/30 text-neon-cyan text-xs font-mono">
            <Sparkles className="w-3.5 h-3.5" /> EXPLICIT REACT STATE MACHINE · ZERO-TRUST SANDBOX
          </div>

          <h2 className="text-3xl md:text-5xl font-bold tracking-tight text-white leading-tight">
            Autonomous Planning with{' '}
            <span className="text-transparent bg-clip-text bg-gradient-to-r from-neon-cyan via-neon-violet to-neon-emerald">
              Verifiable Reasoning
            </span>
          </h2>

          <p className="text-slate-300 text-base md:text-lg leading-relaxed">
            NEXUS-ReAct executes complex goals through an explicit{' '}
            <span className="font-mono text-neon-cyan">OBSERVE → THINK → ACT → REFLECT</span>{' '}
            state machine—protected by AST-isolated sandboxing, self-critique grounding passes,
            and a 4-tier graceful degradation ladder.
          </p>

          <div className="flex flex-wrap gap-3 pt-2">
            <button
              type="button"
              onClick={() => setActivePage('console')}
              className="px-5 py-3 rounded-xl bg-gradient-to-r from-neon-cyan to-blue-500 text-slate-950 font-semibold text-sm flex items-center gap-2 hover:opacity-95 transition-opacity shadow-glow-cyan"
            >
              Open Live Run Console <ArrowRight className="w-4 h-4" />
            </button>
            <button
              type="button"
              onClick={() => setActivePage('evaluation')}
              className="px-5 py-3 rounded-xl glass-card border border-white/15 text-slate-100 font-medium text-sm hover:border-neon-violet/50 transition-colors"
            >
              Run Benchmark Suite
            </button>
          </div>
        </div>
      </motion.section>

      {/* Pre-Loaded Showcase Demo Scenarios */}
      <section className="space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-lg font-semibold text-white">Pre-Loaded Interactive Demo Scenarios</h3>
            <p className="text-xs text-slate-400">
              Launch any scenario to watch the live Observe → Think → Act → Reflect state machine in real time.
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {/* Scenario A */}
          <div className="glass-card rounded-2xl p-5 border border-neon-cyan/20 flex flex-col justify-between space-y-4">
            <div className="space-y-2">
              <span className="inline-block px-2.5 py-0.5 rounded-md bg-neon-cyan/15 text-neon-cyan font-mono text-[11px] font-bold">
                SCENARIO A · NOMINAL LOOP
              </span>
              <h4 className="font-semibold text-white">Multi-Step Sales & Math Analysis</h4>
              <p className="text-xs text-slate-400 leading-relaxed">
                Queries the FY2026 quarterly sales dataset, computes regional totals via the math
                calculator, passes critic verification, and delivers a grounded brief.
              </p>
            </div>
            <button
              type="button"
              onClick={() =>
                launchDemo(
                  'Analyze quarterly sales dataset, compute Q4 total global revenue, and summarize regional performance.'
                )
              }
              className="w-full py-2.5 px-4 rounded-xl bg-neon-cyan/15 hover:bg-neon-cyan/25 text-neon-cyan border border-neon-cyan/30 font-mono text-xs font-semibold flex items-center justify-center gap-2 transition-colors"
            >
              <Play className="w-3.5 h-3.5" /> Launch Scenario A
            </button>
          </div>

          {/* Scenario B */}
          <div className="glass-card rounded-2xl p-5 border border-neon-amber/20 flex flex-col justify-between space-y-4">
            <div className="space-y-2">
              <span className="inline-block px-2.5 py-0.5 rounded-md bg-neon-amber/15 text-neon-amber font-mono text-[11px] font-bold">
                SCENARIO B · SELF-CRITIQUE CATCH
              </span>
              <h4 className="font-semibold text-white">Critic Rejects Ungrounded Answer</h4>
              <p className="text-xs text-slate-400 leading-relaxed">
                Agent attempts an unverified demographic answer on step 1. The Critic Pass scores
                grounding at 0.15, rejects it, and forces a replan with empirical search.
              </p>
            </div>
            <button
              type="button"
              onClick={() =>
                launchDemo(
                  'Determine population demographic delta between Metropolis Alpha and Cyberia Prime.',
                  { force_bad_first_step: true }
                )
              }
              className="w-full py-2.5 px-4 rounded-xl bg-neon-amber/15 hover:bg-neon-amber/25 text-neon-amber border border-neon-amber/30 font-mono text-xs font-semibold flex items-center justify-center gap-2 transition-colors"
            >
              <ShieldCheck className="w-3.5 h-3.5" /> Launch Scenario B
            </button>
          </div>

          {/* Scenario C */}
          <div className="glass-card rounded-2xl p-5 border border-neon-rose/20 flex flex-col justify-between space-y-4">
            <div className="space-y-2">
              <span className="inline-block px-2.5 py-0.5 rounded-md bg-neon-rose/15 text-neon-rose font-mono text-[11px] font-bold">
                SCENARIO C · FORCED DEGRADATION
              </span>
              <h4 className="font-semibold text-white">4-Tier Graceful Degradation Ladder</h4>
              <p className="text-xs text-slate-400 leading-relaxed">
                Simulates a computational cluster failure. Watch the agent retry (L1), reroute to a
                fallback tool (L2), simplify its plan (L3), and return a high-confidence partial answer.
              </p>
            </div>
            <button
              type="button"
              onClick={() =>
                launchDemo('Execute complex statistical simulation on external server.', {
                  force_degrade: true,
                })
              }
              className="w-full py-2.5 px-4 rounded-xl bg-neon-rose/15 hover:bg-neon-rose/25 text-neon-rose border border-neon-rose/30 font-mono text-xs font-semibold flex items-center justify-center gap-2 transition-colors"
            >
              <AlertTriangle className="w-3.5 h-3.5" /> Launch Scenario C
            </button>
          </div>
        </div>
      </section>

      {/* Architecture Highlights */}
      <section className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="glass-card rounded-xl p-5 border border-white/10">
          <Cpu className="w-5 h-5 text-neon-cyan mb-2.5" />
          <h4 className="font-semibold text-sm text-white mb-1">Pydantic v2 Strict Schemas</h4>
          <p className="text-xs text-slate-400">
            Every THINK step emits validated JSON plans with sub-goals, rationale, and calibrated confidence.
          </p>
        </div>
        <div className="glass-card rounded-xl p-5 border border-white/10">
          <Lock className="w-5 h-5 text-neon-violet mb-2.5" />
          <h4 className="font-semibold text-sm text-white mb-1">AST & SSRF Sandboxing</h4>
          <p className="text-xs text-slate-400">
            Code runner blocks dangerous imports/reflection; HTTP fetch blocks private IP ranges & metadata.
          </p>
        </div>
        <div className="glass-card rounded-xl p-5 border border-white/10">
          <Layers className="w-5 h-5 text-neon-emerald mb-2.5" />
          <h4 className="font-semibold text-sm text-white mb-1">Trajectory Distillation</h4>
          <p className="text-xs text-slate-400">
            High-reward runs are logged and exported in SFT and DPO JSONL formats for continuous improvement.
          </p>
        </div>
      </section>
    </div>
  );
};

export default LandingPage;
