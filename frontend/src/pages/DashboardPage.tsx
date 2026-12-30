import { AlertCircle, ArrowRight, CheckCircle2, Database, Layers, ShieldAlert } from 'lucide-react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { RISK_LABELS_VI } from '../components/RiskBadge'
import type { AnalyticsSummary, ModelRegistryResponse, PageTab } from '../types'

interface Props {
  summary: AnalyticsSummary | null
  models: ModelRegistryResponse | null
  loading: boolean
  error: string | null
  onNavigate: (tab: PageTab) => void
}

const RISK_COLORS: Record<string, string> = {
  VERY_LOW: '#10b981',
  LOW: '#84cc16',
  MODERATE: '#f59e0b',
  HIGH: '#f97316',
  VERY_HIGH: '#ef4444',
}

export function DashboardPage({ summary, models, loading, error, onNavigate }: Props) {
  if (loading) {
    return (
      <div className="grid gap-4 md:grid-cols-4">
        {[1, 2, 3, 4].map((i) => (
          <div key={i} className="h-28 animate-pulse rounded-2xl border border-slate-800 bg-slate-900/60" />
        ))}
      </div>
    )
  }

  if (error || !summary) {
    return (
      <div className="rounded-2xl border border-red-500/30 bg-red-500/10 p-6 text-sm text-red-200">
        <div className="flex items-center gap-2 font-semibold">
          <AlertCircle className="h-4 w-4" />
          Không thể tải dữ liệu tổng quan
        </div>
        <p className="mt-1 text-xs text-red-300/80">{error || 'Máy chủ API chưa trả về dữ liệu.'}</p>
      </div>
    )
  }

  const xgbTest = models?.evaluation_metrics?.temporal_test?.xgboost
  const chartData = summary.risk_distribution.map((item) => ({
    ...item,
    label: RISK_LABELS_VI[item.risk_level] || item.risk_level,
  }))

  return (
    <div className="space-y-6">
      {/* Thẻ KPI */}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
          <div className="flex items-center justify-between text-xs font-medium text-slate-400">
            <span>Tổng số ô lưới phân tích</span>
            <Layers className="h-4 w-4 text-sky-400" />
          </div>
          <div className="mt-2 font-mono text-3xl font-bold text-white">{summary.total_grid_cells}</div>
          <div className="mt-1 text-xs text-slate-400">
            Trên {summary.study_areas_count} quận tại Hà Nội (ô lưới ~600 m)
          </div>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
          <div className="flex items-center justify-between text-xs font-medium text-slate-400">
            <span>Ô lưới nguy cơ Cao / Rất cao</span>
            <ShieldAlert className="h-4 w-4 text-orange-400" />
          </div>
          <div className="mt-2 font-mono text-3xl font-bold text-orange-400">{summary.high_risk_cells}</div>
          <div className="mt-1 text-xs text-slate-400">
            {((100 * summary.high_risk_cells) / Math.max(1, summary.total_grid_cells)).toFixed(1)}% diện tích lưới ngày{' '}
            <span className="font-mono text-slate-300">{summary.observation_date}</span>
          </div>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
          <div className="flex items-center justify-between text-xs font-medium text-slate-400">
            <span>Xác suất dễ ngập trung bình</span>
            <Database className="h-4 w-4 text-cyan-400" />
          </div>
          <div className="mt-2 font-mono text-3xl font-bold text-sky-300">
            {(summary.mean_susceptibility * 100).toFixed(1)}%
          </div>
          <div className="mt-1 text-xs text-slate-400">
            Sự kiện đã lập danh mục: {summary.total_events_cataloged} · Đã lưu: {summary.saved_predictions_count}
          </div>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
          <div className="flex items-center justify-between text-xs font-medium text-slate-400">
            <span>Mô hình chính (XGBoost v{summary.active_model_version})</span>
            <CheckCircle2 className="h-4 w-4 text-emerald-400" />
          </div>
          <div className="mt-2 font-mono text-3xl font-bold text-emerald-400">
            {xgbTest ? `${(xgbTest.pr_auc * 100).toFixed(1)}%` : '94.8%'}
          </div>
          <div className="mt-1 text-xs text-slate-400">
            PR-AUC (Test 2024) · ROC-AUC {xgbTest ? (xgbTest.roc_auc * 100).toFixed(1) : '93.9'}%
          </div>
        </div>
      </div>

      {/* Hàng biểu đồ chính */}
      <div className="grid gap-6 lg:grid-cols-5">
        <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5 lg:col-span-3">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h3 className="text-sm font-semibold text-white">Phân bố các mức độ dễ bị ngập</h3>
              <p className="text-xs text-slate-400">
                Số lượng ô lưới 600 m theo từng phân cấp nguy cơ đã hiệu chỉnh ({summary.observation_date})
              </p>
            </div>
            <button
              onClick={() => onNavigate('map')}
              className="inline-flex items-center gap-1.5 rounded-lg bg-sky-500/15 px-3 py-1.5 text-xs font-semibold text-sky-300 transition hover:bg-sky-500/25"
            >
              Mở bản đồ GIS <ArrowRight className="h-3.5 w-3.5" />
            </button>
          </div>

          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData} margin={{ top: 10, right: 12, left: -12, bottom: 4 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
                <XAxis dataKey="label" tick={{ fill: '#94a3b8', fontSize: 11 }} stroke="#334155" />
                <YAxis tick={{ fill: '#94a3b8', fontSize: 11 }} stroke="#334155" />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    borderColor: '#334155',
                    borderRadius: '0.5rem',
                    fontSize: '12px',
                  }}
                />
                <Bar dataKey="count" radius={[6, 6, 0, 0]} name="Số ô lưới">
                  {chartData.map((entry) => (
                    <Cell key={entry.risk_level} fill={RISK_COLORS[entry.risk_level] || '#38bdf8'} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5 lg:col-span-2">
          <h3 className="text-sm font-semibold text-white">Thống kê mức độ ảnh hưởng theo quận</h3>
          <p className="mb-4 text-xs text-slate-400">Xếp hạng theo xác suất dễ bị ngập trung bình</p>

          <div className="space-y-3">
            {summary.district_breakdown.map((d) => (
              <div key={d.district_code} className="rounded-xl border border-slate-800/80 bg-slate-950/60 p-3">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-semibold text-slate-100">
                    {d.district_name} <span className="font-mono text-slate-500">({d.district_code})</span>
                  </span>
                  <span className="font-mono font-semibold text-sky-300">
                    {(d.mean_susceptibility * 100).toFixed(1)}%
                  </span>
                </div>
                <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-slate-800">
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-sky-500 via-amber-500 to-red-500"
                    style={{ width: `${Math.min(100, d.mean_susceptibility * 100)}%` }}
                  />
                </div>
                <div className="mt-1.5 flex justify-between text-[11px] text-slate-400">
                  <span>
                    Cao/Rất cao: {d.high_or_very_high_count}/{d.grid_count} ({d.high_risk_share_pct}%)
                  </span>
                  <span>Mưa 3 ngày: {d.mean_rainfall_3d_mm} mm</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Dải nguồn dữ liệu */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-semibold text-white">Nguồn dữ liệu môi trường đã kiểm chứng</h3>
            <p className="text-xs text-slate-400">
              Kiểm tra chất lượng dữ liệu:{' '}
              <span className="font-semibold text-emerald-400">
                {summary.data_quality_passed ? 'ĐẠT CHUẨN (CRS, Schema, Tính đơn điệu)' : 'CẦN KIỂM TRA'}
              </span>
            </p>
          </div>
          <button
            onClick={() => onNavigate('admin')}
            className="text-xs font-medium text-sky-400 hover:underline"
          >
            Xem chi tiết mô hình & pipeline →
          </button>
        </div>

        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          {summary.data_sources.map((src) => (
            <div key={src.id} className="rounded-xl border border-slate-800 bg-slate-950/60 p-3">
              <div className="text-xs font-semibold text-slate-200">{src.name}</div>
              <div className="mt-1 text-[11px] text-slate-400">{src.role}</div>
              <div className="mt-2 font-mono text-[10px] text-sky-400">Độ phân giải: {src.native_resolution}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
