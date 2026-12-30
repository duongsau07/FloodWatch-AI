import { AlertTriangle, Calendar, MapPin } from 'lucide-react'
import type { FloodEventItem } from '../types'

interface HeaderProps {
  title: string
  subtitle: string
  selectedDate: string
  onDateChange: (date: string) => void
  events: FloodEventItem[]
}

const SEVERITY_VI: Record<string, string> = {
  EXTREME: 'Rất lớn',
  HIGH: 'Cao',
  MODERATE: 'Trung bình',
  LOW: 'Thấp',
}

export function Header({ title, subtitle, selectedDate, onDateChange, events }: HeaderProps) {
  return (
    <header className="border-b border-slate-800 bg-slate-900/60 backdrop-blur">
      <div className="flex flex-wrap items-center justify-between gap-4 px-6 py-4">
        <div>
          <h2 className="text-xl font-bold tracking-tight text-white">{title}</h2>
          <p className="text-xs text-slate-400">{subtitle}</p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <div className="flex items-center gap-2 rounded-lg border border-slate-800 bg-slate-950 px-3 py-1.5 text-xs text-slate-300">
            <MapPin className="h-3.5 w-3.5 text-sky-400" />
            <span>Hà Nội (5 quận nghiên cứu)</span>
          </div>

          <div className="flex items-center gap-2 rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5">
            <Calendar className="h-3.5 w-3.5 text-sky-400" />
            <select
              aria-label="Chọn ngày sự kiện"
              value={selectedDate}
              onChange={(e) => onDateChange(e.target.value)}
              className="bg-transparent text-xs font-medium text-slate-200 focus:outline-none"
            >
              {events.map((ev) => (
                <option key={ev.event_id} value={ev.event_date} className="bg-slate-900 text-slate-100">
                  {ev.event_date} — {ev.name} ({SEVERITY_VI[ev.severity] || ev.severity})
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      <div className="flex items-center gap-2 border-t border-slate-800/80 bg-amber-500/5 px-6 py-1.5 text-[11px] text-amber-200/90">
        <AlertTriangle className="h-3.5 w-3.5 shrink-0 text-amber-400" />
        <span>
          <strong>Lưu ý khoa học:</strong> Kết quả thể hiện <em>mức độ dễ bị ngập (Flood Susceptibility)</em> theo ô
          lưới ~600 m dựa trên dữ liệu và nhãn lịch sử (mưa vệ tinh CHIRPS ~0,05° / GPM IMERG ~0,1°), không đồng nhất
          với dự báo ngập thực tế từng tuyến phố.
        </span>
      </div>
    </header>
  )
}
