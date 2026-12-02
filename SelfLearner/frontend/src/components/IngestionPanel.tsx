"use client";

import React, { useState } from "react";
import { submitIngest, triggerLearnMode } from "@/lib/api";
import { Globe, UploadCloud, Sparkles, CheckCircle2 } from "lucide-react";

interface IngestionPanelProps {
  onComplete: () => void;
}

export function IngestionPanel({ onComplete }: IngestionPanelProps) {
  const [mode, setMode] = useState<"ingest" | "learn">("ingest");
  const [source, setSource] = useState("");
  const [sourceType, setSourceType] = useState("");
  const [loading, setLoading] = useState(false);
  const [resultMsg, setResultMsg] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!source.trim() || loading) return;
    setLoading(true);
    setResultMsg(null);

    try {
      if (mode === "ingest") {
        const res = await submitIngest(source.trim(), sourceType || undefined, 0.85, true);
        setResultMsg(
          `Ingested (${res.source_type || "auto"}): stored ${res.stored_chunks ?? 0} chunks (deduped ${res.deduplicated_chunks ?? 0}).`
        );
      } else {
        const res = await triggerLearnMode(source.trim(), 3);
        setResultMsg(
          `Learned "${res.topic}": read ${res.sources_read} sources, stored ${res.chunks_stored} chunks with ${res.citations?.length ?? 0} citations.`
        );
      }
      setSource("");
      onComplete();
    } catch (err) {
      setResultMsg(`Error: ${err instanceof Error ? err.message : "Ingestion failed"}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="rounded-2xl bg-slate-900/50 backdrop-blur-md border border-cyan-500/20 p-5 space-y-4 shadow-2xl">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center space-x-2.5">
          <div className="w-8 h-8 rounded-lg bg-cyan-500/15 border border-cyan-500/30 flex items-center justify-center">
            <UploadCloud className="w-4 h-4 text-cyan-300" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-white tracking-wide">Knowledge Ingestion</h3>
            <p className="text-[11px] text-slate-400">Feed URLs, GitHub repos, PDFs, YouTube, or trigger Learn Mode</p>
          </div>
        </div>

        <div className="inline-flex rounded-lg bg-slate-950 p-1 border border-slate-800 text-[11px]">
          <button
            type="button"
            onClick={() => setMode("ingest")}
            className={`px-2.5 py-1 rounded-md font-semibold transition-colors ${
              mode === "ingest" ? "bg-cyan-600 text-white" : "text-slate-400 hover:text-white"
            }`}
          >
            Source Ingest
          </button>
          <button
            type="button"
            onClick={() => setMode("learn")}
            className={`px-2.5 py-1 rounded-md font-semibold transition-colors ${
              mode === "learn" ? "bg-indigo-600 text-white" : "text-slate-400 hover:text-white"
            }`}
          >
            Learn Mode
          </button>
        </div>
      </div>

      <form onSubmit={handleSubmit} className="space-y-3">
        <div className="flex flex-col sm:flex-row gap-2">
          <input
            type="text"
            value={source}
            onChange={(e) => setSource(e.target.value)}
            placeholder={
              mode === "ingest"
                ? "https://github.com/owner/repo, PDF path, YouTube URL, or text..."
                : "Enter a topic to autonomously research & cite..."
            }
            className="flex-1 bg-slate-950/90 border border-slate-700/80 focus:border-cyan-400 rounded-xl px-3.5 py-2.5 text-xs text-white placeholder-slate-500 outline-none"
          />

          {mode === "ingest" && (
            <select
              value={sourceType}
              onChange={(e) => setSourceType(e.target.value)}
              className="bg-slate-950/90 border border-slate-700/80 rounded-xl px-3 py-2.5 text-xs text-slate-200 outline-none"
            >
              <option value="">Auto-detect</option>
              <option value="web">Web URL</option>
              <option value="github">GitHub</option>
              <option value="youtube">YouTube</option>
              <option value="pdf">PDF</option>
              <option value="text">Text / MD</option>
            </select>
          )}

          <button
            type="submit"
            disabled={!source.trim() || loading}
            className="inline-flex items-center justify-center space-x-1.5 px-4 py-2.5 rounded-xl bg-gradient-to-r from-cyan-600 to-indigo-600 hover:from-cyan-500 hover:to-indigo-500 disabled:opacity-40 text-white text-xs font-semibold transition-all"
          >
            {mode === "ingest" ? <Globe className="w-3.5 h-3.5" /> : <Sparkles className="w-3.5 h-3.5" />}
            <span>{loading ? "Processing..." : mode === "ingest" ? "Ingest" : "Research"}</span>
          </button>
        </div>

        {resultMsg && (
          <div className="flex items-center space-x-2 text-xs text-emerald-300 bg-emerald-950/30 border border-emerald-500/25 rounded-lg px-3 py-2">
            <CheckCircle2 className="w-4 h-4 shrink-0" />
            <span>{resultMsg}</span>
          </div>
        )}
      </form>
    </div>
  );
}
