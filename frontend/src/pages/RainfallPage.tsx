import { useEffect, useState } from 'react'
import {
  Bar,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { CloudRain, Loader2 } from 'lucide-react'
import { fetchRainfall } from '../api/client'
import type { RainfallResponse } from '../types'

const DISTRICTS = [
  { code: 'HM', name: 'Hoàng Mai' },
  { code: 'TX', name: 'Thanh Xuân' },
  { code: 'HBT', name: 'Hai Bà Trưng' },
  { code: 'CG', name: 'Cầu Giấy' },
  { code: 'HK', name: 'Hoàn Kiếm' },
]

const YEAR_PRESETS = [
  { label: '2024 (Typhoon Yagi)', start: '2024-01-01', end: '2024-12-31' },
  { label: '2023 (Validation Year)', start: '2023-01-01', end: '2023-12-31' },
  { label: '2022 (May Extreme Rain)', start: '2022-01-01', end: '2022-12-31' },
  { label: '2018–2024 Full Archive', start: '2018-01-01', end: '2024-12-31' },
]

export function RainfallPage() {
  const [district, setDistrict] = useState('HM')
  const [presetIdx, setPresetIdx] = useState(0)
  const [granularity, setGranularity] = useState<'daily' | 'monthly'>('daily')
  const [data, setData] = useState<RainfallResponse | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const p = YEAR_PRESETS[presetIdx]
    const effGran = presetIdx === 3 ? 'monthly' : granularity
    setLoading(true)
    fetchRainfall({
      district_code: district,
      start_date: p.start,
      end_date: p.end,
      granularity: effGran,
    })
      .then(setData)
      .finally(() => setLoading(false))
  }, [district, presetIdx, granularity])

  const isMonthly = data?.granularity === 'monthly'

  return (
    <div className="space-y-6">
      {/* Filters */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-800 bg-slate-900/80 p-4">
        <div className="flex flex-wrap items-center gap-2">
          {DISTRICTS.map((d) => (
            <button
              key={d.code}
              onClick={() => setDistrict(d.code)}
              className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                district === d.code ? 'bg-sky-500 text-slate-950' : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
              }`}
            >
              {d.name}
            </button>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            value={presetIdx}
            onChange={(e) => setPresetIdx(Number(e.target.value))}
            className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-slate-200"
          >
            {YEAR_PRESETS.map((p, idx) => (
              <option key={p.label} value={idx}>
                {p.label}
              </option>
            ))}
          </select>

          <div className="flex rounded-lg border border-slate-700 bg-slate-950 p-0.5 text-xs">
            {(['daily', 'monthly'] as const).map((g) => (
              <button
                key={g}
                onClick={() => setGranularity(g)}
                className={`rounded-md px-2.5 py-1 capitalize ${
                  granularity === g ? 'bg-sky-500 text-slate-950 font-semibold' : 'text-slate-400'
                }`}
              >
                {g}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Summary KPIs */}
      {data?.summary && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[
            ['Total Precipitation', `${data.summary.total_rainfall_mm ?? 0} mm`, 'Period cumulative'],
            ['Peak 24h Rainfall', `${data.summary.max_1d_mm ?? 0} mm`, 'Single-day maximum'],
            ['Peak 3-Day Window', `${data.summary.max_3d_mm ?? 0} mm`, 'Antecedent saturation'],
            ['Peak 7-Day Window', `${data.summary.max_7d_mm ?? 0} mm`, `${data.summary.heavy_rain_days_gt_50mm ?? 0} heavy days (≥50mm)`],
          ].map(([label, val, sub]) => (
            <div key={label} className="rounded-2xl border border-slate-800 bg-slate-900/80 p-4">
              <div className="flex items-center justify-between text-xs text-slate-400">
                <span>{label}</span>
                <CloudRain className="h-4 w-4 text-sky-400" />
              </div>
              <div className="mt-2 font-mono text-2xl font-bold text-white">{val}</div>
              <div className="mt-1 text-[11px] text-slate-400">{sub}</div>
            </div>
          ))}
        </div>
      )}

      {/* Main Chart */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-semibold text-white">
              Precipitation Time Series & Rolling Accumulation ({district})
            </h3>
            <p className="text-xs text-slate-400">
              Source: {data?.summary?.source || 'CHIRPS v3 / NASA GPM IMERG'} · Native scale: ~
              {data?.summary?.native_resolution_deg ?? 0.05}° (mesoscale district resolution, not street-level gauges)
            </p>
          </div>
        </div>

        {loading ? (
          <div className="flex h-80 items-center justify-center text-xs text-slate-400">
            <Loader2 className="mr-2 h-4 w-4 animate-spin text-sky-400" /> Loading precipitation archive...
          </div>
        ) : (
          <div className="h-96">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={data?.series || []} margin={{ top: 10, right: 20, left: 0, bottom: 10 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis
                  dataKey={isMonthly ? 'month' : 'observation_date'}
                  tick={{ fill: '#94a3b8', fontSize: 11 }}
                  minTickGap={28}
                  stroke="#334155"
                />
                <YAxis
                  tick={{ fill: '#94a3b8', fontSize: 11 }}
                  stroke="#334155"
                  label={{ value: 'mm', angle: -90, position: 'insideLeft', fill: '#64748b', fontSize: 11 }}
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    borderColor: '#334155',
                    borderRadius: '0.5rem',
                    fontSize: '12px',
                  }}
                />
                <Legend wrapperStyle={{ fontSize: '12px' }} />
                {isMonthly ? (
                  <>
                    <Bar dataKey="rainfall_total_mm" name="Monthly Total (mm)" fill="#38bdf8" radius={[4, 4, 0, 0]} />
                    <Line
                      type="monotone"
                      dataKey="max_7d_mm"
                      name="Peak 7d Window (mm)"
                      stroke="#f97316"
                      strokeWidth={2}
                      dot={false}
                    />
                  </>
                ) : (
                  <>
                    <Bar dataKey="rainfall_1d" name="Daily Rainfall (mm)" fill="#38bdf8" opacity={0.7} />
                    <Line
                      type="monotone"
                      dataKey="rainfall_3d"
                      name="3-Day Cumulative (mm)"
                      stroke="#f59e0b"
                      strokeWidth={2}
                      dot={false}
                    />
                    <Line
                      type="monotone"
                      dataKey="rainfall_7d"
                      name="7-Day Cumulative (mm)"
                      stroke="#ef4444"
                      strokeWidth={2}
                      dot={false}
                    />
                  </>
                )}
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>
    </div>
  )
}
