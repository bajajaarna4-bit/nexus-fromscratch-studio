"use client";

import React, { useEffect, useRef, useState } from "react";
import { ChatMessage } from "@/lib/useLiveDashboard";
import { Bot, Send, Sparkles, User, Cpu, Clock, Award } from "lucide-react";

interface AgentChatPanelProps {
  messages: ChatMessage[];
  agentThinking: boolean;
  wsConnected: boolean;
  onSend: (message: string) => void;
}

const QUICK_PROMPTS = [
  "Analyze recent episodic failures and propose improvements",
  "Summarize vector memory retrieval architecture",
  "Verify sandbox isolation and skill execution safety",
];

export function AgentChatPanel({
  messages,
  agentThinking,
  wsConnected,
  onSend,
}: AgentChatPanelProps) {
  const [input, setInput] = useState("");
  const scrollRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, agentThinking]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || agentThinking) return;
    onSend(input);
    setInput("");
  };

  return (
    <div className="flex flex-col h-[500px] rounded-2xl bg-slate-900/50 backdrop-blur-md border border-indigo-500/20 shadow-2xl overflow-hidden">
      {/* Header */}
      <div className="px-5 py-3.5 border-b border-slate-800/80 bg-slate-950/60 flex items-center justify-between">
        <div className="flex items-center space-x-2.5">
          <div className="w-8 h-8 rounded-lg bg-indigo-500/15 border border-indigo-500/30 flex items-center justify-center">
            <Bot className="w-4 h-4 text-indigo-400" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-white tracking-wide">Neural Command Chat</h3>
            <p className="text-[11px] text-slate-400">Plan → Retrieve → Act → Observe → Reflect</p>
          </div>
        </div>
        <div className="flex items-center space-x-2">
          <span
            className={`inline-flex items-center space-x-1.5 px-2.5 py-1 rounded-full text-[10px] font-semibold border ${
              wsConnected
                ? "bg-emerald-500/10 text-emerald-300 border-emerald-500/30"
                : "bg-amber-500/10 text-amber-300 border-amber-500/30"
            }`}
          >
            <span className={`w-1.5 h-1.5 rounded-full ${wsConnected ? "bg-emerald-400 animate-pulse" : "bg-amber-400"}`} />
            <span>{wsConnected ? "WS LIVE" : "REST FALLBACK"}</span>
          </span>
        </div>
      </div>

      {/* Messages */}
      <div ref={scrollRef} className="flex-1 overflow-y-auto p-4 space-y-3.5">
        {messages.map((msg) => (
          <div
            key={msg.id}
            className={`animate-fade-in flex ${
              msg.role === "user" ? "justify-end" : "justify-start"
            }`}
          >
            <div
              className={`max-w-[85%] rounded-xl px-4 py-3 text-xs leading-relaxed ${
                msg.role === "user"
                  ? "bg-indigo-600/90 text-white shadow-lg shadow-indigo-600/20 border border-indigo-400/30"
                  : msg.role === "system"
                  ? "bg-slate-800/60 text-slate-300 border border-slate-700/70"
                  : "bg-slate-950/80 text-slate-100 border border-cyan-500/25 shadow-lg"
              }`}
            >
              <div className="flex items-center space-x-1.5 mb-1 opacity-75 text-[10px] uppercase tracking-wider font-semibold">
                {msg.role === "user" ? (
                  <>
                    <User className="w-3 h-3" />
                    <span>Operator</span>
                  </>
                ) : msg.role === "system" ? (
                  <>
                    <Cpu className="w-3 h-3 text-cyan-400" />
                    <span>System</span>
                  </>
                ) : (
                  <>
                    <Sparkles className="w-3 h-3 text-indigo-400" />
                    <span>SelfLearner Agent</span>
                  </>
                )}
              </div>

              <p className="whitespace-pre-wrap">{msg.content}</p>

              {(msg.lesson || msg.extractedSkill || msg.durationSeconds !== undefined) && (
                <div className="mt-2.5 pt-2 border-t border-slate-800/80 flex flex-wrap gap-2 text-[10px]">
                  {msg.durationSeconds !== undefined && (
                    <span className="inline-flex items-center space-x-1 px-2 py-0.5 rounded bg-slate-900 text-slate-300 border border-slate-700">
                      <Clock className="w-2.5 h-2.5 text-cyan-400" />
                      <span>{msg.durationSeconds}s</span>
                    </span>
                  )}
                  {msg.extractedSkill && (
                    <span className="inline-flex items-center space-x-1 px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
                      <Award className="w-2.5 h-2.5" />
                      <span>Skill: {msg.extractedSkill}</span>
                    </span>
                  )}
                  {msg.lesson && (
                    <div className="w-full text-[11px] text-cyan-300/90 bg-cyan-950/30 border border-cyan-500/20 rounded px-2.5 py-1.5">
                      <span className="font-semibold">Lesson:</span> {msg.lesson}
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        ))}

        {agentThinking && (
          <div className="flex justify-start animate-fade-in">
            <div className="px-4 py-2.5 rounded-xl bg-slate-950/80 border border-indigo-500/30 text-xs text-indigo-300 flex items-center space-x-2">
              <span className="flex space-x-1">
                <span className="w-1.5 h-1.5 rounded-full bg-indigo-400 animate-bounce" />
                <span className="w-1.5 h-1.5 rounded-full bg-cyan-400 animate-bounce [animation-delay:150ms]" />
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-bounce [animation-delay:300ms]" />
              </span>
              <span>Retrieving lessons & executing reasoning loop...</span>
            </div>
          </div>
        )}
      </div>

      {/* Quick Prompts & Input */}
      <div className="p-3.5 border-t border-slate-800/80 bg-slate-950/70 space-y-2.5">
        <div className="flex flex-wrap gap-1.5">
          {QUICK_PROMPTS.map((q) => (
            <button
              key={q}
              type="button"
              onClick={() => !agentThinking && onSend(q)}
              className="text-[10px] px-2.5 py-1 rounded-full bg-slate-900 hover:bg-indigo-950/60 text-slate-300 hover:text-indigo-200 border border-slate-800 hover:border-indigo-500/40 transition-colors truncate max-w-[240px]"
            >
              {q}
            </button>
          ))}
        </div>

        <form onSubmit={handleSubmit} className="flex items-center space-x-2">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Assign a goal or ask SelfLearner..."
            className="flex-1 bg-slate-900/90 border border-slate-700/80 focus:border-indigo-500 rounded-xl px-4 py-2.5 text-xs text-white placeholder-slate-500 outline-none transition-colors"
          />
          <button
            type="submit"
            disabled={!input.trim() || agentThinking}
            className="inline-flex items-center space-x-1.5 px-4 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-40 text-white text-xs font-semibold shadow-lg shadow-indigo-600/25 transition-all"
          >
            <Send className="w-3.5 h-3.5" />
            <span>Send</span>
          </button>
        </form>
      </div>
    </div>
  );
}
