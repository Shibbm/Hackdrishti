import { useMemo, useState } from 'react'
import { CalendarClock, Flame, Search, Sparkles, Users } from 'lucide-react'
import HackathonCard from '../components/HackathonCard'
import { Empty, ErrorBox, Loader } from '../components/States'
import SourceStrip from '../components/SourceStrip'
import HomeTabs from '../components/HomeTabs'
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
      <HomeTabs />
      <section className="grid gap-10 border-b-2 border-ink pb-10 pt-4 sm:pt-8 lg:grid-cols-[1.35fr_1fr] lg:items-end lg:gap-16">
        <div className="fade-up min-w-0">
          <p className="meta mb-6 flex max-w-full items-center gap-2">
            <Sparkles className="size-3.5 shrink-0 text-accent" />
            <span className="truncate">Devpost · DoraHacks · Unstop · HackerEarth · MLH · Devfolio · Meetup</span>
          </p>
          <h1 className="font-display text-[3.4rem] font-semibold leading-[0.92] tracking-[-0.03em] sm:text-8xl lg:text-[7.5rem]">
            <span className="text-gradient-animated">Hack<span className="italic text-accent">Drishti</span></span>
          </h1>
          <p className="mt-6 font-display text-2xl font-medium leading-tight text-ink sm:text-4xl">
            Never Miss a Hackathon{' '}
            <span className="scribble italic">
              Again
              <svg viewBox="0 0 200 20" preserveAspectRatio="none" aria-hidden="true">
                <path d="M3 13 C 40 5, 75 4, 110 9 S 170 15, 197 6" fill="none" stroke="currentColor" strokeWidth="4" strokeLinecap="round" />
              </svg>
            </span>
          </p>
          <p className="mt-5 max-w-lg text-[15px] leading-relaxed text-ink-2">Real listings pulled straight from the official platforms and refreshed every 6 hours. Click any card to open its official website.</p>
        </div>

        <div className="fade-up delay-2 relative min-w-0">
          <span className="stamp absolute -top-3 right-2 bg-paper">Refreshed every 6 hrs</span>
          <dl className="rounded-[10px] border-2 border-ink bg-card shadow-[6px_6px_0_0_var(--color-ink)]">
            {[
              { icon: Flame, label: 'Live Hackathons', value: stats.live },
              { icon: Users, label: 'Total Students Registered', value: stats.participants },
              { icon: CalendarClock, label: 'Upcoming Deadlines', value: stats.deadlines, hint: 'next 7 days' },
            ].map((s, i) => (
              <div key={s.label} className={`flex items-center justify-between gap-4 px-5 py-4 ${i > 0 ? 'border-t border-dashed border-line' : ''}`}>
                <dt className="flex min-w-0 items-center gap-2.5 text-sm text-ink-2">
                  <s.icon className="size-4 shrink-0 text-ink-3" />
                  <span>{s.label}{s.hint ? <span className="text-ink-3"> · {s.hint}</span> : null}</span>
                </dt>
                <dd className="font-display text-3xl font-semibold tabular-nums text-ink sm:text-4xl">
                  {s.value === null ? <span className="inline-block h-7 w-14 animate-pulse rounded bg-paper-2 align-middle" /> : s.value.toLocaleString('en-IN')}
                </dd>
              </div>
            ))}
          </dl>
        </div>
      </section>

      <section className="flex flex-col gap-3 lg:flex-row lg:items-center">
        <div className="-mx-1 flex gap-2 overflow-x-auto px-1 pb-1 [scrollbar-width:none] lg:pb-0">
          {TABS.map((t) => (
            <button key={t.id} onClick={() => setStatus(t.id)}
              className={status === t.id ? 'pill-active' : 'pill-idle'}>
              {t.id === 'ongoing' && <span className="live-dot size-1.5 rounded-full bg-leaf" />}
              {t.label}
              {data && <span className="font-mono text-[11px] opacity-70">{data.counts[t.count]}</span>}
            </button>
          ))}
        </div>
        <form className="flex flex-1 flex-wrap gap-2 sm:flex-nowrap lg:justify-end" onSubmit={(e) => { e.preventDefault(); setQuery(q) }}>
          <div className="relative min-w-0 flex-1 basis-full sm:basis-0 lg:max-w-xs">
            <Search className="absolute left-3 top-1/2 size-4 -translate-y-1/2 text-ink-3" />
            <input className="input pl-9" placeholder="Search hackathons…" value={q} onChange={(e) => setQ(e.target.value)} onBlur={() => setQuery(q)} />
          </div>
          <select className="input !w-auto flex-1 sm:flex-none" value={source} onChange={(e) => setSource(e.target.value)}>
            <option value="">All sources</option>
            {SOURCES.map((s) => <option key={s}>{s}</option>)}
          </select>
          <select className="input !w-auto flex-1 sm:flex-none" value={mode} onChange={(e) => setMode(e.target.value)}>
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
        <div className={`grid gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 ${loading ? 'opacity-60' : ''} transition-opacity`}>
          {data?.hackathons.map((h) => <HackathonCard key={h._id} h={h} />)}
        </div>
      )}
    </div>
  )
}
