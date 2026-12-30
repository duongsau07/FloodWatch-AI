import { useState } from 'react'
import { Loader2, Play, RotateCcw } from 'lucide-react'
import { runPredict } from '../api/client'
import { RiskBadge } from '../components/RiskBadge'
import { FEATURE_LABELS_VI, ShapWaterfallChart } from '../components/ShapWaterfallChart'
import type { PredictionResult } from '../types'

const DEFAULT_SCENARIO = {
  elevation: 5.2,
  slope: 0.11,
  relative_elevation: -0.8,
  distance_to_river: 240,
  impervious_ratio: 0.86,
  rainfall_1d: 145,
  rainfall_3d: 240,
  rainfall_7d: 310,
  ndwi: 0.12,
  sar_vv_change: -2.6,
}

const SLIDER_SPECS: {
  key: keyof typeof DEFAULT_SCENARIO
  label: string
  unit: string
  min: number
  max: number
  step: number
}[] = [
  { key: 'elevation', label: 'Độ cao địa hình (SRTM DEM)', unit: 'm', min: 3, max: 15, step: 0.1 },
  { key: 'slope', label: 'Độ dốc địa hình', unit: '°', min: 0.02, max: 2.0, step: 0.02 },
  { key: 'relative_elevation', label: 'Độ chênh cao cục bộ (vùng trũng)', unit: 'm', min: -3, max: 3, step: 0.1 },
  { key: 'distance_to_river', label: 'Khoảng cách tới sông / kênh thoát nước', unit: 'm', min: 20, max: 2500, step: 20 },
  { key: 'impervious_ratio', label: 'Tỷ lệ bề mặt bê tông hóa', unit: '', min: 0.35, max: 0.98, step: 0.01 },
  { key: 'rainfall_1d', label: 'Lượng mưa 24 giờ', unit: 'mm', min: 0, max: 260, step: 5 },
  { key: 'rainfall_3d', label: 'Lượng mưa tích lũy 3 ngày', unit: 'mm', min: 0, max: 420, step: 5 },
  { key: 'rainfall_7d', label: 'Lượng mưa tích lũy 7 ngày', unit: 'mm', min: 0, max: 550, step: 10 },
  { key: 'ndwi', label: 'Chỉ số nước mặt NDWI (Sentinel-2)', unit: '', min: -0.6, max: 0.6, step: 0.02 },
  { key: 'sar_vv_change', label: 'Biến đổi tán xạ radar Sentinel-1 VV', unit: 'dB', min: -6, max: 2, step: 0.1 },
]

export function PredictionDetailPage({ initialPrediction }: { initialPrediction: PredictionResult | null }) {
  const [inputs, setInputs] = useState(DEFAULT_SCENARIO)
  const [result, setResult] = useState<PredictionResult | null>(initialPrediction)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function handleRun() {
    setLoading(true)
    setError(null)
    try {
      const res = await runPredict({
        features: {
          ...inputs,
          rainfall_3d: Math.max(inputs.rainfall_3d, inputs.rainfall_1d),
          rainfall_7d: Math.max(inputs.rainfall_7d, inputs.rainfall_3d, inputs.rainfall_1d),
        },
        persist: false,
      })
      setResult(res)
    } catch (err: any) {
      setError(err?.response?.data?.detail || err?.message || 'Suy luận thất bại')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-5">
      {/* Trái: Bộ mô phỏng giả định */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5 lg:col-span-2">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-sm font-semibold text-white">Mô phỏng Kịch bản Thủy văn (What-If)</h3>
            <p className="text-xs text-slate-400">
              Thay đổi địa hình, lượng mưa và ảnh vệ tinh để chạy XGBoost + SHAP trực tiếp
            </p>
          </div>
          <button
            onClick={() => setInputs(DEFAULT_SCENARIO)}
            className="rounded-lg border border-slate-700 p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
            title="Khôi phục kịch bản mẫu Hoàng Mai – Bão Yagi"
          >
            <RotateCcw className="h-3.5 w-3.5" />
          </button>
        </div>

        <div className="mt-4 space-y-3">
          {SLIDER_SPECS.map((s) => (
            <div key={s.key}>
              <div className="flex justify-between text-xs">
                <span className="text-slate-300">{s.label}</span>
                <span className="font-mono font-semibold text-sky-300">
                  {inputs[s.key]} {s.unit}
                </span>
              </div>
              <input
                type="range"
                min={s.min}
                max={s.max}
                step={s.step}
                value={inputs[s.key]}
                onChange={(e) => setInputs({ ...inputs, [s.key]: Number(e.target.value) })}
                className="mt-1 w-full accent-sky-500"
              />
            </div>
          ))}
        </div>

        <button
          onClick={handleRun}
          disabled={loading}
          className="mt-5 flex w-full items-center justify-center gap-2 rounded-xl bg-sky-500 px-4 py-2.5 text-sm font-semibold text-slate-950 transition hover:bg-sky-400 disabled:opacity-50"
        >
          {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
          Chạy suy luận XGBoost & Giải thích SHAP
        </button>

        {error && <p className="mt-2 text-xs text-red-400">{error}</p>}
      </div>

      {/* Phải: Kết quả & SHAP */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5 lg:col-span-3">
        {!result ? (
          <div className="flex h-full min-h-[380px] flex-col items-center justify-center text-center">
            <h3 className="text-sm font-semibold text-white">Sẵn sàng đánh giá mức độ dễ bị ngập</h3>
            <p className="mt-1 max-w-md text-xs text-slate-400">
              Nhấn nút <strong>Chạy suy luận XGBoost & Giải thích SHAP</strong> ở bên trái hoặc chọn một bản ghi đã lưu
              trong mục <strong>Lịch sử phân tích</strong> để xem đầy đủ đặc trưng và biểu đồ SHAP.
            </p>
          </div>
        ) : (
          <div className="space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 pb-4">
              <div>
                <div className="font-mono text-xs text-sky-400">
                  {result.grid_id === 'CUSTOM_SCENARIO' ? 'KỊCH BẢN GIẢ ĐỊNH' : result.grid_id}{' '}
                  {result.district_name ? `· ${result.district_name}` : ''} · Mô hình v{result.model_version}
                </div>
                <div className="mt-1 flex items-baseline gap-3">
                  <span className="font-mono text-4xl font-bold text-white">
                    {(result.flood_probability * 100).toFixed(1)}%
                  </span>
                  <RiskBadge level={result.risk_level} size="md" />
                </div>
                <div className="mt-1 text-xs text-slate-400">
                  Loại phân tích: <span className="font-mono text-slate-300">Mức độ dễ bị ngập (susceptibility)</span>{' '}
                  · Thời điểm dữ liệu: <span className="font-mono text-slate-300">{result.data_timestamp}</span>
                </div>
              </div>

              {result.decision_threshold !== undefined && (
                <div className="rounded-xl border border-slate-800 bg-slate-950/70 px-4 py-2.5 text-right">
                  <div className="text-[11px] text-slate-400">Ngưỡng tối ưu (Validation)</div>
                  <div className="font-mono text-lg font-bold text-amber-300">
                    {(result.decision_threshold * 100).toFixed(1)}%
                  </div>
                </div>
              )}
            </div>

            <div>
              <h4 className="mb-1 text-xs font-semibold uppercase tracking-wider text-slate-300">
                Các đặc trưng đóng góp mạnh nhất (SHAP Log-Odds)
              </h4>
              <ShapWaterfallChart contributions={result.shap_explanation.top_contributions} height={290} />
              <p className="mt-1 text-[11px] text-slate-500">
                Giá trị SHAP phản ánh mức đóng góp của từng đặc trưng vào điểm số của mô hình đã huấn luyện, không diễn
                giải như quan hệ nhân quả vật lý trực tiếp.
              </p>
            </div>

            <div>
              <h4 className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-300">
                Toàn bộ vector đặc trưng đầu vào XGBoost
              </h4>
              <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 md:grid-cols-4">
                {Object.entries(result.features).map(([k, v]) => (
                  <div key={k} className="rounded-lg border border-slate-800 bg-slate-950/60 px-2.5 py-2">
                    <div className="truncate text-[10px] text-slate-400" title={FEATURE_LABELS_VI[k] || k}>
                      {FEATURE_LABELS_VI[k] || k}
                    </div>
                    <div className="font-mono text-xs font-semibold text-slate-100">{v}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
