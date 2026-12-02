"use client";

import { useState } from "react";
import {
  AlertTriangle,
  Globe,
  Send,
  Sparkles,
  ThumbsDown,
  ThumbsUp,
} from "lucide-react";
import { SplitPaneViewer } from "@/components/citations/SplitPaneViewer";
import { AgentTraceTimeline } from "@/components/trace/AgentTraceTimeline";
import { GlassCard } from "@/components/ui/GlassCard";
import { RadialGauge } from "@/components/ui/RadialGauge";
import { runLocalRagPipeline } from "@/lib/demo-engine";
import { useAuraStore } from "@/lib/store";
import type { ChatMessage, CitationDetail } from "@/types";

export default function ChatPage() {
  const {
    messages,
    addMessage,
    setFeedback,
    documents,
    setOrbState,
    setActiveCitation,
    confidenceHigh,
    confidenceMedium,
    enableWebFallback,
    addKnowledgeGap,
  } = useAuraStore();

  const [input, setInput] = useState("");
  const [forceWeb, setForceWeb] = useState(false);
  const [isRunning, setIsRunning] = useState(false);

  const handleSend = async (promptText?: string) => {
    const query = (promptText ?? input).trim();
    if (!query || isRunning) return;

    const userMsg: ChatMessage = {
      id: `user-${Date.now()}`,
      role: "user",
      content: query,
      created_at: new Date().toISOString(),
    };
    addMessage(userMsg);
    if (!promptText) setInput("");
    setIsRunning(true);

    setOrbState("retrieving");
    await new Promise((r) => setTimeout(r, 260));
    setOrbState("reranking");
    await new Promise((r) => setTimeout(r, 220));
    setOrbState("generating");
    await new Promise((r) => setTimeout(r, 240));

    const res = runLocalRagPipeline(query, documents, {
      forceWeb,
      enableWebFallback,
      highThreshold: confidenceHigh,
      mediumThreshold: confidenceMedium,
    });

    if (res.used_web_fallback) {
      setOrbState("fallback");
    } else if (res.confidence_tier === "LOW") {
      setOrbState("low_confidence");
    }

    if (res.confidence_tier === "LOW") {
      addKnowledgeGap({
        id: `gap-${Date.now()}`,
        query,
        reason: "low_confidence",
        frequency: 1,
        status: "open",
        created_at: new Date().toISOString(),
      });
    }

    addMessage({
      id: `assistant-${Date.now()}`,
      role: "assistant",
      content: res.answer,
      citations: res.citations,
      confidence_score: res.confidence_score,
      confidence_tier: res.confidence_tier,
      used_web_fallback: res.used_web_fallback,
      suggested_followups: res.suggested_followups,
      trace: res.trace,
      created_at: new Date().toISOString(),
    });

    setIsRunning(false);
    setTimeout(() => setOrbState("idle"), 1200);
  };

  const renderContentWithCitations = (
    text: string,
    citations: CitationDetail[] = []
  ) => {
    const parts = text.split(/(\[\d+\])/g);
    return parts.map((part, idx) => {
      const match = part.match(/^\[(\d+)\]$/);
      if (!match) return <span key={idx}>{part}</span>;
      const citIdx = Number(match[1]);
      const cit = citations.find((c) => c.citation_index === citIdx);
      return (
        <button
          key={idx}
          onClick={() => cit && setActiveCitation(cit)}
          title={cit ? `${cit.doc_title} (p.${cit.page_number})` : `Citation ${citIdx}`}
          className="mx-0.5 inline-flex items-center rounded-md border border-cyan-400/40 bg-cyan-500/15 px-1.5 py-0.5 font-mono text-[11px] font-bold text-cyan-300 transition hover:bg-cyan-400/30"
        >
          [{citIdx}]
        </button>
      );
    });
  };

  return (
    <div className="flex flex-col gap-5 lg:flex-row">
      <div className="flex flex-1 flex-col gap-4">
        <GlassCard className="flex flex-wrap items-center justify-between gap-3 py-3">
          <div className="flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-cyan-400" />
            <span className="font-display text-sm font-semibold text-white">
              AURA Citation-Grounded Workspace
            </span>
          </div>
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <button
              onClick={() => handleSend("How many days of Paid Time Off do employees get?")}
              className="rounded-xl border border-white/10 bg-white/5 px-2.5 py-1 text-slate-300 hover:border-cyan-400/40 hover:text-cyan-200"
            >
              Try: PTO Policy
            </button>
            <button
              onClick={() => handleSend("What is Q3 AI infrastructure spend?")}
              className="rounded-xl border border-white/10 bg-white/5 px-2.5 py-1 text-slate-300 hover:border-cyan-400/40 hover:text-cyan-200"
            >
              Try: Q3 Spend
            </button>
            <button
              onClick={() => setForceWeb((f) => !f)}
              className={`inline-flex items-center gap-1 rounded-xl border px-2.5 py-1 transition ${
                forceWeb
                  ? "border-amber-400/50 bg-amber-500/20 text-amber-200"
                  : "border-white/10 bg-white/5 text-slate-300"
              }`}
            >
              <Globe className="h-3.5 w-3.5" />
              Web Search: {forceWeb ? "ON" : "AUTO"}
            </button>
          </div>
        </GlassCard>

        <div className="space-y-4">
          {messages.map((msg) => (
            <GlassCard
              key={msg.id}
              glow={msg.role === "assistant"}
              className={msg.role === "user" ? "ml-auto max-w-2xl border-violet-400/30" : ""}
            >
              <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                <span className="font-mono text-[11px] uppercase tracking-wider text-slate-400">
                  {msg.role === "user" ? "You" : "AURA Agent"}
                </span>
                {msg.role === "assistant" &&
                  msg.confidence_score !== undefined &&
                  msg.confidence_tier && (
                    <RadialGauge
                      score={msg.confidence_score}
                      tier={msg.confidence_tier}
                      size={44}
                    />
                  )}
              </div>

              {msg.used_web_fallback && (
                <div className="mb-3 flex items-center gap-2 rounded-xl border border-amber-400/40 bg-amber-500/10 px-3 py-2 text-xs text-amber-200">
                  <Globe className="h-4 w-4 shrink-0 text-amber-400" />
                  Searching the web for better sources — results labeled [Web Source].
                </div>
              )}

              {msg.confidence_tier === "MEDIUM" && !msg.used_web_fallback && (
                <div className="mb-3 flex items-center gap-2 rounded-xl border border-amber-400/30 bg-amber-500/10 px-3 py-1.5 text-xs text-amber-200">
                  <AlertTriangle className="h-3.5 w-3.5 text-amber-400" />
                  Medium confidence — verify cited passages before acting.
                </div>
              )}

              <p className="text-sm leading-relaxed text-slate-100">
                {renderContentWithCitations(msg.content, msg.citations)}
              </p>

              {msg.citations && msg.citations.length > 0 && (
                <div className="mt-4 flex flex-wrap gap-2">
                  {msg.citations.map((cit) => (
                    <button
                      key={cit.citation_index}
                      onClick={() => setActiveCitation(cit)}
                      className="flex items-center gap-1.5 rounded-xl border border-white/10 bg-white/5 px-2.5 py-1 text-[11px] text-slate-200 hover:border-cyan-400/40"
                    >
                      <span className="font-mono font-bold text-cyan-400">
                        [{cit.citation_index}]
                      </span>
                      <span className="max-w-[180px] truncate">{cit.doc_title}</span>
                      <span className="rounded bg-white/10 px-1 text-[9px] uppercase">
                        {cit.source_type === "web" ? "WEB" : "KB"}
                      </span>
                    </button>
                  ))}
                </div>
              )}

              {msg.suggested_followups && msg.suggested_followups.length > 0 && (
                <div className="mt-3 flex flex-wrap gap-2">
                  {msg.suggested_followups.map((q) => (
                    <button
                      key={q}
                      onClick={() => handleSend(q)}
                      className="rounded-xl border border-violet-400/30 bg-violet-500/10 px-2.5 py-1 text-xs text-violet-200 hover:bg-violet-500/20"
                    >
                      {q}
                    </button>
                  ))}
                </div>
              )}

              {msg.trace && <AgentTraceTimeline trace={msg.trace} />}

              {msg.role === "assistant" && (
                <div className="mt-3 flex items-center gap-2 border-t border-white/10 pt-2.5 text-xs text-slate-400">
                  <button
                    onClick={() => setFeedback(msg.id, 1)}
                    className={`rounded-lg p-1.5 hover:bg-white/10 ${
                      msg.feedback === 1 ? "text-emerald-400" : ""
                    }`}
                    aria-label="Thumbs up"
                  >
                    <ThumbsUp className="h-3.5 w-3.5" />
                  </button>
                  <button
                    onClick={() => setFeedback(msg.id, -1)}
                    className={`rounded-lg p-1.5 hover:bg-white/10 ${
                      msg.feedback === -1 ? "text-rose-400" : ""
                    }`}
                    aria-label="Thumbs down"
                  >
                    <ThumbsDown className="h-3.5 w-3.5" />
                  </button>
                </div>
              )}
            </GlassCard>
          ))}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            handleSend();
          }}
          className="glass-panel glass-panel-glow sticky bottom-4 flex items-center gap-3 rounded-2xl p-3"
        >
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask a citation-grounded question across your Knowledge Base..."
            className="flex-1 bg-transparent px-2 text-sm text-white placeholder-slate-400 focus:outline-none"
          />
          <button
            type="submit"
            disabled={isRunning}
            className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-cyan-400 to-violet-500 px-4 py-2 text-xs font-semibold text-slate-950 disabled:opacity-50"
          >
            <Send className="h-3.5 w-3.5" />
            {isRunning ? "Thinking..." : "Send"}
          </button>
        </form>
      </div>

      <SplitPaneViewer />
    </div>
  );
}
