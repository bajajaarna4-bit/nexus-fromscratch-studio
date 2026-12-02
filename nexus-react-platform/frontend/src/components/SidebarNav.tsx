import React from 'react';
import {
  Sparkles,
  LayoutDashboard,
  Terminal,
  History,
  Wrench,
  Database,
  Award,
  Settings,
  Shield,
  Cpu,
} from 'lucide-react';
import { PageId, useAgentStore } from '../store/useAgentStore';

const NAV_ITEMS: Array<{ id: PageId; label: string; icon: React.FC<{ className?: string }> }> = [
  { id: 'landing', label: 'Overview', icon: Sparkles },
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { id: 'console', label: 'Run Console', icon: Terminal },
  { id: 'replay', label: 'Trace Replay', icon: History },
  { id: 'tools', label: 'Tool Plugins', icon: Wrench },
  { id: 'datasets', label: 'Datasets', icon: Database },
  { id: 'evaluation', label: 'Evaluation', icon: Award },
  { id: 'settings', label: 'Settings', icon: Settings },
  { id: 'admin', label: 'Admin & Audit', icon: Shield },
];

export const SidebarNav: React.FC = React.memo(() => {
  const activePage = useAgentStore((s) => s.activePage);
  const setActivePage = useAgentStore((s) => s.setActivePage);
  const isRunning = useAgentStore((s) => s.isRunning);

  return (
    <aside
      className="w-full md:w-64 shrink-0 glass-panel border-b md:border-b-0 md:border-r border-white/10 flex flex-col z-20"
      aria-label="Primary Navigation"
    >
      <div className="p-4 flex items-center justify-between md:justify-start gap-3 border-b border-white/10">
        <div className="flex items-center gap-2.5">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-neon-cyan/30 to-neon-violet/30 border border-neon-cyan/50 flex items-center justify-center shadow-glow-cyan">
            <Cpu className="w-5 h-5 text-neon-cyan" />
          </div>
          <div>
            <h1 className="font-mono font-bold text-sm tracking-wider text-white">
              NEXUS<span className="text-neon-cyan">-ReAct</span>
            </h1>
            <p className="text-[10px] font-mono text-slate-400">AUTONOMOUS ENGINE v1.0</p>
          </div>
        </div>
        {isRunning && (
          <span className="md:hidden px-2 py-0.5 text-[10px] font-mono bg-neon-emerald/20 text-neon-emerald rounded-full animate-pulse">
            LIVE
          </span>
        )}
      </div>

      <nav className="flex md:flex-col gap-1 p-2.5 overflow-x-auto md:overflow-y-auto flex-1">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const active = activePage === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => setActivePage(item.id)}
              aria-current={active ? 'page' : undefined}
              className={`flex items-center gap-3 px-3 py-2.5 rounded-xl text-xs font-medium whitespace-nowrap transition-all ${
                active
                  ? 'bg-neon-cyan/15 text-neon-cyan border border-neon-cyan/40 shadow-glow-cyan'
                  : 'text-slate-400 hover:text-slate-100 hover:bg-white/5 border border-transparent'
              }`}
            >
              <Icon className="w-4 h-4 shrink-0" />
              <span>{item.label}</span>
              {item.id === 'console' && isRunning && (
                <span className="ml-auto w-2 h-2 rounded-full bg-neon-emerald animate-ping" />
              )}
            </button>
          );
        })}
      </nav>

      <div className="hidden md:block p-3 border-t border-white/10 text-[11px] font-mono text-slate-500">
        <div className="flex items-center justify-between">
          <span>Zero-Trust Sandbox</span>
          <span className="text-neon-emerald">ACTIVE</span>
        </div>
        <div className="flex items-center justify-between mt-1">
          <span>Critic Pass</span>
          <span className="text-neon-cyan">ENABLED</span>
        </div>
      </div>
    </aside>
  );
});
