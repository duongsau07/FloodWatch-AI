import { useEffect, useState } from 'react'
import { Eye, Loader2 } from 'lucide-react'
import { fetchPredictionDetail, fetchPredictions } from '../api/client'
import { RiskBadge } from '../components/RiskBadge'
import type { FloodEventItem, PredictionResult } from '../types'

interface Props {
  events: FloodEventItem[]
  onInspectPrediction: (pred: PredictionResult) => void
}

export function HistoryPage({ events, onInspectPrediction }: Props) {
  const [districtFilter, setDistrictFilter] = useState('ALL')
  const [riskFilter, setRiskFilter] = useState('ALL')
  const [predictions, setPredictions] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [loadingId, setLoadingId] = useState<number | null>(null)

  useEffect(() => {
    setLoading(true)
    fetchPredictions({
      district_code: districtFilter === 'ALL' ? undefined : districtFilter,
      risk_level: riskFilter === 'ALL' ? undefined : riskFilter,
      limit: 50,
    })
      .then((r) => setPredictions(r.predictions))
      .finally(() => setLoading(false))
  }, [districtFilter, riskFilter])

  async function handleInspect(id: number) {
    setLoadingId(id)
    try {
      const detail = await fetchPredictionDetail(id)
      onInspectPrediction(detail)
    } finally {
      setLoadingId(null)
    }
  }

  return (
    <div className="space-y-6">
      {/* Historical Events Catalog */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
        <h3 className="text-sm font-semibold text-white">Cataloged Historical Hanoi Events & Label Coverage</h3>
        <p className="mb-4 text-xs text-slate-400">
          Events are partitioned chronologically into Train (2018–2022), Validation (2023), and Test (2024) with zero
          event overlap; uncertain cells are preserved as <code className="text-amber-300">NULL</code>.
        </p>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-800 text-slate-400">
                <th className="py-2 pr-4">Date</th>
                <th className="py-2 pr-4">Event Name</th>
                <th className="py-2 pr-4">Split</th>
                <th className="py-2 pr-4">Peak 1d / 3d Rain</th>
                <th className="py-2 pr-4">Flooded (1)</th>
                <th className="py-2 pr-4">Non-Flood (0)</th>
                <th className="py-2">Uncertain (NULL)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {events.map((ev) => (
                <tr key={ev.event_id} className="hover:bg-slate-800/30">
                  <td className="py-2.5 pr-4 font-mono text-sky-300">{ev.event_date}</td>
                  <td className="py-2.5 pr-4 font-medium text-slate-100">{ev.name}</td>
                  <td className="py-2.5 pr-4">
                    <span className="rounded bg-slate-800 px-2 py-0.5 font-mono text-[10px] uppercase text-slate-300">
                      {ev.split_role}
                    </span>
                  </td>
                  <td className="py-2.5 pr-4 font-mono text-slate-300">
                    {ev.peak_rain_1d_mm} / {ev.peak_rain_3d_mm} mm
                  </td>
                  <td className="py-2.5 pr-4 font-mono text-orange-300">{ev.label_stats.flooded_cells}</td>
                  <td className="py-2.5 pr-4 font-mono text-emerald-300">{ev.label_stats.non_flooded_cells}</td>
                  <td className="py-2.5 font-mono text-amber-300">{ev.label_stats.uncertain_null_cells}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Persisted Prediction History */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="text-sm font-semibold text-white">Saved Prediction History</h3>
            <p className="text-xs text-slate-400">Audit log of persisted model inferences with version tracking</p>
          </div>

          <div className="flex items-center gap-2 text-xs">
            <select
              value={districtFilter}
              onChange={(e) => setDistrictFilter(e.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-200"
            >
              <option value="ALL">All Districts</option>
              <option value="HM">Hoàng Mai</option>
              <option value="TX">Thanh Xuân</option>
              <option value="HBT">Hai Bà Trưng</option>
              <option value="CG">Cầu Giấy</option>
              <option value="HK">Hoàn Kiếm</option>
            </select>

            <select
              value={riskFilter}
              onChange={(e) => setRiskFilter(e.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-200"
            >
              <option value="ALL">All Risk Levels</option>
              <option value="VERY_HIGH">Very High</option>
              <option value="HIGH">High</option>
              <option value="MODERATE">Moderate</option>
              <option value="LOW">Low</option>
              <option value="VERY_LOW">Very Low</option>
            </select>
          </div>
        </div>

        {loading ? (
          <div className="flex h-40 items-center justify-center text-xs text-slate-400">
            <Loader2 className="mr-2 h-4 w-4 animate-spin text-sky-400" /> Loading saved predictions...
          </div>
        ) : predictions.length === 0 ? (
          <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-8 text-center text-xs text-slate-400">
            No predictions match the selected filter criteria. Click any grid cell on the Map to create one.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400">
                  <th className="py-2 pr-4">ID</th>
                  <th className="py-2 pr-4">Grid Cell</th>
                  <th className="py-2 pr-4">District</th>
                  <th className="py-2 pr-4">Event Date</th>
                  <th className="py-2 pr-4">Probability</th>
                  <th className="py-2 pr-4">Risk Tier</th>
                  <th className="py-2 pr-4">Model</th>
                  <th className="py-2">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {predictions.map((p) => (
                  <tr key={p.id} className="hover:bg-slate-800/30">
                    <td className="py-2.5 pr-4 font-mono text-slate-400">#{p.id}</td>
                    <td className="py-2.5 pr-4 font-mono font-semibold text-sky-300">{p.grid_id}</td>
                    <td className="py-2.5 pr-4 text-slate-200">{p.district_name}</td>
                    <td className="py-2.5 pr-4 font-mono text-slate-300">{p.observation_date}</td>
                    <td className="py-2.5 pr-4 font-mono font-semibold text-white">
                      {(p.flood_probability * 100).toFixed(1)}%
                    </td>
                    <td className="py-2.5 pr-4">
                      <RiskBadge level={p.risk_level} />
                    </td>
                    <td className="py-2.5 pr-4 font-mono text-slate-400">v{p.model_version}</td>
                    <td className="py-2.5">
                      <button
                        onClick={() => handleInspect(p.id)}
                        disabled={loadingId === p.id}
                        className="inline-flex items-center gap-1 rounded-lg bg-slate-800 px-2.5 py-1 text-[11px] font-medium text-sky-300 hover:bg-slate-700"
                      >
                        <Eye className="h-3 w-3" /> SHAP Detail
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
