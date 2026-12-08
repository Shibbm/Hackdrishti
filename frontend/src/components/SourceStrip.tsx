import type { LiveResponse } from '../lib/types'
import { timeAgo } from '../lib/format'

export default function SourceStrip({ data }: { data: LiveResponse }) {
  const entries = Object.entries(data.sources || {})
  return (
    <div className="flex flex-wrap items-center gap-2 text-xs text-slate-400">
      <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-500/10 px-2.5 py-1 font-medium text-emerald-300">
        <span className="size-1.5 animate-pulse rounded-full bg-emerald-400" /> Live · updated {timeAgo(data.fetchedAt)}
      </span>
      {entries.map(([name, r]) => (
        <span key={name} title={r.error || `${r.count} live`}
          className={`rounded-full px-2.5 py-1 ring-1 ${r.ok ? 'ring-white/10' : 'text-rose-300 ring-rose-400/30'}`}>
          {name} {r.ok ? `· ${r.count}` : '· unavailable'}
        </span>
      ))}
    </div>
  )
}
