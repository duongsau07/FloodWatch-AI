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
  { label: 'Năm 2024 (Bão số 3 Yagi)', start: '2024-01-01', end: '2024-12-31' },
  { label: 'Năm 2023 (Tập kiểm định Validation)', start: '2023-01-01', end: '2023-12-31' },
  { label: 'Năm 2022 (Mưa cực đoan tháng 5)', start: '2022-01-01', end: '2022-12-31' },
  { label: 'Toàn giai đoạn 2018 – 2024', start: '2018-01-01', end: '2024-12-31' },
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
  const districtName = DISTRICTS.find((d) => d.code === district)?.name || district

  return (
    <div className="space-y-6">
      {/* Bộ lọc */}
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
            {[
              { id: 'daily' as const, label: 'Theo ngày' },
              { id: 'monthly' as const, label: 'Theo tháng' },
            ].map((g) => (
              <button
                key={g.id}
                onClick={() => setGranularity(g.id)}
                className={`rounded-md px-2.5 py-1 ${
                  granularity === g.id ? 'bg-sky-500 text-slate-950 font-semibold' : 'text-slate-400'
                }`}
              >
                {g.label}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Thẻ tóm tắt */}
      {data?.summary && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[
            ['Tổng lượng mưa', `${data.summary.total_rainfall_mm ?? 0} mm`, 'Tích lũy trong giai đoạn chọn'],
            ['Lượng mưa đỉnh 24 giờ', `${data.summary.max_1d_mm ?? 0} mm`, 'Cực đại trong 1 ngày'],
            ['Tổng mưa đỉnh 3 ngày', `${data.summary.max_3d_mm ?? 0} mm`, 'Phản ánh độ bão hòa mặt đất'],
            [
              'Tổng mưa đỉnh 7 ngày',
              `${data.summary.max_7d_mm ?? 0} mm`,
              `${data.summary.heavy_rain_days_gt_50mm ?? 0} ngày mưa to (≥ 50 mm)`,
            ],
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

      {/* Biểu đồ chính */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-semibold text-white">
              Chuỗi lượng mưa & Tích lũy trượt – Quận {districtName}
            </h3>
            <p className="text-xs text-slate-400">
              Nguồn: {data?.summary?.source || 'CHIRPS v3 / NASA GPM IMERG'} · Độ phân giải lưới ~
              {data?.summary?.native_resolution_deg ?? 0.05}° (quy mô quận, không phải trạm đo cấp đường phố)
            </p>
          </div>
        </div>

        {loading ? (
          <div className="flex h-80 items-center justify-center text-xs text-slate-400">
            <Loader2 className="mr-2 h-4 w-4 animate-spin text-sky-400" /> Đang tải dữ liệu lượng mưa...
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
                    <Bar dataKey="rainfall_total_mm" name="Tổng mưa tháng (mm)" fill="#38bdf8" radius={[4, 4, 0, 0]} />
                    <Line
                      type="monotone"
                      dataKey="max_7d_mm"
                      name="Đỉnh tích lũy 7 ngày (mm)"
                      stroke="#f97316"
                      strokeWidth={2}
                      dot={false}
                    />
                  </>
                ) : (
                  <>
                    <Bar dataKey="rainfall_1d" name="Mưa theo ngày (mm)" fill="#38bdf8" opacity={0.7} />
                    <Line
                      type="monotone"
                      dataKey="rainfall_3d"
                      name="Mưa tích lũy 3 ngày (mm)"
                      stroke="#f59e0b"
                      strokeWidth={2}
                      dot={false}
                    />
                    <Line
                      type="monotone"
                      dataKey="rainfall_7d"
                      name="Mưa tích lũy 7 ngày (mm)"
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
