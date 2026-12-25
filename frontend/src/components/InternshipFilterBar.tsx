import { MapPin, Search } from 'lucide-react'
import { DOMAINS, type InternshipFilters } from '../lib/internships'

const MAX_STIPEND = 50000

interface Props { value: InternshipFilters; onChange: (f: InternshipFilters) => void; counts?: Record<string, number> }

export default function InternshipFilterBar({ value: f, onChange, counts }: Props) {
  const set = (patch: Partial<InternshipFilters>) => onChange({ ...f, ...patch })
  return (
    <section aria-label="Filters" className="glass grid gap-4 p-4 sm:grid-cols-2 lg:grid-cols-[1.4fr_1.2fr_0.8fr_1.1fr_1.1fr] lg:items-end">
      <div>
        <label className="label" htmlFor="int-search">Search</label>
        <div className="relative">
          <Search className="absolute left-3 top-1/2 size-4 -translate-y-1/2 text-ink-3" />
          <input id="int-search" className="input pl-9" placeholder="Role, company or skill" value={f.search} onChange={(e) => set({ search: e.target.value })} />
        </div>
      </div>
      <div>
        <label className="label" htmlFor="int-domain">Domain</label>
        <select id="int-domain" className="input" value={f.domain} onChange={(e) => set({ domain: e.target.value })}>
          <option value="">All domains</option>
          {DOMAINS.map((d) => <option key={d} value={d}>{d}{counts ? ` (${counts[d] ?? 0})` : ''}</option>)}
        </select>
      </div>
      <div>
        <label className="label" htmlFor="int-mode">Mode</label>
        <select id="int-mode" className="input" value={f.mode} onChange={(e) => set({ mode: e.target.value })}>
          <option value="">Any mode</option><option>Remote</option><option>Hybrid</option><option>Onsite</option>
        </select>
      </div>
      <div>
        <label className="label" htmlFor="int-location">Location</label>
        <div className="relative">
          <MapPin className="absolute left-3 top-1/2 size-4 -translate-y-1/2 text-ink-3" />
          <input id="int-location" className="input pl-9" placeholder="Bengaluru, Noida" value={f.location} onChange={(e) => set({ location: e.target.value })} />
        </div>
      </div>
      <div>
        <label className="label" htmlFor="int-stipend">Stipend: {f.stipend_min ? `₹${f.stipend_min.toLocaleString('en-IN')}+ a month` : 'any'}</label>
        <input id="int-stipend" type="range" min={0} max={MAX_STIPEND} step={1000} value={f.stipend_min} onChange={(e) => set({ stipend_min: Number(e.target.value) })} className="h-10 w-full cursor-pointer accent-accent" />
      </div>
    </section>
  )
}
