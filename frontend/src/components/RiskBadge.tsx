import type { RiskLevel } from '../types'

const RISK_STYLES: Record<RiskLevel, { bg: string; text: string; border: string; label: string }> = {
  VERY_LOW: {
    bg: 'bg-emerald-500/15',
    text: 'text-emerald-300',
    border: 'border-emerald-500/30',
    label: 'Rất thấp',
  },
  LOW: {
    bg: 'bg-lime-500/15',
    text: 'text-lime-300',
    border: 'border-lime-500/30',
    label: 'Thấp',
  },
  MODERATE: {
    bg: 'bg-amber-500/15',
    text: 'text-amber-300',
    border: 'border-amber-500/30',
    label: 'Trung bình',
  },
  HIGH: {
    bg: 'bg-orange-500/15',
    text: 'text-orange-300',
    border: 'border-orange-500/30',
    label: 'Cao',
  },
  VERY_HIGH: {
    bg: 'bg-red-500/15',
    text: 'text-red-300',
    border: 'border-red-500/30',
    label: 'Rất cao',
  },
}

export const RISK_LABELS_VI: Record<string, string> = {
  VERY_LOW: 'Rất thấp',
  LOW: 'Thấp',
  MODERATE: 'Trung bình',
  HIGH: 'Cao',
  VERY_HIGH: 'Rất cao',
}

export function RiskBadge({ level, size = 'sm' }: { level: RiskLevel | string; size?: 'sm' | 'md' }) {
  const style = RISK_STYLES[level as RiskLevel] || RISK_STYLES.MODERATE
  const sizing = size === 'md' ? 'px-3 py-1 text-xs' : 'px-2 py-0.5 text-[11px]'
  return (
    <span
      className={`inline-flex items-center rounded-full border font-semibold tracking-wide ${style.bg} ${style.text} ${style.border} ${sizing}`}
    >
      {style.label}
    </span>
  )
}
