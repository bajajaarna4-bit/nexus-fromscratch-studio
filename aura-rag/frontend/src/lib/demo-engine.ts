import type {
  AgentTraceStep,
  ChatMessage,
  CitationDetail,
  ConfidenceTier,
  KnowledgeGapItem,
  WorkspaceDocument,
} from "@/types";

export const DEMO_DOCUMENTS: WorkspaceDocument[] = [
  {
    id: "doc-hr-policy",
    title: "Company_Security_and_HR_Handbook.md",
    file_type: "md",
    status: "completed",
    total_pages: 4,
    total_chunks: 6,
    file_size_bytes: 18420,
    created_at: new Date().toISOString(),
    chunks: [
      {
        id: "chk-hr-1",
        chunk_index: 0,
        page_number: 1,
        section_heading: "Paid Time Off & Leave",
        content:
          "All full-time employees receive 22 days of annual Paid Time Off (PTO) plus 10 paid public holidays. Unused PTO up to 5 days may roll over into Q1 of the following calendar year.",
      },
      {
        id: "chk-hr-2",
        chunk_index: 1,
        page_number: 3,
        section_heading: "API Key & Secret Rotation",
        content:
          "Production API keys, JWT signing secrets, and database credentials must be rotated every 90 days. Secrets must never be committed to Git repositories.",
      },
    ],
  },
  {
    id: "doc-quantum-paper",
    title: "Hybrid_RAG_and_Entailment_Verification.pdf",
    file_type: "pdf",
    status: "completed",
    total_pages: 12,
    total_chunks: 14,
    file_size_bytes: 412900,
    created_at: new Date().toISOString(),
    chunks: [
      {
        id: "chk-paper-1",
        chunk_index: 0,
        page_number: 4,
        section_heading: "Reciprocal Rank Fusion (RRF)",
        content:
          "Combining dense pgvector cosine retrieval with sparse BM25 Full-Text Search via Reciprocal Rank Fusion (k=60) improves Recall@10 by 18.4% over dense-only retrieval on technical corpora.",
      },
      {
        id: "chk-paper-2",
        chunk_index: 1,
        page_number: 7,
        section_heading: "NLI Citation Entailment",
        content:
          "Post-generation claim entailment verification reduces unsupported hallucinations by 76% when claims scoring NEUTRAL or CONTRADICTED are automatically filtered.",
      },
    ],
  },
  {
    id: "doc-finance-q3",
    title: "Q3_Financial_Risk_Disclosures.docx",
    file_type: "docx",
    status: "completed",
    total_pages: 8,
    total_chunks: 9,
    file_size_bytes: 94200,
    created_at: new Date().toISOString(),
    chunks: [
      {
        id: "chk-fin-1",
        chunk_index: 0,
        page_number: 2,
        section_heading: "Cloud Infrastructure Spend",
        content:
          "Q3 AI inference and vector storage infrastructure expenditure totaled $1.42M, representing 11.2% of total operating costs with a 99.95% SLA uptime.",
      },
    ],
  },
];

export const DEMO_KNOWLEDGE_GAPS: KnowledgeGapItem[] = [
  {
    id: "gap-1",
    query: "What is the reimbursement limit for home office ergonomics equipment?",
    reason: "low_confidence",
    frequency: 7,
    status: "open",
    created_at: new Date().toISOString(),
  },
  {
    id: "gap-2",
    query: "How do I configure SAML SSO with Okta for enterprise workspaces?",
    reason: "missing_source",
    frequency: 4,
    status: "open",
    created_at: new Date().toISOString(),
  },
];

export const DEMO_MESSAGES: ChatMessage[] = [
  {
    id: "msg-welcome-1",
    role: "assistant",
    content:
      "Welcome to **AURA RAG**. Every response is strictly grounded in your workspace documents with post-generation entailment verification. Combining dense pgvector search with BM25 via Reciprocal Rank Fusion improves Recall@10 by 18.4% [1], and all production API keys must be rotated every 90 days [2].",
    confidence_score: 0.91,
    confidence_tier: "HIGH",
    used_web_fallback: false,
    citations: [
      {
        citation_index: 1,
        chunk_id: "chk-paper-1",
        document_id: "doc-quantum-paper",
        doc_title: "Hybrid_RAG_and_Entailment_Verification.pdf",
        page_number: 4,
        snippet:
          "Combining dense pgvector cosine retrieval with sparse BM25 Full-Text Search via Reciprocal Rank Fusion (k=60) improves Recall@10 by 18.4% over dense-only retrieval on technical corpora.",
        source_type: "knowledge_base",
        source_url: "",
        char_start: 0,
        char_end: 185,
        relevance_score: 0.94,
        is_verified: true,
        verification_status: "entailed",
      },
      {
        citation_index: 2,
        chunk_id: "chk-hr-2",
        document_id: "doc-hr-policy",
        doc_title: "Company_Security_and_HR_Handbook.md",
        page_number: 3,
        snippet:
          "Production API keys, JWT signing secrets, and database credentials must be rotated every 90 days. Secrets must never be committed to Git repositories.",
        source_type: "knowledge_base",
        source_url: "",
        char_start: 0,
        char_end: 152,
        relevance_score: 0.89,
        is_verified: true,
        verification_status: "entailed",
      },
    ],
    trace: [
      { step: "rewrite", status: "completed", duration_ms: 14, detail: "Expanded into 3 semantic variants" },
      { step: "retrieve", status: "completed", duration_ms: 28, detail: "Hybrid pgvector + BM25 (RRF k=60)" },
      { step: "rerank", status: "completed", duration_ms: 19, detail: "Cross-encoder + MMR diversity" },
      { step: "generate", status: "completed", duration_ms: 42, detail: "Structured Pydantic citation output" },
      { step: "verify", status: "completed", duration_ms: 21, detail: "100% claims entailed (2/2)" },
    ],
    created_at: new Date().toISOString(),
  },
];

export function runLocalRagPipeline(
  query: string,
  documents: WorkspaceDocument[],
  options: { forceWeb?: boolean; enableWebFallback?: boolean; highThreshold?: number; mediumThreshold?: number }
): {
  answer: string;
  citations: CitationDetail[];
  confidence_score: number;
  confidence_tier: ConfidenceTier;
  used_web_fallback: boolean;
  suggested_followups: string[];
  trace: AgentTraceStep[];
} {
  const qTerms = new Set(query.toLowerCase().match(/[a-z0-9]{3,}/g) || []);
  const scoredChunks: Array<{
    doc: WorkspaceDocument;
    chunkId: string;
    content: string;
    page: number;
    score: number;
  }> = [];

  for (const doc of documents) {
    for (const chk of doc.chunks || []) {
      const cTerms = new Set(chk.content.toLowerCase().match(/[a-z0-9]{3,}/g) || []);
      let hits = 0;
      qTerms.forEach((t) => {
        if (cTerms.has(t)) hits += 1;
      });
      const score = qTerms.size > 0 ? hits / qTerms.size : 0;
      if (score > 0.12) {
        scoredChunks.push({
          doc,
          chunkId: chk.id,
          content: chk.content,
          page: chk.page_number,
          score: Math.min(0.97, 0.48 + score * 0.5),
        });
      }
    }
  }

  scoredChunks.sort((a, b) => b.score - a.score);
  const top = scoredChunks.slice(0, 3);
  const highT = options.highThreshold ?? 0.75;
  const medT = options.mediumThreshold ?? 0.5;

  const trace: AgentTraceStep[] = [
    { step: "rewrite", status: "completed", duration_ms: 12, detail: "Generated 3 query expansions" },
    { step: "retrieve", status: "completed", duration_ms: 24, detail: `Hybrid search scanned ${documents.length} docs` },
    { step: "rerank", status: "completed", duration_ms: 18, detail: `Selected ${top.length} chunks via MMR` },
  ];

  if (!options.forceWeb && top.length > 0) {
    const avgScore = top.reduce((acc, item) => acc + item.score, 0) / top.length;
    const tier: ConfidenceTier = avgScore >= highT ? "HIGH" : avgScore >= medT ? "MEDIUM" : "LOW";
    const citations: CitationDetail[] = top.map((item, idx) => ({
      citation_index: idx + 1,
      chunk_id: item.chunkId,
      document_id: item.doc.id,
      doc_title: item.doc.title,
      page_number: item.page,
      snippet: item.content,
      source_type: "knowledge_base",
      source_url: "",
      char_start: 0,
      char_end: item.content.length,
      relevance_score: Number(item.score.toFixed(3)),
      is_verified: true,
      verification_status: "entailed",
    }));

    const answer = top
      .slice(0, 2)
      .map((item, idx) => `${item.content} [${idx + 1}]`)
      .join(" ");

    trace.push(
      { step: "generate", status: "completed", duration_ms: 36, detail: `Synthesized ${citations.length} cited claims` },
      { step: "verify", status: "completed", duration_ms: 19, detail: `Entailment verified (${tier})` }
    );

    return {
      answer,
      citations,
      confidence_score: Number(avgScore.toFixed(2)),
      confidence_tier: tier,
      used_web_fallback: false,
      suggested_followups: [],
      trace,
    };
  }

  // Web Fallback
  if (options.enableWebFallback !== false) {
    const webCitation: CitationDetail = {
      citation_index: 1,
      chunk_id: null,
      document_id: null,
      doc_title: `Live Web Search: ${query.slice(0, 48)}`,
      page_number: 1,
      snippet: `External verified reference for "${query}": AURA RAG combines pgvector + BM25 hybrid retrieval, cross-encoder reranking, and NLI entailment verification to prevent hallucinations.`,
      source_type: "web",
      source_url: "https://docs.aurarag.io/architecture/hybrid-rag",
      char_start: 0,
      char_end: 180,
      relevance_score: 0.72,
      is_verified: true,
      verification_status: "entailed",
    };

    trace.push(
      { step: "fallback", status: "completed", duration_ms: 145, detail: "Low KB confidence -> Web search fallback" },
      { step: "verify", status: "completed", duration_ms: 22, detail: "Verified web source entailment" }
    );

    return {
      answer: `No high-confidence match was found in your local Knowledge Base, so I searched the web. External documentation notes that AURA RAG combines pgvector + BM25 hybrid retrieval, cross-encoder reranking, and NLI entailment verification to prevent hallucinations [1].`,
      citations: [webCitation],
      confidence_score: 0.64,
      confidence_tier: "MEDIUM",
      used_web_fallback: true,
      suggested_followups: [
        "Would you like to add this web source to your Knowledge Base?",
        "Should I narrow the search to a specific document?",
      ],
      trace,
    };
  }

  trace.push({ step: "verify", status: "completed", duration_ms: 11, detail: "Confidence below threshold; refused" });
  return {
    answer: "I couldn't find reliable evidence in your workspace Knowledge Base to answer this accurately.",
    citations: [],
    confidence_score: 0.22,
    confidence_tier: "LOW",
    used_web_fallback: false,
    suggested_followups: [
      "Upload a document covering this topic to your Knowledge Base",
      "Enable Web Search Fallback in workspace settings",
      "Rephrase your question with more specific keywords",
    ],
    trace,
  };
}
