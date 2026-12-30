import { useEffect, useState } from 'react'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { CheckCircle2, Cpu, Database, Terminal } from 'lucide-react'
import { fetchAdminSources } from '../api/client'
import type { ModelRegistryResponse } from '../types'

export function AdminDataPage({ models }: { models: ModelRegistryResponse | null }) {
  const [adminData, setAdminData] = useState<{ sources: any[]; pipeline_logs: any[] } | null>(null)

  useEffect(() => {
    fetchAdminSources()
      .then(setAdminData)
      .catch(() => {})
  }, [])

  const lodoOverall = models?.evaluation_metrics?.spatial_lodo_cv?.overall || {}
  const topShap = (models?.shap_global_importance || []).slice(0, 10)

  return (
    <div className="space-y-6">
      {/* Model Comparison Matrix */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
        <div className="mb-4 flex items-center gap-2">
          <Cpu className="h-4 w-4 text-sky-400" />
          <h3 className="text-sm font-semibold text-white">Model Registry & Validation Benchmarks</h3>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-800 text-slate-400">
                <th className="py-2 pr-4">Version</th>
                <th className="py-2 pr-4">Model</th>
                <th className="py-2 pr-4">Status</th>
                <th className="py-2 pr-4">Val Threshold</th>
                <th className="py-2 pr-4">Test PR-AUC</th>
                <th className="py-2 pr-4">Test ROC-AUC</th>
                <th className="py-2 pr-4">Test F1</th>
                <th className="py-2 pr-4">Test Recall</th>
                <th className="py-2">Spatial LODO PR-AUC</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {(models?.models || []).map((m) => (
                <tr key={m.version} className="hover:bg-slate-800/30">
                  <td className="py-2.5 pr-4 font-mono text-sky-300">v{m.version}</td>
                  <td className="py-2.5 pr-4 font-medium text-slate-100">{m.model_name}</td>
                  <td className="py-2.5 pr-4">
                    {m.is_active ? (
                      <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/15 px-2 py-0.5 text-[10px] font-semibold text-emerald-300">
                        <CheckCircle2 className="h-3 w-3" /> ACTIVE
                      </span>
                    ) : (
                      <span className="rounded-full bg-slate-800 px-2 py-0.5 text-[10px] text-slate-400">BENCHMARK</span>
                    )}
                  </td>
                  <td className="py-2.5 pr-4 font-mono text-amber-300">{m.threshold.toFixed(2)}</td>
                  <td className="py-2.5 pr-4 font-mono font-semibold text-white">{m.pr_auc.toFixed(4)}</td>
                  <td className="py-2.5 pr-4 font-mono text-slate-200">{m.roc_auc.toFixed(4)}</td>
                  <td className="py-2.5 pr-4 font-mono text-slate-200">{m.f1_score.toFixed(4)}</td>
                  <td className="py-2.5 pr-4 font-mono text-slate-200">{m.recall.toFixed(4)}</td>
                  <td className="py-2.5 font-mono text-sky-300">
                    {lodoOverall[m.active_model]?.pr_auc?.toFixed(4) ?? '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Global SHAP Importance + Sources */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
          <h3 className="text-sm font-semibold text-white">Global SHAP Feature Importance (XGBoost)</h3>
          <p className="mb-3 text-xs text-slate-400">Mean |SHAP| contribution across 2024 temporal test observations</p>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={topShap} layout="vertical" margin={{ top: 4, right: 20, left: 10, bottom: 4 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" horizontal={false} />
                <XAxis type="number" tick={{ fill: '#94a3b8', fontSize: 11 }} stroke="#334155" />
                <YAxis
                  type="category"
                  dataKey="feature"
                  width={150}
                  tick={{ fill: '#cbd5e1', fontSize: 11 }}
                  stroke="#334155"
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    borderColor: '#334155',
                    borderRadius: '0.5rem',
                    fontSize: '12px',
                  }}
                />
                <Bar dataKey="mean_abs_shap" name="Mean |SHAP|" fill="#38bdf8" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
          <div className="mb-3 flex items-center gap-2">
            <Database className="h-4 w-4 text-sky-400" />
            <h3 className="text-sm font-semibold text-white">Registered Data Sources & Licensing</h3>
          </div>
          <div className="space-y-2.5">
            {(adminData?.sources || []).map((s) => (
              <div key={s.id} className="rounded-xl border border-slate-800 bg-slate-950/60 p-3 text-xs">
                <div className="flex items-center justify-between">
                  <a
                    href={s.url}
                    target="_blank"
                    rel="noreferrer"
                    className="font-semibold text-sky-300 hover:underline"
                  >
                    {s.name}
                  </a>
                  <span className="rounded bg-emerald-500/15 px-2 py-0.5 font-mono text-[10px] text-emerald-300">
                    {s.status}
                  </span>
                </div>
                <div className="mt-1 text-slate-400">{s.role}</div>
                <div className="mt-1.5 flex justify-between font-mono text-[10px] text-slate-500">
                  <span>Res: {s.native_resolution}</span>
                  <span>License: {s.license}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Pipeline Logs */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
        <div className="mb-3 flex items-center gap-2">
          <Terminal className="h-4 w-4 text-sky-400" />
          <h3 className="text-sm font-semibold text-white">System & Pipeline Audit Logs</h3>
        </div>
        <div className="space-y-2 font-mono text-xs">
          {(adminData?.pipeline_logs || []).map((lg) => (
            <div key={lg.id} className="rounded-lg border border-slate-800 bg-slate-950 px-3 py-2 text-slate-300">
              <span className="text-emerald-400">[{lg.level}]</span>{' '}
              <span className="text-sky-400">{lg.component}</span>: {lg.message}
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
