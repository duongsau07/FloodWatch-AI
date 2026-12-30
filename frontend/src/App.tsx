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
    title: 'Executive Susceptibility Dashboard',
    subtitle: 'District-level exposure, tier distribution, and validated XGBoost metrics',
  },
  map: {
    title: 'Interactive Flood Susceptibility Map',
    subtitle: 'Click any 600 m Hanoi grid cell for live inference and local SHAP attribution',
  },
  rainfall: {
    title: 'Precipitation & Rolling Window Monitor',
    subtitle: 'Daily, 3-day, and 7-day cumulative rainfall tracking across Hanoi districts',
  },
  scenario: {
    title: 'Prediction Detail & What-If Scenario Lab',
    subtitle: 'Simulate hydrological conditions and inspect SHAP feature contributions',
  },
  history: {
    title: 'Historical Events & Inference Audit Log',
    subtitle: 'Verified storm catalog (with NULL uncertain labels) and persisted predictions',
  },
  admin: {
    title: 'Data Governance & MLOps Registry',
    subtitle: 'Model benchmarks, Spatial LODO CV, global SHAP importance, and pipeline logs',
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
      .catch((err) => setError(err?.message || 'Could not reach FloodWatch AI API'))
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
