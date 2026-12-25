import { useState } from 'react'
import ApplyTrackDialog from '../components/ApplyTrackDialog'
import HomeTabs from '../components/HomeTabs'
import InternshipCard from '../components/InternshipCard'
import InternshipFilterBar from '../components/InternshipFilterBar'
import { InternshipGrid, Refreshing } from '../components/InternshipGrid'
import { ErrorBox } from '../components/States'
import { timeAgo } from '../lib/format'
import { NO_FILTERS, type Internship } from '../lib/internships'
import { useInternships } from '../lib/useInternships'

export default function Internships() {
  const [filters, setFilters] = useState(NO_FILTERS)
  const [applying, setApplying] = useState<Internship | null>(null)
  const { data, loading, error } = useInternships(filters)
  const filtered = JSON.stringify(filters) !== JSON.stringify(NO_FILTERS)
  const sources = Object.entries(data?.sources || {}).filter(([, s]) => s.count > 0)

  return (
    <div className="space-y-8">
      <HomeTabs />
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-5xl font-semibold tracking-tight sm:text-6xl">Internships</h1>
          <p className="mt-3 max-w-xl text-[15px] leading-relaxed text-ink-2">Live openings for students in India, refreshed every 6 hours. Apply Now opens the original website.</p>
        </div>
        {data && <p className="font-display text-3xl font-semibold tabular-nums">{data.count.toLocaleString('en-IN')} <span className="font-sans text-sm font-normal text-ink-2">{filtered ? `of ${data.total.toLocaleString('en-IN')} live` : 'live now'}</span></p>}
      </header>

      <InternshipFilterBar value={filters} onChange={setFilters} counts={data?.domains} />

      {data && data.total > 0 && (
        <p className="font-mono text-[11px] text-ink-3">Updated {timeAgo(data.fetchedAt)} · {sources.map(([n, s]) => `${n} ${s.count}`).join(' · ')}</p>
      )}
      {error && <ErrorBox error={`Could not reach the HackDrishti API: ${error}`} />}
      {data?.internships.length ? (
        <div className={loading ? 'opacity-60 transition-opacity' : 'transition-opacity'}>
          <InternshipGrid key={JSON.stringify(filters)} items={data.internships} className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
            {(i) => <InternshipCard key={i._id} i={i} onApply={() => setApplying(i)} />}
          </InternshipGrid>
        </div>
      ) : (
        <Refreshing filtered={filtered && !!data?.total} onClear={() => setFilters(NO_FILTERS)} />
      )}
      <p className="text-xs text-ink-3">
        Some listings come from <a className="underline hover:text-ink" href="https://gullyhire.in/" target="_blank" rel="noopener noreferrer">GullyHire</a>,{' '}
        <a className="underline hover:text-ink" href="https://github.com/iitian-vibes/India-Tech-Internships" target="_blank" rel="noopener noreferrer">India-Tech-Internships</a> (CC BY 4.0) and{' '}
        <a className="underline hover:text-ink" href="https://github.com/SimplifyJobs/Summer2026-Internships" target="_blank" rel="noopener noreferrer">Summer-2026-Internships</a>. Confirm the details on the official website.
      </p>
      {applying && <ApplyTrackDialog i={applying} onClose={() => setApplying(null)} />}
    </div>
  )
}
