import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Wrench, Shield, Play, Terminal } from 'lucide-react';
import { executeToolDirect, getTools } from '../services/api';

export const ToolsPage: React.FC = () => {
  const { data: tools = [] } = useQuery({
    queryKey: ['tools'],
    queryFn: getTools,
  });

  const [selectedTool, setSelectedTool] = useState<string>('math_calculator');
  const [argsInput, setArgsInput] = useState<string>('{"expression": "sqrt(144) + 25 * 4"}');
  const [testResult, setTestResult] = useState<any>(null);
  const [running, setRunning] = useState(false);

  const handleRunTest = async () => {
    setRunning(true);
    try {
      const parsed = JSON.parse(argsInput);
      const res = await executeToolDirect(selectedTool, parsed);
      setTestResult(res);
    } catch (err: any) {
      setTestResult({ success: false, error_message: err.message });
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="space-y-6 pb-12">
      <div>
        <h2 className="text-2xl font-bold text-white">Tool & Plugin Manager</h2>
        <p className="text-xs text-slate-400">
          Inspect registered sandboxed tools, permission scopes, fallback routes, and run live test-bench invocations.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {tools.map((t: any) => (
          <div
            key={t.name}
            onClick={() => {
              setSelectedTool(t.name);
              if (t.name === 'math_calculator') setArgsInput('{"expression": "19500000 + 12800000"}');
              else if (t.name === 'dataset_query') setArgsInput('{"dataset_id": "quarterly_sales_2026", "filters": {"quarter": "Q4"}}');
              else if (t.name === 'knowledge_search') setArgsInput('{"query": "Metropolis Alpha population"}');
              else if (t.name === 'python_code_runner') setArgsInput('{"code": "result = sum([i for i in range(1, 11)])"}');
              else setArgsInput('{}');
            }}
            className={`glass-card rounded-2xl p-5 border cursor-pointer transition-all ${
              selectedTool === t.name
                ? 'border-neon-cyan/60 shadow-glow-cyan'
                : 'border-white/10 hover:border-white/25'
            }`}
          >
            <div className="flex items-center justify-between mb-2">
              <span className="flex items-center gap-2 font-mono text-sm font-bold text-white">
                <Wrench className="w-4 h-4 text-neon-cyan" /> {t.name}
              </span>
              <span className="px-2 py-0.5 rounded bg-neon-emerald/15 text-neon-emerald font-mono text-[10px] border border-neon-emerald/30 flex items-center gap-1">
                <Shield className="w-3 h-3" /> {t.scope}
              </span>
            </div>
            <p className="text-xs text-slate-400 leading-relaxed mb-3">{t.description}</p>
            <div className="flex items-center justify-between text-[11px] font-mono text-slate-500">
              <span>Sandboxed: {t.is_sandboxed ? 'YES' : 'NO'}</span>
              {t.fallback_tool && <span className="text-neon-amber">Fallback → {t.fallback_tool}</span>}
            </div>
          </div>
        ))}
      </div>

      {/* Sandbox Test Bench */}
      <div className="glass-panel rounded-2xl p-6 border border-white/10 space-y-4">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-semibold text-white flex items-center gap-2">
            <Terminal className="w-4 h-4 text-neon-violet" /> Sandboxed Tool Test Bench ·{' '}
            <span className="font-mono text-neon-cyan">{selectedTool}</span>
          </h3>
          <button
            type="button"
            onClick={handleRunTest}
            disabled={running}
            className="px-4 py-2 rounded-xl bg-neon-violet/20 hover:bg-neon-violet/30 text-neon-violet border border-neon-violet/40 font-mono text-xs font-semibold flex items-center gap-2"
          >
            <Play className="w-3.5 h-3.5" /> {running ? 'Executing...' : 'Execute in Sandbox'}
          </button>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <div>
            <label className="block text-[11px] font-mono text-slate-400 mb-1.5">
              JSON ARGUMENTS
            </label>
            <textarea
              rows={5}
              value={argsInput}
              onChange={(e) => setArgsInput(e.target.value)}
              className="w-full bg-slate-950/90 border border-white/15 rounded-xl p-3 font-mono text-xs text-slate-100 outline-none focus:border-neon-violet"
            />
          </div>
          <div>
            <label className="block text-[11px] font-mono text-slate-400 mb-1.5">
              SANITIZED SANDBOX OUTPUT
            </label>
            <pre className="w-full h-[116px] overflow-auto bg-black/50 border border-white/10 rounded-xl p-3 font-mono text-xs text-neon-emerald">
              {testResult ? JSON.stringify(testResult, null, 2) : '// Click Execute to inspect output'}
            </pre>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ToolsPage;
