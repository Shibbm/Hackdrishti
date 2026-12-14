import type { Hackathon } from '../lib/types'
import { SOURCE_COLORS } from '../lib/format'

export function SourceBadge({ source }: { source: string }) {
  return (
    <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ring-1 backdrop-blur-md ${SOURCE_COLORS[source] || 'bg-white/10 text-slate-300 ring-white/20'}`}>
      {source}
    </span>
  )
}

export function StatusBadge({ h }: { h: Pick<Hackathon, 'status' | 'endingSoon'> }) {
  if (h.endingSoon)
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-500/15 backdrop-blur-md px-2.5 py-0.5 text-[11px] font-semibold text-amber-300 ring-1 ring-amber-400/30">
        <span className="size-1.5 animate-pulse rounded-full bg-amber-400" /> Ending Soon
      </span>
    )
  if (h.status === 'ongoing')
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-500/15 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-300 ring-1 ring-emerald-400/30 backdrop-blur-md">
        <span className="live-dot size-2 rounded-full bg-emerald-400" /> Ongoing
      </span>
    )
  return (
    <span className="inline-flex items-center gap-1.5 rounded-full bg-violet-500/15 backdrop-blur-md px-2.5 py-0.5 text-[11px] font-semibold text-violet-300 ring-1 ring-violet-400/30">
      Upcoming
    </span>
  )
}

// Countdown badge for a hackathon's own deadline: "2 days left", "5 hours left".
// Red when 3 days or less remain, orange up to 7 days, soft violet after that.
export function DeadlineBadge({ deadline, className = '' }: { deadline?: string | null; className?: string }) {
  if (!deadline) return null
  const t = new Date(deadline).getTime()
  if (Number.isNaN(t)) return null
  const ms = t - Date.now()
  if (ms <= 0) return null
  const days = Math.floor(ms / 86400000)
  const hours = Math.max(1, Math.floor(ms / 3600000))
  const text = days >= 1 ? `${days} day${days === 1 ? '' : 's'} left` : `${hours} hour${hours === 1 ? '' : 's'} left`
  const tone =
    days <= 3
      ? 'bg-gradient-to-r from-rose-600 to-red-500 text-white shadow-lg shadow-rose-600/40'
      : days <= 7
        ? 'bg-gradient-to-r from-orange-500 to-amber-500 text-white shadow-lg shadow-orange-500/30'
        : 'bg-white/10 text-violet-100 ring-1 ring-white/15 backdrop-blur-md'
  return (
    <span className={`inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-[11px] font-bold ${tone} ${className}`}>
      <span aria-hidden="true">⏳</span> {text}
    </span>
  )
}
