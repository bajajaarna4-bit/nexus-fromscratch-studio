"use client";

import { useState } from "react";
import { BookOpen, FileText, Plus, Trash2, UploadCloud } from "lucide-react";
import { GlassCard } from "@/components/ui/GlassCard";
import { useAuraStore } from "@/lib/store";
import { formatBytes } from "@/lib/utils";
import type { WorkspaceDocument } from "@/types";

export default function KnowledgePage() {
  const { documents, addDocument, removeDocument } = useAuraStore();
  const [selectedDoc, setSelectedDoc] = useState<WorkspaceDocument | null>(null);
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");

  const handleIngestText = (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim() || !content.trim()) return;
    const newDoc: WorkspaceDocument = {
      id: `doc-${Date.now()}`,
      title: title.trim(),
      file_type: "md",
      status: "completed",
      total_pages: 1,
      total_chunks: 1,
      file_size_bytes: content.length,
      created_at: new Date().toISOString(),
      chunks: [
        {
          id: `chk-${Date.now()}`,
          chunk_index: 0,
          page_number: 1,
          section_heading: "Ingested Section",
          content: content.trim(),
        },
      ],
    };
    addDocument(newDoc);
    setTitle("");
    setContent("");
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const text = await file.text();
    addDocument({
      id: `doc-${Date.now()}`,
      title: file.name,
      file_type: file.name.split(".").pop() || "txt",
      status: "completed",
      total_pages: 1,
      total_chunks: 1,
      file_size_bytes: file.size,
      created_at: new Date().toISOString(),
      chunks: [
        {
          id: `chk-${Date.now()}`,
          chunk_index: 0,
          page_number: 1,
          section_heading: "Uploaded File",
          content: text.slice(0, 1500),
        },
      ],
    });
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-white">Knowledge Base</h1>
          <p className="text-sm text-slate-300">
            Ingest documents with semantic chunking, deduplication, and vector indexing.
          </p>
        </div>
        <label className="inline-flex cursor-pointer items-center gap-2 rounded-2xl bg-gradient-to-r from-cyan-400 to-violet-500 px-4 py-2.5 text-xs font-semibold text-slate-950">
          <UploadCloud className="h-4 w-4" />
          Upload File (MD, TXT, CSV, HTML)
          <input type="file" className="hidden" onChange={handleFileUpload} />
        </label>
      </div>

      <GlassCard>
        <form onSubmit={handleIngestText} className="space-y-3">
          <p className="font-display text-sm font-semibold text-white">
            Quick Text / Policy Ingestion
          </p>
          <input
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Document title (e.g. Ergonomics_Reimbursement_Policy.md)"
            className="w-full rounded-xl border border-white/10 bg-slate-950/60 px-3 py-2 text-sm text-white placeholder-slate-400 focus:border-cyan-400/50 focus:outline-none"
          />
          <textarea
            value={content}
            onChange={(e) => setContent(e.target.value)}
            rows={3}
            placeholder="Paste document content to chunk and index..."
            className="w-full rounded-xl border border-white/10 bg-slate-950/60 px-3 py-2 text-sm text-white placeholder-slate-400 focus:border-cyan-400/50 focus:outline-none"
          />
          <button
            type="submit"
            className="inline-flex items-center gap-1.5 rounded-xl border border-cyan-400/40 bg-cyan-500/15 px-4 py-2 text-xs font-semibold text-cyan-200 hover:bg-cyan-500/25"
          >
            <Plus className="h-3.5 w-3.5" /> Index Document
          </button>
        </form>
      </GlassCard>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {documents.map((doc) => (
          <GlassCard key={doc.id} hoverTilt>
            <div className="flex items-start justify-between">
              <div className="flex items-center gap-2">
                <FileText className="h-5 w-5 text-cyan-400" />
                <span className="rounded bg-white/10 px-1.5 py-0.5 font-mono text-[10px] uppercase text-slate-300">
                  {doc.file_type}
                </span>
              </div>
              <button
                onClick={() => removeDocument(doc.id)}
                className="rounded-lg p-1 text-slate-400 hover:bg-rose-500/20 hover:text-rose-300"
                aria-label={`Delete ${doc.title}`}
              >
                <Trash2 className="h-4 w-4" />
              </button>
            </div>
            <h2 className="mt-3 truncate font-display text-sm font-semibold text-white">
              {doc.title}
            </h2>
            <p className="mt-1 font-mono text-[11px] text-slate-400">
              {doc.total_pages} pages · {doc.total_chunks} chunks · {formatBytes(doc.file_size_bytes)}
            </p>
            <button
              onClick={() => setSelectedDoc(doc)}
              className="mt-4 inline-flex items-center gap-1.5 text-xs font-medium text-cyan-300 hover:underline"
            >
              <BookOpen className="h-3.5 w-3.5" /> Inspect Chunks
            </button>
          </GlassCard>
        ))}
      </div>

      {selectedDoc && (
        <GlassCard>
          <div className="mb-3 flex items-center justify-between">
            <h3 className="font-display text-base font-semibold text-white">
              Chunks: {selectedDoc.title}
            </h3>
            <button
              onClick={() => setSelectedDoc(null)}
              className="text-xs text-slate-400 hover:text-white"
            >
              Close
            </button>
          </div>
          <div className="space-y-3">
            {(selectedDoc.chunks || []).map((chk) => (
              <div
                key={chk.id}
                className="rounded-xl border border-white/10 bg-slate-950/50 p-3 text-xs text-slate-200"
              >
                <div className="mb-1 font-mono text-[10px] text-cyan-400">
                  Chunk #{chk.chunk_index + 1} · Page {chk.page_number} · {chk.section_heading}
                </div>
                {chk.content}
              </div>
            ))}
          </div>
        </GlassCard>
      )}
    </div>
  );
}
