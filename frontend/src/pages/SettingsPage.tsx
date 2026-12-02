import React, { useState } from 'react';
import { Settings, Save, CheckCircle2 } from 'lucide-react';

export const SettingsPage: React.FC = () => {
  const [provider, setProvider] = useState('simulation');
  const [maxIterations, setMaxIterations] = useState(10);
  const [criticThreshold, setCriticThreshold] = useState(0.75);
  const [tokenBudget, setTokenBudget] = useState(50000);
  const [saved, setSaved] = useState(false);

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    setSaved(true);
    setTimeout(() => setSaved(false), 2500);
  };

  return (
    <div className="space-y-6 pb-12 max-w-3xl">
      <div>
        <h2 className="text-2xl font-bold text-white">Engine & Security Settings</h2>
        <p className="text-xs text-slate-400">
          Configure LLM provider fallback chain, iteration caps, critic thresholds, and sandbox budgets.
        </p>
      </div>

      <form onSubmit={handleSave} className="glass-panel rounded-2xl p-6 border border-white/10 space-y-5">
        <div className="flex items-center gap-2 text-sm font-semibold text-white pb-2 border-b border-white/10">
          <Settings className="w-4 h-4 text-neon-cyan" /> Orchestrator Defaults
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-mono text-slate-400 mb-1.5">
              PRIMARY LLM PROVIDER
            </label>
            <select
              value={provider}
              onChange={(e) => setProvider(e.target.value)}
              className="w-full bg-slate-950/90 border border-white/15 rounded-xl px-3 py-2.5 text-xs font-mono text-white outline-none focus:border-neon-cyan"
            >
              <option value="simulation">Deterministic Simulation (Air-Gapped)</option>
              <option value="openai">OpenAI (GPT-4o / o3-mini)</option>
              <option value="anthropic">Anthropic (Claude 3.7 Sonnet)</option>
              <option value="gemini">Google Gemini (2.5 Pro / Flash)</option>
              <option value="ollama">Local Ollama</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-mono text-slate-400 mb-1.5">
              MAX ITERATION LIMIT
            </label>
            <input
              type="number"
              min={1}
              max={50}
              value={maxIterations}
              onChange={(e) => setMaxIterations(Number(e.target.value))}
              className="w-full bg-slate-950/90 border border-white/15 rounded-xl px-3 py-2.5 text-xs font-mono text-white outline-none focus:border-neon-cyan"
            />
          </div>

          <div>
            <label className="block text-xs font-mono text-slate-400 mb-1.5">
              CRITIC PASS THRESHOLD (0.0 – 1.0)
            </label>
            <input
              type="number"
              step="0.05"
              min={0.1}
              max={1.0}
              value={criticThreshold}
              onChange={(e) => setCriticThreshold(Number(e.target.value))}
              className="w-full bg-slate-950/90 border border-white/15 rounded-xl px-3 py-2.5 text-xs font-mono text-white outline-none focus:border-neon-cyan"
            />
          </div>

          <div>
            <label className="block text-xs font-mono text-slate-400 mb-1.5">
              MAX TOKEN BUDGET PER RUN
            </label>
            <input
              type="number"
              step="1000"
              min={1000}
              value={tokenBudget}
              onChange={(e) => setTokenBudget(Number(e.target.value))}
              className="w-full bg-slate-950/90 border border-white/15 rounded-xl px-3 py-2.5 text-xs font-mono text-white outline-none focus:border-neon-cyan"
            />
          </div>
        </div>

        <div className="pt-2 flex items-center gap-4">
          <button
            type="submit"
            className="px-5 py-2.5 rounded-xl bg-neon-cyan/20 hover:bg-neon-cyan/30 text-neon-cyan border border-neon-cyan/40 font-mono text-xs font-semibold flex items-center gap-2"
          >
            <Save className="w-3.5 h-3.5" /> Save Configuration
          </button>
          {saved && (
            <span className="text-xs font-mono text-neon-emerald flex items-center gap-1.5">
              <CheckCircle2 className="w-4 h-4" /> Settings applied
            </span>
          )}
        </div>
      </form>
    </div>
  );
};

export default SettingsPage;
