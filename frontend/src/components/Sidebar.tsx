import {
  Activity,
  CloudRain,
  Database,
  History,
  LayoutDashboard,
  Map as MapIcon,
  Sliders,
  Waves,
} from 'lucide-react'
import type { PageTab } from '../types'

interface SidebarProps {
  activeTab: PageTab
  onSelectTab: (tab: PageTab) => void
  modelVersion: string
}

const NAV_ITEMS: { id: PageTab; label: string; subtitle: string; icon: any }[] = [
  { id: 'dashboard', label: 'Dashboard', subtitle: 'Overview & KPIs', icon: LayoutDashboard },
  { id: 'map', label: 'Susceptibility Map', subtitle: 'Hanoi Web GIS', icon: MapIcon },
  { id: 'rainfall', label: 'Rainfall Monitor', subtitle: '1d / 3d / 7d Trends', icon: CloudRain },
  { id: 'scenario', label: 'SHAP & Scenario Lab', subtitle: 'Live Inference', icon: Sliders },
  { id: 'history', label: 'Historical Analysis', subtitle: 'Events & Logs', icon: History },
  { id: 'admin', label: 'Data & ML Ops', subtitle: 'Models & Sources', icon: Database },
]

export function Sidebar({ activeTab, onSelectTab, modelVersion }: SidebarProps) {
  return (
    <aside className="flex w-64 shrink-0 flex-col border-r border-slate-800 bg-slate-900/90">
      <div className="flex items-center gap-3 border-b border-slate-800 px-5 py-4">
        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-sky-500 to-blue-600 shadow-lg shadow-sky-500/20">
          <Waves className="h-5 w-5 text-white" />
        </div>
        <div>
          <h1 className="text-base font-bold tracking-tight text-white">FloodWatch AI</h1>
          <p className="text-[11px] font-medium text-sky-400">Hanoi Susceptibility GIS</p>
        </div>
      </div>

      <nav className="flex-1 space-y-1 p-3">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon
          const active = activeTab === item.id
          return (
            <button
              key={item.id}
              onClick={() => onSelectTab(item.id)}
              className={`flex w-full items-center gap-3 rounded-xl px-3.5 py-2.5 text-left transition-all ${
                active
                  ? 'bg-sky-500/15 text-sky-300 ring-1 ring-sky-500/30'
                  : 'text-slate-400 hover:bg-slate-800/70 hover:text-slate-100'
              }`}
            >
              <Icon className={`h-4 w-4 shrink-0 ${active ? 'text-sky-400' : 'text-slate-500'}`} />
              <div>
                <div className="text-sm font-semibold leading-tight">{item.label}</div>
                <div className="text-[11px] text-slate-500">{item.subtitle}</div>
              </div>
            </button>
          )
        })}
      </nav>

      <div className="m-3 rounded-xl border border-slate-800 bg-slate-950/70 p-3.5">
        <div className="flex items-center gap-2 text-xs font-semibold text-emerald-400">
          <Activity className="h-3.5 w-3.5" />
          <span>XGBoost v{modelVersion} Active</span>
        </div>
        <p className="mt-1.5 text-[11px] leading-relaxed text-slate-400">
          Grid-level (~600 m) susceptibility assessment. Not a deterministic street-level flood forecast.
        </p>
      </div>
    </aside>
  )
}
