import type { LiveResponse } from '../lib/types'
import { timeAgo } from '../lib/format'

export default function SourceStrip({ data }: { data: LiveResponse }) {
  const entries = Object.entries(data.sources || {})
  return (
    <div className="flex flex-wrap items-center gap-x-1 gap-y-2 font-mono text-[11px] text-ink-3">
      <span className="mr-2 inline-flex items-center gap-1.5 rounded-[4px] bg-leaf-soft px-2 py-1 font-semibold text-leaf">
        <span className="live-dot size-1.5 rounded-full bg-leaf" /> Live · updated {timeAgo(data.fetchedAt)}
      </span>
      {entries.map(([name, r]) => (
        <span key={name} title={r.error || `${r.count} live`}
          className={`px-1.5 py-1 after:ml-2.5 after:text-line after:content-['/'] last:after:content-none ${r.ok ? '' : 'text-accent line-through decoration-accent/50'}`}>
          {name} {r.ok ? `· ${r.count}` : '· unavailable'}
        </span>
      ))}
    </div>
  )
}
