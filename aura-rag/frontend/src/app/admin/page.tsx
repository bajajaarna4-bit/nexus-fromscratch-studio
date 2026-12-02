"use client";

import { Shield, Sliders } from "lucide-react";
import { GlassCard } from "@/components/ui/GlassCard";
import { useAuraStore } from "@/lib/store";

export default function AdminPage() {
  const {
    confidenceHigh,
    confidenceMedium,
    enableWebFallback,
    llmProvider,
    reducedMotion,
    toggleReducedMotion,
    setSettings,
  } = useAuraStore();

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-white">Workspace Admin &amp; Guardrails</h1>
        <p className="text-sm text-slate-300">
          Configure confidence thresholds, provider routing, web fallback, and accessibility.
        </p>
      </div>

      <div className="grid gap-5 md:grid-cols-2">
        <GlassCard>
          <div className="mb-4 flex items-center gap-2">
            <Sliders className="h-5 w-5 text-cyan-400" />
            <h2 className="font-display text-base font-semibold text-white">
              Confidence &amp; Provider Settings
            </h2>
          </div>
          <div className="space-y-4 text-sm">
            <div>
              <label className="mb-1 block text-xs text-slate-300">
                High Confidence Threshold: {confidenceHigh.toFixed(2)}
              </label>
              <input
                type="range"
                min="0.6"
                max="0.95"
                step="0.05"
                value={confidenceHigh}
                onChange={(e) => setSettings({ confidenceHigh: Number(e.target.value) })}
                className="w-full accent-cyan-400"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs text-slate-300">
                Medium Confidence Threshold: {confidenceMedium.toFixed(2)}
              </label>
              <input
                type="range"
                min="0.3"
                max="0.7"
                step="0.05"
                value={confidenceMedium}
                onChange={(e) => setSettings({ confidenceMedium: Number(e.target.value) })}
                className="w-full accent-violet-400"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs text-slate-300">Active LLM Provider</label>
              <select
                value={llmProvider}
                onChange={(e) => setSettings({ llmProvider: e.target.value })}
                className="w-full rounded-xl border border-white/10 bg-slate-950/60 px-3 py-2 text-sm text-white"
              >
                <option value="gemini-1.5-pro">Google Gemini 1.5 Pro</option>
                <option value="claude-3-5-sonnet">Anthropic Claude 3.5 Sonnet</option>
                <option value="gpt-4o">OpenAI GPT-4o</option>
                <option value="ollama-llama3.1">Local Ollama (Llama 3.1)</option>
              </select>
            </div>
          </div>
        </GlassCard>

        <GlassCard>
          <div className="mb-4 flex items-center gap-2">
            <Shield className="h-5 w-5 text-emerald-400" />
            <h2 className="font-display text-base font-semibold text-white">
              Fallback &amp; Accessibility
            </h2>
          </div>
          <div className="space-y-4 text-sm">
            <label className="flex items-center justify-between rounded-xl border border-white/10 bg-white/5 p-3">
              <span>Automatic Web Search Fallback on Low Confidence</span>
              <input
                type="checkbox"
                checked={enableWebFallback}
                onChange={(e) => setSettings({ enableWebFallback: e.target.checked })}
                className="h-4 w-4 accent-cyan-400"
              />
            </label>

            <label className="flex items-center justify-between rounded-xl border border-white/10 bg-white/5 p-3">
              <span>Reduced Motion Mode (Disable 3D Rotation)</span>
              <input
                type="checkbox"
                checked={reducedMotion}
                onChange={toggleReducedMotion}
                className="h-4 w-4 accent-cyan-400"
              />
            </label>
          </div>
        </GlassCard>
      </div>
    </div>
  );
}
