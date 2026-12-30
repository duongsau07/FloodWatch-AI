import { useEffect, useState } from 'react'
import { Eye, Loader2 } from 'lucide-react'
import { fetchPredictionDetail, fetchPredictions } from '../api/client'
import { RiskBadge } from '../components/RiskBadge'
import type { FloodEventItem, PredictionResult } from '../types'

interface Props {
  events: FloodEventItem[]
  onInspectPrediction: (pred: PredictionResult) => void
}

const SPLIT_VI: Record<string, string> = {
  train: 'Huấn luyện',
  val: 'Kiểm định',
  test: 'Kiểm thử',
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
      {/* Danh mục sự kiện lịch sử */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
        <h3 className="text-sm font-semibold text-white">Danh mục sự kiện mưa/ngập lịch sử & Độ phủ nhãn</h3>
        <p className="mb-4 text-xs text-slate-400">
          Các sự kiện được chia theo trình tự thời gian: Huấn luyện (2018–2022), Kiểm định (2023) và Kiểm thử (2024)
          không trùng lặp; ô chưa chắc chắn được giữ nguyên là <code className="text-amber-300">NULL</code>.
        </p>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-800 text-slate-400">
                <th className="py-2 pr-4">Ngày</th>
                <th className="py-2 pr-4">Tên sự kiện</th>
                <th className="py-2 pr-4">Phân tập</th>
                <th className="py-2 pr-4">Mưa đỉnh 1d / 3d</th>
                <th className="py-2 pr-4">Ngập (1)</th>
                <th className="py-2 pr-4">Không ngập (0)</th>
                <th className="py-2">Chưa xác định (NULL)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {events.map((ev) => (
                <tr key={ev.event_id} className="hover:bg-slate-800/30">
                  <td className="py-2.5 pr-4 font-mono text-sky-300">{ev.event_date}</td>
                  <td className="py-2.5 pr-4 font-medium text-slate-100">{ev.name}</td>
                  <td className="py-2.5 pr-4">
                    <span className="rounded bg-slate-800 px-2 py-0.5 text-[10px] font-medium text-slate-300">
                      {SPLIT_VI[ev.split_role] || ev.split_role}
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

      {/* Lịch sử phân tích đã lưu */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="text-sm font-semibold text-white">Lịch sử phân tích đã lưu</h3>
            <p className="text-xs text-slate-400">Nhật ký các lần suy luận mô hình gắn với phiên bản & thời điểm</p>
          </div>

          <div className="flex items-center gap-2 text-xs">
            <select
              value={districtFilter}
              onChange={(e) => setDistrictFilter(e.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-200"
            >
              <option value="ALL">Tất cả các quận</option>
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
              <option value="ALL">Tất cả mức nguy cơ</option>
              <option value="VERY_HIGH">Rất cao</option>
              <option value="HIGH">Cao</option>
              <option value="MODERATE">Trung bình</option>
              <option value="LOW">Thấp</option>
              <option value="VERY_LOW">Rất thấp</option>
            </select>
          </div>
        </div>

        {loading ? (
          <div className="flex h-40 items-center justify-center text-xs text-slate-400">
            <Loader2 className="mr-2 h-4 w-4 animate-spin text-sky-400" /> Đang tải lịch sử phân tích...
          </div>
        ) : predictions.length === 0 ? (
          <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-8 text-center text-xs text-slate-400">
            Không có bản ghi phù hợp với bộ lọc. Hãy chọn một ô lưới trên Bản đồ để tạo phân tích mới.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400">
                  <th className="py-2 pr-4">Mã</th>
                  <th className="py-2 pr-4">Ô lưới</th>
                  <th className="py-2 pr-4">Quận</th>
                  <th className="py-2 pr-4">Ngày quan sát</th>
                  <th className="py-2 pr-4">Xác suất</th>
                  <th className="py-2 pr-4">Mức nguy cơ</th>
                  <th className="py-2 pr-4">Phiên bản</th>
                  <th className="py-2">Thao tác</th>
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
                        <Eye className="h-3 w-3" /> Xem SHAP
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
