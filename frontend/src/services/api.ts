/** API and real-time streaming client for NEXUS-ReAct backend */

import { AgentExecutionResult, AgentTaskRequest } from '../types/agent';

const API_BASE = '/api/v1';

export async function startAgentRun(request: AgentTaskRequest): Promise<{ task_id: string; status: string }> {
  const res = await fetch(`${API_BASE}/agent/run`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(request),
  });
  if (!res.ok) throw new Error(`Failed to start run: ${res.statusText}`);
  return res.json();
}

export async function getRuns(): Promise<any[]> {
  const res = await fetch(`${API_BASE}/agent/runs`);
  if (!res.ok) throw new Error(`Failed to fetch runs: ${res.statusText}`);
  return res.json();
}

export async function getRunDetails(taskId: string): Promise<AgentExecutionResult> {
  const res = await fetch(`${API_BASE}/agent/runs/${taskId}`);
  if (!res.ok) throw new Error(`Failed to fetch run details: ${res.statusText}`);
  return res.json();
}

export async function getTools(): Promise<any[]> {
  const res = await fetch(`${API_BASE}/tools/`);
  if (!res.ok) throw new Error(`Failed to fetch tools: ${res.statusText}`);
  return res.json();
}

export async function executeToolDirect(toolName: string, args: Record<string, any>): Promise<any> {
  const res = await fetch(`${API_BASE}/tools/${toolName}/execute`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ arguments: args }),
  });
  if (!res.ok) throw new Error(`Tool execution failed: ${res.statusText}`);
  return res.json();
}

export async function getDatasets(): Promise<any[]> {
  const res = await fetch(`${API_BASE}/datasets/`);
  if (!res.ok) throw new Error(`Failed to fetch datasets: ${res.statusText}`);
  return res.json();
}

export async function getDatasetPreview(datasetId: string): Promise<any> {
  const res = await fetch(`${API_BASE}/datasets/${datasetId}?limit=25`);
  if (!res.ok) throw new Error(`Failed to preview dataset: ${res.statusText}`);
  return res.json();
}

export async function getBenchmarks(): Promise<any[]> {
  const res = await fetch(`${API_BASE}/evaluation/benchmarks`);
  if (!res.ok) throw new Error(`Failed to fetch benchmarks: ${res.statusText}`);
  return res.json();
}

export async function runBenchmarks(benchmarkId?: string): Promise<any> {
  const res = await fetch(`${API_BASE}/evaluation/benchmarks/run`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ benchmark_id: benchmarkId || null }),
  });
  if (!res.ok) throw new Error(`Benchmark run failed: ${res.statusText}`);
  return res.json();
}

export async function getTrajectories(): Promise<any[]> {
  const res = await fetch(`${API_BASE}/evaluation/trajectories`);
  if (!res.ok) throw new Error(`Failed to fetch trajectories: ${res.statusText}`);
  return res.json();
}

export async function getSystemHealth(): Promise<any> {
  const res = await fetch(`${API_BASE}/observability/health`);
  if (!res.ok) throw new Error(`Failed to fetch health: ${res.statusText}`);
  return res.json();
}

export async function getPrometheusMetrics(): Promise<string> {
  const res = await fetch(`${API_BASE}/observability/metrics`);
  if (!res.ok) throw new Error(`Failed to fetch metrics: ${res.statusText}`);
  return res.text();
}

/** Connect to WebSocket stream with auto SSE fallback (and direct SSE on serverless hosts) */
export function connectAgentStream(
  taskId: string,
  onEvent: (event: any) => void,
  onClose?: () => void,
  streamParams?: { goal?: string; force_bad_first_step?: boolean; force_degrade?: boolean }
): () => void {
  const wsProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  const wsUrl = `${wsProtocol}//${window.location.host}/api/v1/agent/stream/${taskId}`;

  let isClosed = false;
  let sseSource: EventSource | null = null;
  let ws: WebSocket | null = null;

  const isServerlessHost =
    window.location.hostname.endsWith('.vercel.app') ||
    window.location.protocol === 'https:';

  if (isServerlessHost) {
    fallbackToSSE();
  } else {
    try {
      ws = new WebSocket(wsUrl);

      ws.onmessage = (msg) => {
        try {
          const data = JSON.parse(msg.data);
          onEvent(data);
        } catch (err) {
          console.error('Failed to parse WebSocket event:', err);
        }
      };

      ws.onerror = () => {
        if (!isClosed && !sseSource) {
          fallbackToSSE();
        }
      };

      ws.onclose = () => {
        if (!isClosed && onClose) onClose();
      };
    } catch (err) {
      fallbackToSSE();
    }
  }

  function fallbackToSSE() {
    if (ws) {
      ws.close();
      ws = null;
    }
    const qs = new URLSearchParams();
    if (streamParams?.goal) qs.set('goal', streamParams.goal);
    if (streamParams?.force_bad_first_step) qs.set('force_bad_first_step', 'true');
    if (streamParams?.force_degrade) qs.set('force_degrade', 'true');
    const queryStr = qs.toString() ? `?${qs.toString()}` : '';
    const sseUrl = `${API_BASE}/agent/sse/${taskId}${queryStr}`;
    sseSource = new EventSource(sseUrl);

    sseSource.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        onEvent(data);
        if (data.event === 'finished' || data.event === 'error') {
          sseSource?.close();
          if (onClose) onClose();
        }
      } catch (e) {
        console.error('Failed to parse SSE event:', e);
      }
    };

    sseSource.onerror = () => {
      sseSource?.close();
      if (onClose) onClose();
    };
  }

  return () => {
    isClosed = true;
    if (ws) ws.close();
    if (sseSource) sseSource.close();
  };
}
