import React, { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Database, Upload, Eye, Play } from 'lucide-react';
import { getDatasetPreview, getDatasets } from '../services/api';
import { useAgentStore } from '../store/useAgentStore';

export const DatasetsPage: React.FC = () => {
  const queryClient = useQueryClient();
  const startNewRun = useAgentStore((s) => s.startNewRun);

  const { data: datasets = [] } = useQuery({
    queryKey: ['datasets'],
    queryFn: getDatasets,
  });

  const [selectedId, setSelectedId] = useState<string>('quarterly_sales_2026');
  const [importName, setImportName] = useState('');
  const [importJson, setImportJson] = useState('[{"metric": "accuracy", "score": 0.95}, {"metric": "latency_ms", "score": 142}]');
  const [importStatus, setImportStatus] = useState('');

  const { data: preview } = useQuery({
    queryKey: ['dataset-preview', selectedId],
    queryFn: () => getDatasetPreview(selectedId),
    enabled: !!selectedId,
  });

  const handleImport = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!importName.trim()) return;
    try {
      const rows = JSON.parse(importJson);
      const res = await fetch('/api/v1/datasets/import', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ dataset_id: importName.trim(), rows }),
      });
      if (!res.ok) throw new Error('Import failed');
      setImportStatus(`Imported '${importName}' successfully.`);
      setSelectedId(importName.trim());
      setImportName('');
      queryClient.invalidateQueries({ queryKey: ['datasets'] });
    } catch (err: any) {
      setImportStatus(`Error: ${err.message}`);
    }
  };

  return (
    <div className="space-y-6 pb-12">
      <div>
        <h2 className="text-2xl font-bold text-white">Dataset Loader & Preview</h2>
        <p className="text-xs text-slate-400">
          Explore pre-loaded UCI, Kaggle, and benchmark datasets, import custom JSON tables, and attach them to agent runs.
        </p>
      </div>

      {/* Dataset Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {datasets.map((ds: any) => (
          <div
            key={ds.dataset_id}
            onClick={() => setSelectedId(ds.dataset_id)}
            className={`glass-card rounded-2xl p-4 border cursor-pointer transition-all ${
              selectedId === ds.dataset_id
                ? 'border-neon-cyan/50 shadow-glow-cyan'
                : 'border-white/10 hover:border-white/25'
            }`}
          >
            <div className="flex items-center justify-between mb-2">
              <span className="flex items-center gap-2 font-mono text-xs font-bold text-white">
                <Database className="w-4 h-4 text-neon-cyan" /> {ds.dataset_id}
              </span>
              <span className="text-[11px] font-mono text-neon-emerald">{ds.row_count} rows</span>
            </div>
            <p className="text-[11px] font-mono text-slate-400 truncate">
              Cols: {ds.columns?.join(', ')}
            </p>
            <div className="mt-3 flex gap-2">
              <button
                type="button"
                onClick={(e) => {
                  e.stopPropagation();
                  setSelectedId(ds.dataset_id);
                }}
                className="px-2.5 py-1 rounded-lg bg-white/5 text-xs font-mono text-slate-300 flex items-center gap-1"
              >
                <Eye className="w-3 h-3" /> Preview
              </button>
              <button
                type="button"
                onClick={(e) => {
                  e.stopPropagation();
                  startNewRun(`Analyze dataset '${ds.dataset_id}' and summarize key patterns.`);
                }}
                className="px-2.5 py-1 rounded-lg bg-neon-cyan/15 text-xs font-mono text-neon-cyan flex items-center gap-1"
              >
                <Play className="w-3 h-3" /> Analyze
              </button>
            </div>
          </div>
        ))}
      </div>

      {/* Data Preview Table */}
      {preview && (
        <div className="glass-panel rounded-2xl border border-white/10 overflow-hidden">
          <div className="px-5 py-3.5 border-b border-white/10 flex items-center justify-between">
            <span className="font-mono text-xs font-bold text-white">
              PREVIEW: {preview.dataset_id}
            </span>
            <span className="font-mono text-xs text-slate-400">
              Showing {preview.rows?.length || 0} of {preview.total_rows} rows
            </span>
          </div>
          <div className="overflow-x-auto max-h-72">
            <table className="w-full text-left text-xs">
              <thead className="bg-white/5 font-mono text-[11px] text-slate-400">
                <tr>
                  {preview.columns?.map((col: string) => (
                    <th key={col} className="px-4 py-2.5">
                      {col}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-white/5 font-mono text-[11px]">
                {preview.rows?.map((row: any, idx: number) => (
                  <tr key={idx} className="hover:bg-white/[0.02]">
                    {preview.columns?.map((col: string) => (
                      <td key={col} className="px-4 py-2 text-slate-300">
                        {String(row[col])}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Import Custom Dataset */}
      <form onSubmit={handleImport} className="glass-panel rounded-2xl p-5 border border-white/10 space-y-3">
        <h3 className="text-sm font-semibold text-white flex items-center gap-2">
          <Upload className="w-4 h-4 text-neon-emerald" /> Import Custom Dataset (JSON Rows)
        </h3>
        <div className="flex flex-col sm:flex-row gap-3">
          <input
            type="text"
            value={importName}
            onChange={(e) => setImportName(e.target.value)}
            placeholder="dataset_id (e.g. custom_metrics_2026)"
            className="sm:w-64 bg-slate-950/80 border border-white/15 rounded-xl px-3 py-2 text-xs font-mono text-white outline-none focus:border-neon-emerald"
          />
          <button
            type="submit"
            className="px-4 py-2 rounded-xl bg-neon-emerald/20 text-neon-emerald border border-neon-emerald/30 font-mono text-xs font-semibold"
          >
            Import Dataset
          </button>
          {importStatus && <span className="text-xs font-mono text-neon-cyan self-center">{importStatus}</span>}
        </div>
        <textarea
          rows={3}
          value={importJson}
          onChange={(e) => setImportJson(e.target.value)}
          className="w-full bg-slate-950/80 border border-white/15 rounded-xl p-3 font-mono text-xs text-slate-200 outline-none focus:border-neon-emerald"
        />
      </form>
    </div>
  );
};

export default DatasetsPage;
