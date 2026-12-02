import React, { useEffect, useState } from 'react';
import { Play, RotateCcw, CheckCircle2, Clock, Sparkles, AlertTriangle } from 'lucide-react';
import { useAgentStore } from '../store/useAgentStore';
import { connectAgentStream } from '../services/api';
import { ReActLoopVisualizer } from '../components/ReActLoopVisualizer';
import { TelemetryGauges } from '../components/TelemetryGauges';
import { StepCard } from '../components/StepCard';

export const RunConsolePage: React.FC = () => {
  const {
    currentTaskId,
    goalInput,
    lastContext,
    setGoalInput,
    isRunning,
    currentState,
    iteration,
    confidence,
    tokensUsed,
    costUsd,
    degradationLevel,
    subGoals,
    currentThought,
    currentObservation,
    currentReflection,
    liveSteps,
    finalResult,
    startNewRun,
    handleStreamEvent,
    resetRun,
  } = useAgentStore();

  const [forceBadStep, setForceBadStep] = useState(false);
  const [forceDegrade, setForceDegrade] = useState(false);

  // Connect to live WebSocket/SSE stream whenever currentTaskId changes
  useEffect(() => {
    if (!currentTaskId) return;
    const disconnect = connectAgentStream(currentTaskId, handleStreamEvent, undefined, {
      goal: goalInput,
      force_bad_first_step: Boolean(lastContext?.force_bad_first_step),
      force_degrade: Boolean(lastContext?.force_degrade),
    });
    return () => disconnect();
  }, [currentTaskId, handleStreamEvent]);

  const handleLaunch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!goalInput.trim() || isRunning) return;
    await startNewRun(goalInput, {
      force_bad_first_step: forceBadStep,
      force_degrade: forceDegrade,
    });
  };

  return (
    <div className="space-y-6 pb-12">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-2xl font-bold text-white">Live ReAct Run Console</h2>
          <p className="text-xs text-slate-400">
            Execute autonomous planning loops with real-time WebSocket state streaming and critic auditing.
          </p>
        </div>
        {currentTaskId && (
          <span className="px-3 py-1 rounded-full glass-card border border-neon-cyan/30 font-mono text-xs text-neon-cyan">
            TASK: {currentTaskId}
          </span>
        )}
      </div>

      {/* Prompt Launcher */}
      <form onSubmit={handleLaunch} className="glass-panel rounded-2xl p-5 border border-white/10 space-y-4">
        <div className="flex flex-col md:flex-row gap-3">
          <input
            type="text"
            value={goalInput}
            onChange={(e) => setGoalInput(e.target.value)}
            placeholder="Enter a multi-step planning goal..."
            aria-label="Agent Goal Input"
            className="flex-1 bg-slate-950/80 border border-white/15 focus:border-neon-cyan rounded-xl px-4 py-3 text-sm text-white placeholder-slate-500 outline-none transition-colors"
          />
          <button
            type="submit"
            disabled={isRunning || !goalInput.trim()}
            className="px-6 py-3 rounded-xl bg-gradient-to-r from-neon-cyan to-blue-500 disabled:opacity-50 text-slate-950 font-semibold text-sm flex items-center justify-center gap-2 shadow-glow-cyan transition-opacity"
          >
            <Play className="w-4 h-4" /> {isRunning ? 'Executing...' : 'Launch Agent'}
          </button>
          <button
            type="button"
            onClick={resetRun}
            disabled={isRunning}
            className="px-4 py-3 rounded-xl glass-card border border-white/10 hover:border-white/25 text-slate-300 text-sm flex items-center justify-center gap-2 disabled:opacity-40"
          >
            <RotateCcw className="w-4 h-4" /> Reset
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-5 text-xs text-slate-400">
          <label className="flex items-center gap-2 cursor-pointer">
            <input
              type="checkbox"
              checked={forceBadStep}
              onChange={(e) => setForceBadStep(e.target.checked)}
              className="rounded border-white/20 bg-slate-900 text-neon-amber focus:ring-neon-amber"
            />
            <span>Simulate Critic Rejection (Self-Critique Demo)</span>
          </label>
          <label className="flex items-center gap-2 cursor-pointer">
            <input
              type="checkbox"
              checked={forceDegrade}
              onChange={(e) => setForceDegrade(e.target.checked)}
              className="rounded border-white/20 bg-slate-900 text-neon-rose focus:ring-neon-rose"
            />
            <span>Simulate Tool Failure (Degradation Ladder Demo)</span>
          </label>
        </div>
      </form>

      {/* Live Telemetry Gauges */}
      <TelemetryGauges
        iteration={iteration}
        confidence={confidence}
        tokensUsed={tokensUsed}
        costUsd={costUsd}
        degradationLevel={degradationLevel}
      />

      {/* Visualizer + Live Stream Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left: Cyclic Ring & Sub-Goals */}
        <div className="lg:col-span-5 space-y-5">
          <div className="glass-panel rounded-2xl p-6 border border-white/10">
            <h3 className="text-xs font-mono uppercase tracking-wider text-slate-400 mb-4">
              State Machine Orbit
            </h3>
            <ReActLoopVisualizer
              activeState={currentState}
              isRunning={isRunning}
              degradationLevel={degradationLevel}
              iteration={iteration}
            />
          </div>

          {/* Sub-Goals Tracker */}
          <div className="glass-panel rounded-2xl p-5 border border-white/10 space-y-3">
            <h3 className="text-xs font-mono uppercase tracking-wider text-slate-400">
              Active Plan Sub-Goals
            </h3>
            {subGoals.length === 0 ? (
              <p className="text-xs text-slate-500 font-mono">
                Launch a task to decompose goal into verifiable sub-goals.
              </p>
            ) : (
              <div className="space-y-2">
                {subGoals.map((sg) => (
                  <div
                    key={sg.id}
                    className="p-3 rounded-xl bg-white/[0.03] border border-white/10 flex items-start gap-2.5"
                  >
                    {sg.status === 'COMPLETED' ? (
                      <CheckCircle2 className="w-4 h-4 text-neon-emerald shrink-0 mt-0.5" />
                    ) : sg.status === 'SKIPPED' ? (
                      <AlertTriangle className="w-4 h-4 text-neon-amber shrink-0 mt-0.5" />
                    ) : (
                      <Clock className="w-4 h-4 text-neon-cyan shrink-0 mt-0.5" />
                    )}
                    <div className="min-w-0 flex-1">
                      <p className="text-xs font-medium text-slate-100">{sg.description}</p>
                      {sg.result_summary && (
                        <p className="text-[11px] text-slate-400 mt-0.5">{sg.result_summary}</p>
                      )}
                    </div>
                    <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-white/5 text-slate-400">
                      {sg.status}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Right: Live Streaming Thought & Final Answer */}
        <div className="lg:col-span-7 space-y-5">
          {/* Live Phase Inspector */}
          {(isRunning || currentThought) && !finalResult && (
            <div className="glass-panel rounded-2xl p-5 border border-neon-cyan/30 space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-mono text-neon-cyan font-semibold flex items-center gap-2">
                  <Sparkles className="w-4 h-4 animate-pulse" /> LIVE STREAMING PHASE: {currentState}
                </span>
              </div>
              {currentThought && (
                <p className="text-xs text-slate-200 bg-black/30 p-3 rounded-xl border border-white/5">
                  <strong className="text-neon-violet font-mono">THOUGHT: </strong>
                  {currentThought.goal_analysis}
                </p>
              )}
              {currentObservation && (
                <pre className="text-[11px] font-mono text-slate-300 bg-black/40 p-3 rounded-xl overflow-x-auto max-h-40">
                  {JSON.stringify(currentObservation, null, 2)}
                </pre>
              )}
              {currentReflection && (
                <p className="text-xs text-neon-amber bg-neon-amber/10 p-3 rounded-xl border border-neon-amber/20">
                  <strong className="font-mono">CRITIC: </strong>
                  {currentReflection.feedback}
                </p>
              )}
            </div>
          )}

          {/* Final / Partial Answer */}
          {finalResult && (
            <div
              className={`glass-panel rounded-2xl p-6 border ${
                finalResult.status === 'COMPLETED'
                  ? 'border-neon-emerald/40 shadow-glow-emerald'
                  : 'border-neon-amber/40 shadow-glow-amber'
              }`}
            >
              <div className="flex items-center justify-between mb-3">
                <span className="font-mono text-xs font-bold uppercase tracking-wider text-neon-emerald">
                  {finalResult.status === 'COMPLETED'
                    ? 'VERIFIED FINAL RESPONSE'
                    : 'GRACEFUL DEGRADATION PARTIAL RESPONSE'}
                </span>
                <span className="font-mono text-xs text-slate-400">
                  {finalResult.total_duration_seconds}s · {finalResult.total_tool_calls} tool calls
                </span>
              </div>
              <div className="prose prose-invert prose-sm max-w-none whitespace-pre-wrap text-slate-200 text-sm leading-relaxed">
                {finalResult.final_answer}
              </div>
            </div>
          )}

          {/* Step Timeline */}
          <div className="space-y-3">
            <h3 className="text-xs font-mono uppercase tracking-wider text-slate-400">
              Execution Step Trace ({liveSteps.length})
            </h3>
            {liveSteps.length === 0 ? (
              <div className="glass-card rounded-2xl p-8 text-center border border-white/5">
                <p className="text-xs font-mono text-slate-500">
                  Step-by-step OBSERVE → THINK → ACT → REFLECT cards will appear here.
                </p>
              </div>
            ) : (
              liveSteps.map((trace, idx) => (
                <StepCard key={trace.step_index} trace={trace} index={idx} />
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default RunConsolePage;
