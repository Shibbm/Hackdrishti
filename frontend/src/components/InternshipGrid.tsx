import { useState, type ReactNode } from 'react'
import { RefreshCw } from 'lucide-react'
import type { Internship } from '../lib/internships'

const PAGE = 24

// Used instead of a "nothing found" message. The list really is asked for again while this shows.
export function Refreshing({ filtered, onClear }: { filtered: boolean; onClear: () => void }) {
  return (
    <div role="status" className="grid place-items-center rounded-[10px] border-2 border-dashed border-line px-6 py-20 text-center">
      <RefreshCw className="size-9 animate-spin text-accent [animation-duration:2s]" />
      <h3 className="mt-4 text-2xl font-semibold text-ink">Refreshing...</h3>
      <p className="mt-2 max-w-md text-sm text-ink-2">
        {filtered ? 'Nothing matches these filters yet. This page keeps checking.' : 'Collecting live internships from the official sources. This can take a minute.'}
      </p>
      {filtered && <button className="btn-ghost mt-4" onClick={onClear}>Clear filters</button>}
    </div>
  )
}

export function InternshipGrid({ items, className, children }: { items: Internship[]; className: string; children: (i: Internship) => ReactNode }) {
  const [shown, setShown] = useState(PAGE)
  return (
    <div className="space-y-6">
      <div className={className}>{items.slice(0, shown).map(children)}</div>
      {items.length > shown && (
        <div className="text-center"><button className="btn-ghost" onClick={() => setShown(shown + PAGE)}>Show more ({items.length - shown} left)</button></div>
      )}
    </div>
  )
}
