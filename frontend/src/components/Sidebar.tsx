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
  { id: 'dashboard', label: 'Tổng quan', subtitle: 'Chỉ số & thống kê', icon: LayoutDashboard },
  { id: 'map', label: 'Bản đồ nguy cơ ngập', subtitle: 'Web GIS Hà Nội', icon: MapIcon },
  { id: 'rainfall', label: 'Theo dõi lượng mưa', subtitle: 'Tích lũy 1 / 3 / 7 ngày', icon: CloudRain },
  { id: 'scenario', label: 'Mô phỏng & Giải thích SHAP', subtitle: 'Suy luận thời gian thực', icon: Sliders },
  { id: 'history', label: 'Lịch sử phân tích', subtitle: 'Sự kiện & nhật ký', icon: History },
  { id: 'admin', label: 'Dữ liệu & Mô hình AI', subtitle: 'Nguồn & đánh giá ML', icon: Database },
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
          <p className="text-[11px] font-medium text-sky-400">Hệ thống GIS Ngập lụt Hà Nội</p>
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
          <span>XGBoost v{modelVersion} đang hoạt động</span>
        </div>
        <p className="mt-1.5 text-[11px] leading-relaxed text-slate-400">
          Đánh giá mức độ dễ bị ngập theo ô lưới (~600 m), không phải hệ thống dự báo ngập chính xác từng con phố.
        </p>
      </div>
    </aside>
  )
}
