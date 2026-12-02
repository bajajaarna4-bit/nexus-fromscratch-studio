"use client";

import { ExternalLink, FileText, Globe, ShieldCheck, X } from "lucide-react";
import { useAuraStore } from "@/lib/store";

export function SplitPaneViewer() {
  const { activeCitation, setActiveCitation } = useAuraStore();

  if (!activeCitation) return null;

  return (
    <aside className="glass-panel glass-panel-glow flex h-full w-full flex-col rounded-2xl p-5 lg:w-96">
      <div className="mb-4 flex items-start justify-between border-b border-white/10 pb-3">
        <div>
          <div className="flex items-center gap-2">
            <span className="flex h-6 w-6 items-center justify-center rounded-lg bg-cyan-500/20 font-mono text-xs font-bold text-cyan-300">
              [{activeCitation.citation_index}]
            </span>
            <span className="inline-flex items-center gap-1 rounded-full border border-white/10 bg-white/5 px-2 py-0.5 text-[10px] font-semibold uppercase text-slate-300">
              {activeCitation.source_type === "web" ? (
                <>
                  <Globe className="h-3 w-3 text-amber-400" /> Web Source
                </>
              ) : (
                <>
                  <FileText className="h-3 w-3 text-cyan-400" /> Knowledge Base
                </>
              )}
            </span>
          </div>
          <h3 className="mt-2 font-display text-sm font-semibold text-white">
            {activeCitation.doc_title}
          </h3>
          <p className="font-mono text-[11px] text-slate-400">
            Page {activeCitation.page_number} · Relevance{" "}
            {Math.round(activeCitation.relevance_score * 100)}%
          </p>
        </div>
        <button
          onClick={() => setActiveCitation(null)}
          className="rounded-lg p-1 text-slate-400 hover:bg-white/10 hover:text-white"
          aria-label="Close citation viewer"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <div className="flex-1 space-y-4 overflow-y-auto pr-1">
        <div className="rounded-xl border border-cyan-400/30 bg-cyan-500/10 p-4">
          <div className="mb-2 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-cyan-300">
            <ShieldCheck className="h-3.5 w-3.5" />
            Verified Passage ({activeCitation.verification_status})
          </div>
          <p className="text-sm leading-relaxed text-slate-100">
            <mark className="rounded bg-cyan-400/25 px-1 py-0.5 text-cyan-100">
              {activeCitation.snippet}
            </mark>
          </p>
        </div>

        <div className="rounded-xl border border-white/10 bg-white/5 p-3 font-mono text-[11px] text-slate-400">
          <div>Offsets: {activeCitation.char_start} – {activeCitation.char_end}</div>
          {activeCitation.source_url && (
            <a
              href={activeCitation.source_url}
              target="_blank"
              rel="noreferrer"
              className="mt-2 inline-flex items-center gap-1 text-cyan-400 hover:underline"
            >
              Open External Source <ExternalLink className="h-3 w-3" />
            </a>
          )}
        </div>
      </div>
    </aside>
  );
}
