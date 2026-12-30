import { useEffect, useState } from 'react'
import { fetchAnalyticsSummary, fetchFloodEvents, fetchModels } from './api/client'
import { Header } from './components/Header'
import { Sidebar } from './components/Sidebar'
import { AdminDataPage } from './pages/AdminDataPage'
import { DashboardPage } from './pages/DashboardPage'
import { FloodMapPage } from './pages/FloodMapPage'
import { HistoryPage } from './pages/HistoryPage'
import { PredictionDetailPage } from './pages/PredictionDetailPage'
import { RainfallPage } from './pages/RainfallPage'
import type {
  AnalyticsSummary,
  FloodEventItem,
  ModelRegistryResponse,
  PageTab,
  PredictionResult,
} from './types'

const TAB_META: Record<PageTab, { title: string; subtitle: string }> = {
  dashboard: {
    title: 'Bảng điều khiển Tổng quan Nguy cơ Ngập',
    subtitle: 'Phân bố mức độ dễ bị ngập theo quận, ô lưới 600 m và chỉ số đánh giá mô hình XGBoost',
  },
  map: {
    title: 'Bản đồ Tương tác Mức độ Dễ bị Ngập',
    subtitle: 'Chọn bất kỳ ô lưới 600 m nào tại Hà Nội để chạy suy luận trực tiếp và xem giải thích SHAP',
  },
  rainfall: {
    title: 'Theo dõi Lượng mưa & Tích lũy theo Cửa sổ',
    subtitle: 'Chuỗi lượng mưa ngày và tổng mưa tích lũy 3 ngày / 7 ngày tại các quận Hà Nội',
  },
  scenario: {
    title: 'Chi tiết Dự đoán & Mô phỏng Kịch bản (SHAP)',
    subtitle: 'Điều chỉnh địa hình, lượng mưa, ảnh vệ tinh để quan sát tác động tới xác suất dễ bị ngập',
  },
  history: {
    title: 'Lịch sử Sự kiện Ngập & Nhật ký Phân tích',
    subtitle: 'Danh mục sự kiện lịch sử (bảo toàn nhãn NULL chưa xác định) và lịch sử dự đoán đã lưu',
  },
  admin: {
    title: 'Quản trị Dữ liệu & Theo dõi Mô hình (MLOps)',
    subtitle: 'So sánh Logistic Regression / Random Forest / XGBoost, SHAP toàn cục, nguồn dữ liệu và log',
  },
}

export default function App() {
  const [activeTab, setActiveTab] = useState<PageTab>('dashboard')
  const [selectedDate, setSelectedDate] = useState('2024-09-10')
  const [events, setEvents] = useState<FloodEventItem[]>([])
  const [summary, setSummary] = useState<AnalyticsSummary | null>(null)
  const [models, setModels] = useState<ModelRegistryResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [inspectedPrediction, setInspectedPrediction] = useState<PredictionResult | null>(null)

  useEffect(() => {
    Promise.all([fetchFloodEvents(), fetchModels()])
      .then(([evRes, modRes]) => {
        setEvents(evRes.events)
        setModels(modRes)
      })
      .catch(() => {})
  }, [])

  useEffect(() => {
    setLoading(true)
    setError(null)
    fetchAnalyticsSummary(selectedDate)
      .then(setSummary)
      .catch((err) => setError(err?.message || 'Không thể kết nối tới máy chủ API FloodWatch AI'))
      .finally(() => setLoading(false))
  }, [selectedDate])

  const meta = TAB_META[activeTab]

  return (
    <div className="flex min-h-screen bg-slate-950 text-slate-100">
      <Sidebar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        modelVersion={models?.active_version || '1.0.0'}
      />

      <div className="flex min-w-0 flex-1 flex-col">
        <Header
          title={meta.title}
          subtitle={meta.subtitle}
          selectedDate={selectedDate}
          onDateChange={setSelectedDate}
          events={events}
        />

        <main className="flex-1 overflow-y-auto p-6">
          {activeTab === 'dashboard' && (
            <DashboardPage
              summary={summary}
              models={models}
              loading={loading}
              error={error}
              onNavigate={setActiveTab}
            />
          )}
          {activeTab === 'map' && <FloodMapPage selectedDate={selectedDate} />}
          {activeTab === 'rainfall' && <RainfallPage />}
          {activeTab === 'scenario' && <PredictionDetailPage initialPrediction={inspectedPrediction} />}
          {activeTab === 'history' && (
            <HistoryPage
              events={events}
              onInspectPrediction={(pred) => {
                setInspectedPrediction(pred)
                setActiveTab('scenario')
              }}
            />
          )}
          {activeTab === 'admin' && <AdminDataPage models={models} />}
        </main>
      </div>
    </div>
  )
}
