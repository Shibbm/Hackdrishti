import type { Hackathon } from '../lib/types'
import { SOURCE_COLORS } from '../lib/format'

export function SourceBadge({ source }: { source: string }) {
  return (
    <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ring-1 ${SOURCE_COLORS[source] || 'bg-white/10 text-slate-300 ring-white/20'}`}>
      {source}
    </span>
  )
}

export function StatusBadge({ h }: { h: Pick<Hackathon, 'status' | 'endingSoon'> }) {
  if (h.endingSoon)
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-500/15 px-2.5 py-0.5 text-[11px] font-semibold text-amber-300 ring-1 ring-amber-400/30">
        <span className="size-1.5 animate-pulse rounded-full bg-amber-400" /> Ending Soon
      </span>
    )
  if (h.status === 'ongoing')
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-500/15 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-300 ring-1 ring-emerald-400/30">
        <span className="size-1.5 animate-pulse rounded-full bg-emerald-400" /> Ongoing
      </span>
    )
  return (
    <span className="inline-flex items-center gap-1.5 rounded-full bg-violet-500/15 px-2.5 py-0.5 text-[11px] font-semibold text-violet-300 ring-1 ring-violet-400/30">
      Upcoming
    </span>
  )
}
