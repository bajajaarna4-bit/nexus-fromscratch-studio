"use client";

import React, { useState } from "react";
import { Header } from "@/components/Header";
import { SystemHealth } from "@/components/SystemHealth";
import { AgentChatPanel } from "@/components/AgentChatPanel";
import { BrainView } from "@/components/BrainView";
import { TaskTimeline } from "@/components/TaskTimeline";
import { LearningProgressChart } from "@/components/LearningProgressChart";
import { IngestionPanel } from "@/components/IngestionPanel";
import { SafetyApprovalQueue } from "@/components/SafetyApprovalQueue";
import { useLiveDashboard } from "@/lib/useLiveDashboard";
import { Brain, LayoutDashboard, ShieldAlert, UploadCloud, Radio } from "lucide-react";

type TabId = "overview" | "brain" | "ingest" | "safety";

export default function DashboardPage() {
  const { snapshot, wsConnected, agentThinking, messages, sendChat, requestSnapshot } =
    useLiveDashboard();
  const [activeTab, setActiveTab] = useState<TabId>("overview");

  const tabs: { id: TabId; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
    { id: "overview", label: "Command Deck", icon: LayoutDashboard },
    { id: "brain", label: "Brain & Timeline", icon: Brain },
    { id: "ingest", label: "Ingestion & Progress", icon: UploadCloud },
    { id: "safety", label: "Safety & Approvals", icon: ShieldAlert },
  ];

  const pendingApprovals =
    snapshot?.safety.approvals.filter((a) => a.status === "pending").length ?? 0;

  return (
    <div className="min-h-screen flex flex-col bg-[#070b14] text-slate-100">
      <Header />

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6 space-y-6">
        {/* Top Command Bar */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 rounded-2xl bg-slate-900/60 backdrop-blur-md border border-indigo-500/20 px-5 py-4 shadow-xl">
          <div>
            <div className="flex items-center space-x-2">
              <h1 className="text-xl sm:text-2xl font-extrabold tracking-tight bg-gradient-to-r from-white via-cyan-200 to-indigo-300 bg-clip-text text-transparent">
                SelfLearner Mission Control
              </h1>
              <span
                className={`inline-flex items-center space-x-1 px-2 py-0.5 rounded-full text-[10px] font-semibold border ${
                  wsConnected
                    ? "bg-emerald-500/10 text-emerald-300 border-emerald-500/30"
                    : "bg-amber-500/10 text-amber-300 border-amber-500/30"
                }`}
              >
                <Radio className={`w-2.5 h-2.5 ${wsConnected ? "animate-pulse" : ""}`} />
                <span>{wsConnected ? "LIVE STREAM" : "CONNECTING"}</span>
              </span>
            </div>
            <p className="text-xs text-slate-400 mt-0.5">
              Autonomous agent telemetry, three-tier memory brain, skill synthesis, and safety gate
            </p>
          </div>

          {/* Navigation Tabs */}
          <div className="flex flex-wrap gap-1.5 bg-slate-950/80 p-1 rounded-xl border border-slate-800">
            {tabs.map((tab) => {
              const Icon = tab.icon;
              const isActive = activeTab === tab.id;
              return (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={`inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                    isActive
                      ? "bg-indigo-600 text-white shadow-md shadow-indigo-600/25"
                      : "text-slate-400 hover:text-white hover:bg-slate-800/70"
                  }`}
                >
                  <Icon className="w-3.5 h-3.5" />
                  <span>{tab.label}</span>
                  {tab.id === "safety" && pendingApprovals > 0 && (
                    <span className="ml-1 px-1.5 py-0.2 rounded-full text-[10px] bg-amber-500 text-slate-950 font-bold">
                      {pendingApprovals}
                    </span>
                  )}
                </button>
              );
            })}
          </div>
        </div>

        {/* Overview / Command Deck */}
        {activeTab === "overview" && (
          <div className="space-y-6 animate-fade-in">
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
              <div className="lg:col-span-5">
                <AgentChatPanel
                  messages={messages}
                  agentThinking={agentThinking}
                  wsConnected={wsConnected}
                  onSend={sendChat}
                />
              </div>
              <div className="lg:col-span-7">
                <BrainView
                  counts={snapshot?.brain.memory_counts}
                  lessons={snapshot?.brain.recent_lessons ?? []}
                  skills={snapshot?.brain.learned_skills ?? []}
                />
              </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <TaskTimeline tasks={snapshot?.timeline ?? []} />
              <LearningProgressChart
                progress={snapshot?.learning_progress}
                onBenchmarkComplete={requestSnapshot}
              />
            </div>

            <IngestionPanel onComplete={requestSnapshot} />
            <SafetyApprovalQueue />
            <SystemHealth />
          </div>
        )}

        {/* Brain & Timeline Tab */}
        {activeTab === "brain" && (
          <div className="space-y-6 animate-fade-in">
            <BrainView
              counts={snapshot?.brain.memory_counts}
              lessons={snapshot?.brain.recent_lessons ?? []}
              skills={snapshot?.brain.learned_skills ?? []}
            />
            <TaskTimeline tasks={snapshot?.timeline ?? []} />
          </div>
        )}

        {/* Ingestion & Progress Tab */}
        {activeTab === "ingest" && (
          <div className="space-y-6 animate-fade-in">
            <IngestionPanel onComplete={requestSnapshot} />
            <LearningProgressChart
              progress={snapshot?.learning_progress}
              onBenchmarkComplete={requestSnapshot}
            />
          </div>
        )}

        {/* Safety & Approvals Tab */}
        {activeTab === "safety" && (
          <div className="space-y-6 animate-fade-in">
            <SafetyApprovalQueue />
            <SystemHealth />
          </div>
        )}
      </main>
    </div>
  );
}
