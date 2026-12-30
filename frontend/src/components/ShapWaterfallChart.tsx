import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import type { ShapContribution } from '../types'

interface Props {
  contributions: ShapContribution[]
  height?: number
}

export const FEATURE_LABELS_VI: Record<string, string> = {
  rainfall_1d: 'Mưa 1 ngày (mm)',
  rainfall_3d: 'Mưa tích lũy 3 ngày (mm)',
  rainfall_7d: 'Mưa tích lũy 7 ngày (mm)',
  rainfall_max_7d: 'Mưa đỉnh trong 7 ngày',
  elevation: 'Độ cao địa hình (m)',
  slope: 'Độ dốc (°)',
  relative_elevation: 'Độ chênh cao cục bộ (m)',
  distance_to_river: 'Khoảng cách tới sông (m)',
  impervious_ratio: 'Tỷ lệ bề mặt bê tông hóa',
  ndwi: 'Chỉ số nước NDWI',
  sar_vv_change: 'Biến đổi radar Sentinel-1 (dB)',
  topographic_wetness_proxy: 'Chỉ số ẩm địa hình',
  rain_intensity_ratio: 'Tỷ lệ cường độ mưa',
  drainage_stress_index: 'Chỉ số áp lực thoát nước',
}

export function ShapWaterfallChart({ contributions, height = 270 }: Props) {
  const data = contributions.map((c) => ({
    name: FEATURE_LABELS_VI[c.feature] || c.feature,
    feature: c.feature,
    value: c.feature_value,
    shap: Number(c.shap_value.toFixed(4)),
  }))

  return (
    <div style={{ width: '100%', height }}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} layout="vertical" margin={{ top: 6, right: 20, left: 10, bottom: 6 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" horizontal={false} />
          <XAxis type="number" tick={{ fill: '#94a3b8', fontSize: 11 }} stroke="#334155" />
          <YAxis
            type="category"
            dataKey="name"
            width={158}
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
            formatter={(val: any, _name: any, item: any) => [
              `${val >= 0 ? '+' : ''}${val} log-odds (giá trị = ${item.payload.value})`,
              'Đóng góp SHAP',
            ]}
          />
          <ReferenceLine x={0} stroke="#64748b" strokeWidth={1.5} />
          <Bar dataKey="shap" radius={[4, 4, 4, 4]}>
            {data.map((entry, idx) => (
              <Cell key={idx} fill={entry.shap >= 0 ? '#f97316' : '#38bdf8'} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}
