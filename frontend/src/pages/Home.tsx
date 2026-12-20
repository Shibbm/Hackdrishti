import { useMemo, useState } from 'react'
import { CalendarClock, Flame, Search, Sparkles, Users } from 'lucide-react'
import HackathonCard from '../components/HackathonCard'
import { Empty, ErrorBox, Loader } from '../components/States'
import SourceStrip from '../components/SourceStrip'
import { useLive } from '../lib/useLive'
import { getLiveSnapshot } from '../lib/api'

const TABS = [
  { id: '', label: 'All Live', count: 'all' },
  { id: 'ongoing', label: 'Ongoing', count: 'ongoing' },
  { id: 'upcoming', label: 'Upcoming', count: 'upcoming' },
  { id: 'endingSoon', label: 'Ending Soon', count: 'endingSoon' },
] as const
const SOURCES = ['Devpost', 'DoraHacks', 'Unstop', 'HackerEarth', 'MLH', 'Devfolio', 'Meetup', 'Official Site']

export default function Home() {
  const [status, setStatus] = useState('')
  const [source, setSource] = useState('')
  const [mode, setMode] = useState('')
  const [q, setQ] = useState('')
  const [query, setQuery] = useState('')
  const params = useMemo(() => ({ status, source, mode, q: query }), [status, source, mode, query])
  const { data, loading, error } = useLive(params)

  // Hero stats, from the full (unfiltered) live list of the last load.
  const stats = useMemo(() => {
    const all = data ? getLiveSnapshot() : []
    const now = Date.now()
    const week = now + 7 * 86400000
    const participants = all.reduce((sum, h) => sum + (typeof h.participants === 'number' ? h.participants : 0), 0)
    const deadlines = all.filter((h) => {
      const t = h.deadline ? new Date(h.deadline).getTime() : NaN
      return !Number.isNaN(t) && t > now && t <= week
    }).length
    return { live: data ? data.counts.all : null, participants: data ? participants : null, deadlines: data ? deadlines : null }
  }, [data])

  return (
    <div className="space-y-10">
      <section className="relative pt-8 text-center sm:pt-14">
        <p className="fade-up mx-auto mb-6 inline-flex max-w-full items-center gap-2 rounded-full border border-violet-400/30 bg-violet-500/10 px-4 py-1.5 text-[11px] font-semibold text-violet-200 backdrop-blur sm:text-xs">
          <Sparkles className="size-3.5 shrink-0 text-fuchsia-300" />
          <span className="truncate">Devpost · DoraHacks · Unstop · HackerEarth · MLH · Devfolio · Meetup</span>
        </p>
        <h1 className="fade-up delay-1 font-display text-5xl font-black leading-[1.05] tracking-tight sm:text-7xl lg:text-8xl">
          <span className="text-gradient-animated">HackDrishti</span>
        </h1>
        <p className="fade-up delay-2 mt-4 font-display text-xl font-bold text-white sm:text-3xl">Never Miss a Hackathon Again</p>
        <p className="fade-up delay-2 mx-auto mt-3 max-w-xl text-sm text-slate-400 sm:text-base">Real listings pulled straight from the official platforms and refreshed every 6 hours. Click any card to open its official website.</p>

        <div className="fade-up delay-3 mx-auto mt-10 grid max-w-4xl grid-cols-1 gap-3 sm:grid-cols-3 sm:gap-4">
          {[
            { icon: Flame, label: 'Live Hackathons', value: stats.live, tone: 'from-violet-500 to-fuchsia-500', glow: 'shadow-fuchsia-500/30' },
            { icon: Users, label: 'Total Students Registered', value: stats.participants, tone: 'from-blue-500 to-indigo-500', glow: 'shadow-blue-500/30' },
            { icon: CalendarClock, label: 'Upcoming Deadlines', value: stats.deadlines, tone: 'from-orange-500 to-rose-500', glow: 'shadow-rose-500/30', hint: 'next 7 days' },
          ].map((s) => (
            <div key={s.label} className="glass-card flex items-center gap-4 p-4 text-left sm:p-5">
              <span className={`grid size-12 shrink-0 place-items-center rounded-2xl bg-gradient-to-br ${s.tone} shadow-lg ${s.glow}`}>
                <s.icon className="size-6 text-white" />
              </span>
              <div className="min-w-0">
                <div className="font-display text-2xl font-extrabold text-white sm:text-3xl">
                  {s.value === null ? <span className="inline-block h-7 w-14 animate-pulse rounded-lg bg-white/10 align-middle" /> : s.value.toLocaleString('en-IN')}
                </div>
                <div className="text-xs font-medium leading-snug text-slate-400">{s.label}{s.hint ? ` · ${s.hint}` : ''}</div>
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="glass flex flex-col gap-3 p-3 sm:p-4 lg:flex-row lg:items-center">
        <div className="-mx-1 flex gap-2 overflow-x-auto px-1 pb-1 [scrollbar-width:none] lg:pb-0">
          {TABS.map((t) => (
            <button key={t.id} onClick={() => setStatus(t.id)}
              className={status === t.id ? 'pill-active' : 'pill-idle'}>
              {t.id === 'ongoing' && <span className="live-dot size-2 rounded-full bg-emerald-400" />}
              {t.label}
              {data && <span className="rounded-full bg-black/25 px-2 py-0.5 text-xs">{data.counts[t.count]}</span>}
            </button>
          ))}
        </div>
        <form className="flex flex-1 flex-wrap gap-2 sm:flex-nowrap lg:justify-end" onSubmit={(e) => { e.preventDefault(); setQuery(q) }}>
          <div className="relative min-w-0 flex-1 basis-full sm:basis-0 lg:max-w-xs">
            <Search className="absolute left-3 top-1/2 size-4 -translate-y-1/2 text-slate-500" />
            <input className="input !rounded-full pl-9" placeholder="Search hackathons…" value={q} onChange={(e) => setQ(e.target.value)} onBlur={() => setQuery(q)} />
          </div>
          <select className="input !w-auto flex-1 !rounded-full sm:flex-none" value={source} onChange={(e) => setSource(e.target.value)}>
            <option value="">All sources</option>
            {SOURCES.map((s) => <option key={s}>{s}</option>)}
          </select>
          <select className="input !w-auto flex-1 !rounded-full sm:flex-none" value={mode} onChange={(e) => setMode(e.target.value)}>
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
        <div className={`grid gap-6 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 ${loading ? 'opacity-60' : ''} transition-opacity`}>
          {data?.hackathons.map((h) => <HackathonCard key={h._id} h={h} />)}
        </div>
      )}
    </div>
  )
}
