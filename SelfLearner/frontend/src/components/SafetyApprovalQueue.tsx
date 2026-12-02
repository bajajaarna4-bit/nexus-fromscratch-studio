"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  ApprovalRequest,
  AuditEntry,
  approveAction,
  fetchApprovalQueue,
  fetchAuditLog,
  fetchToolPermissions,
  rejectAction,
} from "@/lib/api";
import { ShieldAlert, CheckCircle2, XCircle, ShieldCheck, Lock, RefreshCw, FileText } from "lucide-react";

export function SafetyApprovalQueue() {
  const [approvals, setApprovals] = useState<ApprovalRequest[]>([]);
  const [permissions, setPermissions] = useState<Record<string, string>>({});
  const [auditLog, setAuditLog] = useState<AuditEntry[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [busyId, setBusyId] = useState<string | null>(null);

  const loadSafetyData = useCallback(async () => {
    setLoading(true);
    const [reqs, perms, logs] = await Promise.all([
      fetchApprovalQueue(),
      fetchToolPermissions(),
      fetchAuditLog(12),
    ]);
    setApprovals(reqs);
    setPermissions(perms);
    setAuditLog(logs);
    setLoading(false);
  }, []);

  useEffect(() => {
    loadSafetyData();
    const interval = setInterval(loadSafetyData, 5000);
    return () => clearInterval(interval);
  }, [loadSafetyData]);

  const handleDecision = async (requestId: string, action: "approve" | "reject") => {
    setBusyId(requestId);
    if (action === "approve") {
      await approveAction(requestId);
    } else {
      await rejectAction(requestId);
    }
    await loadSafetyData();
    setBusyId(null);
  };

  const pendingApprovals = approvals.filter((r) => r.status === "pending");

  return (
    <section className="space-y-6">
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-2.5">
          <ShieldAlert className="w-5 h-5 text-amber-400" />
          <h2 className="text-lg font-bold text-white">Safety Layer & Approval Queue</h2>
          {pendingApprovals.length > 0 && (
            <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-amber-500/20 text-amber-300 border border-amber-500/30">
              {pendingApprovals.length} Pending
            </span>
          )}
        </div>
        <button
          onClick={loadSafetyData}
          className="inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-medium border border-slate-700 transition-colors"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
          <span>Refresh</span>
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Pending & Recent Approval Queue */}
        <div className="lg:col-span-2 bg-slate-900/50 border border-slate-800 rounded-xl p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-white">Human Approval Queue</h3>
            <span className="text-xs text-slate-400">Risky tool actions pause until approved</span>
          </div>

          {approvals.length === 0 ? (
            <div className="text-xs text-slate-400 py-8 text-center border border-dashed border-slate-800 rounded-lg">
              No approval requests in queue. Risky tool calls (e.g. write_file, run_python_in_sandbox) appear here.
            </div>
          ) : (
            <div className="space-y-3">
              {approvals.map((req) => (
                <div
                  key={req.request_id}
                  className="p-4 rounded-lg bg-slate-950/70 border border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-4"
                >
                  <div className="space-y-1.5 min-w-0">
                    <div className="flex items-center space-x-2">
                      <span className="text-xs font-mono font-bold text-indigo-300">{req.tool_name}</span>
                      <span
                        className={`px-2 py-0.5 rounded text-[10px] font-semibold uppercase ${
                          req.status === "pending"
                            ? "bg-amber-500/20 text-amber-300 border border-amber-500/30"
                            : req.status === "approved"
                            ? "bg-emerald-500/20 text-emerald-300 border border-emerald-500/30"
                            : "bg-rose-500/20 text-rose-300 border border-rose-500/30"
                        }`}
                      >
                        {req.status}
                      </span>
                    </div>
                    <p className="text-xs text-slate-300">{req.reason}</p>
                    <pre className="text-[11px] font-mono text-slate-400 bg-slate-900/80 p-2 rounded overflow-x-auto">
                      {JSON.stringify(req.arguments, null, 2)}
                    </pre>
                  </div>

                  {req.status === "pending" && (
                    <div className="flex items-center space-x-2 shrink-0">
                      <button
                        disabled={busyId === req.request_id}
                        onClick={() => handleDecision(req.request_id, "approve")}
                        className="inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-white text-xs font-semibold transition-colors"
                      >
                        <CheckCircle2 className="w-3.5 h-3.5" />
                        <span>Approve</span>
                      </button>
                      <button
                        disabled={busyId === req.request_id}
                        onClick={() => handleDecision(req.request_id, "reject")}
                        className="inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-rose-600 hover:bg-rose-500 disabled:opacity-50 text-white text-xs font-semibold transition-colors"
                      >
                        <XCircle className="w-3.5 h-3.5" />
                        <span>Reject</span>
                      </button>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Tool Permission Policy */}
        <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-5 space-y-4">
          <div className="flex items-center space-x-2">
            <Lock className="w-4 h-4 text-indigo-400" />
            <h3 className="text-sm font-semibold text-white">Tool Permissions</h3>
          </div>
          <div className="space-y-2">
            {Object.entries(permissions).map(([tool, level]) => (
              <div
                key={tool}
                className="flex items-center justify-between px-3 py-2 rounded-lg bg-slate-950/60 border border-slate-800/80 text-xs"
              >
                <span className="font-mono text-slate-200">{tool}</span>
                <span
                  className={`px-2 py-0.5 rounded text-[10px] font-semibold uppercase ${
                    level === "safe"
                      ? "bg-emerald-500/15 text-emerald-300"
                      : level === "needs-approval"
                      ? "bg-amber-500/15 text-amber-300"
                      : "bg-rose-500/15 text-rose-300"
                  }`}
                >
                  {level}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Audit Log */}
      <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-5 space-y-3">
        <div className="flex items-center space-x-2">
          <FileText className="w-4 h-4 text-emerald-400" />
          <h3 className="text-sm font-semibold text-white">Recent Safety Audit Log</h3>
        </div>
        {auditLog.length === 0 ? (
          <div className="text-xs text-slate-400 py-4">No audit events recorded yet.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-300">
              <thead className="text-[11px] uppercase text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="py-2 pr-4">Action</th>
                  <th className="py-2 pr-4">Target</th>
                  <th className="py-2 pr-4">Status</th>
                  <th className="py-2 pr-4">Risk</th>
                  <th className="py-2">Actor</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {auditLog.map((entry) => (
                  <tr key={entry.entry_id}>
                    <td className="py-2 pr-4 font-mono text-indigo-300">{entry.action_type}</td>
                    <td className="py-2 pr-4 font-mono">{entry.target}</td>
                    <td className="py-2 pr-4">
                      <span className="inline-flex items-center space-x-1">
                        <ShieldCheck className="w-3 h-3 text-slate-400" />
                        <span>{entry.status}</span>
                      </span>
                    </td>
                    <td className="py-2 pr-4">{entry.risk_level}</td>
                    <td className="py-2 text-slate-400">{entry.actor}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </section>
  );
}
