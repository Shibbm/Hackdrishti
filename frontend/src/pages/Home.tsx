import { useMemo, useState } from 'react'
import { Search } from 'lucide-react'
import HackathonCard from '../components/HackathonCard'
import { Empty, ErrorBox, Loader } from '../components/States'
import SourceStrip from '../components/SourceStrip'
import { useLive } from '../lib/useLive'

const TABS = [
  { id: '', label: 'All Live', count: 'all' },
  { id: 'ongoing', label: 'Ongoing', count: 'ongoing' },
  { id: 'upcoming', label: 'Upcoming', count: 'upcoming' },
  { id: 'endingSoon', label: 'Ending Soon', count: 'endingSoon' },
] as const
const SOURCES = ['Devpost', 'DoraHacks', 'Unstop', 'HackerEarth', 'MLH', 'Devfolio']

export default function Home() {
  const [status, setStatus] = useState('')
  const [source, setSource] = useState('')
  const [mode, setMode] = useState('')
  const [q, setQ] = useState('')
  const [query, setQuery] = useState('')
  const params = useMemo(() => ({ status, source, mode, q: query }), [status, source, mode, query])
  const { data, loading, error } = useLive(params)

  return (
    <div className="space-y-8">
      <section className="pt-6 text-center">
        <p className="mx-auto mb-4 w-fit rounded-full border border-indigo-400/30 bg-indigo-500/10 px-3 py-1 text-xs font-semibold text-indigo-300">
          Devpost · DoraHacks · Unstop · HackerEarth · MLH · Devfolio
        </p>
        <h1 className="text-4xl font-black tracking-tight sm:text-6xl">
          Every <span className="bg-gradient-to-r from-indigo-400 via-violet-400 to-fuchsia-400 bg-clip-text text-transparent">live hackathon</span>,<br className="hidden sm:block" /> one view.
        </h1>
        <p className="mx-auto mt-4 max-w-xl text-slate-400">Real listings pulled straight from the official platforms and refreshed every 6 hours. Click any card to open its official website.</p>
      </section>

      <section className="glass flex flex-col gap-3 p-3 lg:flex-row lg:items-center">
        <div className="flex flex-wrap gap-1">
          {TABS.map((t) => (
            <button key={t.id} onClick={() => setStatus(t.id)}
              className={`rounded-xl px-4 py-2 text-sm font-semibold transition ${status === t.id ? 'bg-gradient-to-r from-indigo-500 to-violet-500 text-white shadow-lg shadow-indigo-500/20' : 'text-slate-400 hover:bg-white/5 hover:text-white'}`}>
              {t.label}
              {data && <span className="ml-2 rounded-md bg-black/20 px-1.5 py-0.5 text-xs">{data.counts[t.count]}</span>}
            </button>
          ))}
        </div>
        <form className="flex flex-1 gap-2 lg:justify-end" onSubmit={(e) => { e.preventDefault(); setQuery(q) }}>
          <div className="relative flex-1 lg:max-w-xs">
            <Search className="absolute left-3 top-1/2 size-4 -translate-y-1/2 text-slate-500" />
            <input className="input pl-9" placeholder="Search hackathons…" value={q} onChange={(e) => setQ(e.target.value)} onBlur={() => setQuery(q)} />
          </div>
          <select className="input !w-auto" value={source} onChange={(e) => setSource(e.target.value)}>
            <option value="">All sources</option>
            {SOURCES.map((s) => <option key={s}>{s}</option>)}
          </select>
          <select className="input !w-auto" value={mode} onChange={(e) => setMode(e.target.value)}>
            <option value="">Any mode</option>
            <option>Online</option><option>Offline</option><option>Hybrid</option>
          </select>
        </form>
      </section>

      {data && <SourceStrip data={data} />}
      {error && <ErrorBox error={`Could not reach the HackDrishti API: ${error}`} />}
      {loading && !data ? (
        <Loader />
      ) : data && data.hackathons.length === 0 ? (
        <Empty text="None of the live sources currently list a hackathon matching this filter. Data refreshes every 6 hours." />
      ) : (
        <div className={`grid gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 ${loading ? 'opacity-60' : ''}`}>
          {data?.hackathons.map((h) => <HackathonCard key={h._id} h={h} />)}
        </div>
      )}
    </div>
  )
}
