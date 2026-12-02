import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { Shield, Users, Activity } from 'lucide-react';
import { getPrometheusMetrics } from '../services/api';

const RBAC_USERS = [
  { id: 'usr_admin_001', email: 'admin@nexus-react.io', role: 'admin', clearance: 'Level 3 (Full Control)' },
  { id: 'usr_dev_002', email: 'dev@nexus-react.io', role: 'developer', clearance: 'Level 2 (Run & Eval)' },
  { id: 'usr_viewer_003', email: 'viewer@nexus-react.io', role: 'viewer', clearance: 'Level 1 (Read-Only)' },
];

export const AdminPage: React.FC = () => {
  const { data: metrics = '' } = useQuery({
    queryKey: ['prometheus-metrics'],
    queryFn: getPrometheusMetrics,
    refetchInterval: 5000,
  });

  return (
    <div className="space-y-6 pb-12">
      <div>
        <h2 className="text-2xl font-bold text-white">Admin, RBAC & Observability</h2>
        <p className="text-xs text-slate-400">
          Role-Based Access Control directory, zero-trust security posture, and live Prometheus telemetry.
        </p>
      </div>

      {/* RBAC Directory */}
      <div className="glass-panel rounded-2xl border border-white/10 overflow-hidden">
        <div className="px-5 py-4 border-b border-white/10 flex items-center gap-2">
          <Users className="w-4 h-4 text-neon-cyan" />
          <h3 className="text-sm font-semibold text-white">RBAC Clearance Directory</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-white/5 font-mono text-[11px] text-slate-400">
              <tr>
                <th className="px-4 py-3">User ID</th>
                <th className="px-4 py-3">Email</th>
                <th className="px-4 py-3">Role</th>
                <th className="px-4 py-3">Clearance</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5 font-mono">
              {RBAC_USERS.map((u) => (
                <tr key={u.id}>
                  <td className="px-4 py-3 text-slate-400">{u.id}</td>
                  <td className="px-4 py-3 text-white">{u.email}</td>
                  <td className="px-4 py-3">
                    <span className="px-2 py-0.5 rounded bg-neon-violet/15 text-neon-violet border border-neon-violet/30 text-[10px] uppercase">
                      {u.role}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-slate-300">{u.clearance}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Security Posture */}
      <div className="glass-panel rounded-2xl p-5 border border-neon-emerald/30 space-y-2">
        <div className="flex items-center gap-2 text-sm font-semibold text-white">
          <Shield className="w-4 h-4 text-neon-emerald" /> Active Zero-Trust Controls
        </div>
        <ul className="grid grid-cols-1 md:grid-cols-2 gap-2 text-xs font-mono text-slate-300 pt-1">
          <li>✓ JWT HS256 + Refresh Token Rotation</li>
          <li>✓ PBKDF2-HMAC-SHA256 (600,000 iter)</li>
          <li>✓ AST Sandbox Isolation (No os/sys/net)</li>
          <li>✓ SSRF Private IP & Metadata Blocker</li>
          <li>✓ Prompt-Injection &lt;untrusted_observation&gt;</li>
          <li>✓ PII & API-Key Log Redaction</li>
        </ul>
      </div>

      {/* Prometheus Metrics */}
      <div className="glass-panel rounded-2xl p-5 border border-white/10 space-y-3">
        <div className="flex items-center gap-2 text-sm font-semibold text-white">
          <Activity className="w-4 h-4 text-neon-cyan" /> Live Prometheus Metrics Exposition
        </div>
        <pre className="bg-black/60 border border-white/10 rounded-xl p-4 font-mono text-[11px] text-neon-emerald overflow-x-auto max-h-64">
          {metrics || '# Loading Prometheus metrics...'}
        </pre>
      </div>
    </div>
  );
};

export default AdminPage;
