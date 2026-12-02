export type AgentOrbState =
  | "idle"
  | "retrieving"
  | "reranking"
  | "generating"
  | "fallback"
  | "low_confidence";

export type ConfidenceTier = "HIGH" | "MEDIUM" | "LOW";

export interface GroundedClaim {
  text: string;
  citation_ids: number[];
}

export interface CitationDetail {
  citation_index: number;
  chunk_id?: string | null;
  document_id?: string | null;
  doc_title: string;
  page_number: number;
  snippet: string;
  source_type: "knowledge_base" | "web";
  source_url: string;
  char_start: number;
  char_end: number;
  relevance_score: number;
  is_verified: boolean;
  verification_status: "entailed" | "neutral" | "contradicted";
}

export interface AgentTraceStep {
  step: string;
  status: "completed" | "running" | "skipped" | "failed";
  duration_ms: number;
  detail: string;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  claims?: GroundedClaim[];
  citations?: CitationDetail[];
  confidence_score?: number;
  confidence_tier?: ConfidenceTier;
  used_web_fallback?: boolean;
  suggested_followups?: string[];
  trace?: AgentTraceStep[];
  feedback?: 1 | -1 | null;
  created_at: string;
}

export interface WorkspaceDocument {
  id: string;
  title: string;
  file_type: string;
  status: "pending" | "processing" | "completed" | "failed";
  total_pages: number;
  total_chunks: number;
  file_size_bytes: number;
  created_at: string;
  chunks?: Array<{
    id: string;
    chunk_index: number;
    content: string;
    page_number: number;
    section_heading: string;
  }>;
}

export interface KnowledgeGapItem {
  id: string;
  query: string;
  reason: string;
  frequency: number;
  status: "open" | "resolved" | "dismissed";
  created_at: string;
}
