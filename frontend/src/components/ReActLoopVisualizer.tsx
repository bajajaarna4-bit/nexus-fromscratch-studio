import React from 'react';
import { motion } from 'framer-motion';
import { Eye, Brain, Zap, ShieldCheck, CheckCircle2, AlertTriangle } from 'lucide-react';
import { AgentState, DegradationLevel } from '../types/agent';

interface ReActLoopVisualizerProps {
  activeState: AgentState;
  isRunning: boolean;
  degradationLevel: DegradationLevel;
  iteration: number;
}

const NODES: Array<{
  id: AgentState;
  label: string;
  sub: string;
  icon: React.FC<{ className?: string }>;
  color: string;
  glow: string;
  positionClass: string;
}> = [
  {
    id: 'OBSERVE',
    label: 'OBSERVE',
    sub: 'Context & Memory',
    icon: Eye,
    color: 'text-neon-cyan border-neon-cyan/50',
    glow: 'shadow-glow-cyan bg-neon-cyan/15',
    positionClass: 'top-2 left-1/2 -translate-x-1/2',
  },
  {
    id: 'THINK',
    label: 'THINK',
    sub: 'Pydantic Plan',
    icon: Brain,
    color: 'text-neon-violet border-neon-violet/50',
    glow: 'shadow-glow-violet bg-neon-violet/15',
    positionClass: 'right-2 top-1/2 -translate-y-1/2',
  },
  {
    id: 'ACT',
    label: 'ACT',
    sub: 'Sandboxed Tool',
    icon: Zap,
    color: 'text-neon-emerald border-neon-emerald/50',
    glow: 'shadow-glow-emerald bg-neon-emerald/15',
    positionClass: 'bottom-2 left-1/2 -translate-x-1/2',
  },
  {
    id: 'REFLECT',
    label: 'REFLECT',
    sub: 'Critic Pass',
    icon: ShieldCheck,
    color: 'text-neon-amber border-neon-amber/50',
    glow: 'shadow-glow-amber bg-neon-amber/15',
    positionClass: 'left-2 top-1/2 -translate-y-1/2',
  },
];

export const ReActLoopVisualizer: React.FC<ReActLoopVisualizerProps> = React.memo(
  ({ activeState, isRunning, degradationLevel, iteration }) => {
    const isDegraded = degradationLevel !== 'LEVEL_0_NOMINAL';

    return (
      <div
        className="relative w-full max-w-[360px] aspect-square mx-auto flex items-center justify-center select-none gpu-layer"
        role="region"
        aria-label="ReAct Agent State Machine Visualizer"
      >
        {/* Outer rotating orbital ring */}
        <svg
          viewBox="0 0 240 240"
          className="absolute inset-0 w-full h-full pointer-events-none"
        >
          <defs>
            <linearGradient id="ringGrad" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#00F0FF" stopOpacity="0.6" />
              <stop offset="33%" stopColor="#A855F7" stopOpacity="0.6" />
              <stop offset="66%" stopColor="#00FFA3" stopOpacity="0.6" />
              <stop offset="100%" stopColor="#FFB800" stopOpacity="0.6" />
            </linearGradient>
          </defs>
          <circle
            cx="120"
            cy="120"
            r="84"
            fill="none"
            stroke="rgba(255,255,255,0.06)"
            strokeWidth="2"
          />
          <circle
            cx="120"
            cy="120"
            r="84"
            fill="none"
            stroke="url(#ringGrad)"
            strokeWidth="2.5"
            strokeDasharray="14 10"
            className={isRunning ? 'animate-spin-slow origin-center' : 'opacity-40'}
          />
        </svg>

        {/* Center Core Hub */}
        <motion.div
          animate={{
            scale: isRunning ? [1, 1.04, 1] : 1,
            opacity: 1,
          }}
          transition={{ duration: 2, repeat: isRunning ? Infinity : 0, ease: 'easeInOut' }}
          className={`relative z-10 w-28 h-28 rounded-full glass-panel flex flex-col items-center justify-center text-center border ${
            activeState === 'FINISH'
              ? 'border-neon-emerald/60 shadow-glow-emerald'
              : isDegraded
              ? 'border-neon-amber/60 shadow-glow-amber'
              : 'border-neon-cyan/40 shadow-glow-cyan'
          }`}
        >
          {activeState === 'FINISH' ? (
            <CheckCircle2 className="w-6 h-6 text-neon-emerald mb-1" />
          ) : isDegraded ? (
            <AlertTriangle className="w-6 h-6 text-neon-amber mb-1" />
          ) : (
            <span className="text-[10px] font-mono uppercase tracking-widest text-slate-400">
              CYCLE
            </span>
          )}
          <span className="text-sm font-mono font-bold text-white tracking-wider">
            {activeState}
          </span>
          <span className="text-[11px] font-mono text-neon-cyan mt-0.5">
            ITER #{iteration}
          </span>
        </motion.div>

        {/* 4 State Nodes */}
        {NODES.map((node) => {
          const Icon = node.icon;
          const isActive = activeState === node.id;

          return (
            <motion.div
              key={node.id}
              animate={{
                scale: isActive ? 1.1 : 1,
                opacity: isActive ? 1 : 0.68,
              }}
              transition={{ type: 'spring', stiffness: 320, damping: 24 }}
              className={`absolute ${node.positionClass} z-20 w-24 py-2 px-2.5 rounded-xl glass-card border flex flex-col items-center text-center transition-colors ${
                isActive ? `${node.color} ${node.glow}` : 'border-white/10 text-slate-400'
              }`}
            >
              <Icon className={`w-4 h-4 mb-1 ${isActive ? '' : 'text-slate-400'}`} />
              <span className="text-[11px] font-mono font-semibold tracking-wider">
                {node.label}
              </span>
              <span className="text-[9px] text-slate-400 truncate max-w-full">
                {node.sub}
              </span>
            </motion.div>
          );
        })}
      </div>
    );
  }
);
