import { Hourglass } from 'lucide-react'
import type { Hackathon } from '../lib/types'
import { SOURCE_COLORS } from '../lib/format'

export function SourceBadge({ source }: { source: string }) {
  return (
    <span className="inline-flex items-center gap-1.5 rounded-[4px] border border-ink/15 bg-card px-2 py-0.5 font-mono text-[10.5px] font-medium uppercase tracking-[0.06em] text-ink-2">
      <span className={`size-2 rounded-full ${SOURCE_COLORS[source] || 'bg-ink-3'}`} />
      {source}
    </span>
  )
}

export function StatusBadge({ h }: { h: Pick<Hackathon, 'status' | 'endingSoon'> }) {
  if (h.endingSoon)
    return (
      <span className="inline-flex items-center gap-1.5 rounded-[4px] bg-mustard-soft px-2 py-0.5 font-mono text-[10.5px] font-semibold uppercase tracking-[0.06em] text-mustard">
        <span className="size-1.5 rounded-full bg-mustard" /> Ending Soon
      </span>
    )
  if (h.status === 'ongoing')
    return (
      <span className="inline-flex items-center gap-1.5 rounded-[4px] bg-leaf-soft px-2 py-0.5 font-mono text-[10.5px] font-semibold uppercase tracking-[0.06em] text-leaf">
        <span className="live-dot size-1.5 rounded-full bg-leaf" /> Ongoing
      </span>
    )
  return (
    <span className="inline-flex items-center gap-1.5 rounded-[4px] bg-paper-2 px-2 py-0.5 font-mono text-[10.5px] font-semibold uppercase tracking-[0.06em] text-ink-2">
      Upcoming
    </span>
  )
}

// Countdown badge for a hackathon's own deadline: "2 days left", "5 hours left".
// Red when 3 days or less remain, mustard up to 7 days, plain after that.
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
      ? 'bg-accent text-white border-accent'
      : days <= 7
        ? 'bg-mustard-soft text-mustard border-mustard/40'
        : 'bg-card text-ink border-ink/20'
  return (
    <span className={`inline-flex items-center gap-1 rounded-[4px] border px-2 py-0.5 font-mono text-[11px] font-semibold ${tone} ${className}`}>
      <Hourglass className="size-3" strokeWidth={2.5} aria-hidden="true" /> {text}
    </span>
  )
}
