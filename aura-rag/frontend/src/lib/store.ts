"use client";

import { create } from "zustand";
import type {
  AgentOrbState,
  ChatMessage,
  CitationDetail,
  KnowledgeGapItem,
  WorkspaceDocument,
} from "@/types";
import { DEMO_DOCUMENTS, DEMO_KNOWLEDGE_GAPS, DEMO_MESSAGES } from "./demo-engine";

interface AuraState {
  orbState: AgentOrbState;
  setOrbState: (state: AgentOrbState) => void;
  theme: "dark" | "light";
  toggleTheme: () => void;
  reducedMotion: boolean;
  toggleReducedMotion: () => void;

  // Workspace & Chat
  messages: ChatMessage[];
  addMessage: (msg: ChatMessage) => void;
  setFeedback: (msgId: string, rating: 1 | -1) => void;
  activeCitation: CitationDetail | null;
  setActiveCitation: (cit: CitationDetail | null) => void;

  // Knowledge Base
  documents: WorkspaceDocument[];
  addDocument: (doc: WorkspaceDocument) => void;
  removeDocument: (id: string) => void;
  loadDemoWorkspace: () => void;

  // Learning & Gaps
  knowledgeGaps: KnowledgeGapItem[];
  resolveGap: (id: string) => void;
  addKnowledgeGap: (gap: KnowledgeGapItem) => void;

  // Admin Settings
  confidenceHigh: number;
  confidenceMedium: number;
  enableWebFallback: boolean;
  llmProvider: string;
  setSettings: (partial: Partial<{
    confidenceHigh: number;
    confidenceMedium: number;
    enableWebFallback: boolean;
    llmProvider: string;
  }>) => void;
}

export const useAuraStore = create<AuraState>((set) => ({
  orbState: "idle",
  setOrbState: (orbState) => set({ orbState }),
  theme: "dark",
  toggleTheme: () =>
    set((s) => {
      const next = s.theme === "dark" ? "light" : "dark";
      if (typeof document !== "undefined") {
        document.documentElement.classList.toggle("light", next === "light");
      }
      return { theme: next };
    }),
  reducedMotion: false,
  toggleReducedMotion: () => set((s) => ({ reducedMotion: !s.reducedMotion })),

  messages: DEMO_MESSAGES,
  addMessage: (msg) => set((s) => ({ messages: [...s.messages, msg] })),
  setFeedback: (msgId, rating) =>
    set((s) => ({
      messages: s.messages.map((m) => (m.id === msgId ? { ...m, feedback: rating } : m)),
    })),
  activeCitation: null,
  setActiveCitation: (activeCitation) => set({ activeCitation }),

  documents: DEMO_DOCUMENTS,
  addDocument: (doc) => set((s) => ({ documents: [doc, ...s.documents] })),
  removeDocument: (id) =>
    set((s) => ({ documents: s.documents.filter((d) => d.id !== id) })),
  loadDemoWorkspace: () =>
    set({
      documents: DEMO_DOCUMENTS,
      messages: DEMO_MESSAGES,
      knowledgeGaps: DEMO_KNOWLEDGE_GAPS,
    }),

  knowledgeGaps: DEMO_KNOWLEDGE_GAPS,
  resolveGap: (id) =>
    set((s) => ({
      knowledgeGaps: s.knowledgeGaps.map((g) =>
        g.id === id ? { ...g, status: "resolved" } : g
      ),
    })),
  addKnowledgeGap: (gap) =>
    set((s) => ({ knowledgeGaps: [gap, ...s.knowledgeGaps] })),

  confidenceHigh: 0.75,
  confidenceMedium: 0.5,
  enableWebFallback: true,
  llmProvider: "gemini-1.5-pro",
  setSettings: (partial) => set((s) => ({ ...s, ...partial })),
}));
