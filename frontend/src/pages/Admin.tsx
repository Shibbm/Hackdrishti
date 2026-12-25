import { useCallback, useEffect, useState } from 'react'
import { RefreshCw, Send, X } from 'lucide-react'
import RoleGate from '../components/RoleGate'
import AdminInternships from '../components/AdminInternships'
import PanelTabs from '../components/PanelTabs'
import HackathonCard from '../components/HackathonCard'
import SourceStrip from '../components/SourceStrip'
import SelectionStatus from '../components/SelectionStatus'
import { Empty, ErrorBox, Loader } from '../components/States'
import { useLive } from '../lib/useLive'
import { api } from '../lib/api'
import type { Hackathon, Selection } from '../lib/types'
import { fmtDate } from '../lib/format'

const MAX = 5

function AdminPanel() {
  const [filter, setFilter] = useState('')
  const { data, loading, error, reload } = useLive({ status: filter })
  const [picked, setPicked] = useState<Hackathon[]>([])
  const [note, setNote] = useState('')
  const [busy, setBusy] = useState(false)
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null)
  const [history, setHistory] = useState<Selection[]>([])

  const loadHistory = useCallback(() => api.admin.selections().then(setHistory).catch(() => {}), [])
  useEffect(() => { loadHistory() }, [loadHistory])

  const toggle = (h: Hackathon) =>
    setPicked((p) => (p.some((x) => x._id === h._id) ? p.filter((x) => x._id !== h._id) : p.length < MAX ? [...p, h] : p))

  const send = async () => {
    setBusy(true); setMsg(null)
    try {
      await api.admin.send(picked.map((p) => p._id), note || undefined)
      setMsg({ ok: true, text: `Top ${picked.length} sent to HOD for approval.` })
      setPicked([]); setNote(''); loadHistory()
    } catch (e) { setMsg({ ok: false, text: (e as Error).message }) } finally { setBusy(false) }
  }

  const refresh = async () => {
    setBusy(true); setMsg(null)
    try { const r = await api.refresh(); setMsg({ ok: true, text: `Re-scraped all sources: ${r.total} live hackathons.` }); reload() }
    catch (e) { setMsg({ ok: false, text: (e as Error).message }) } finally { setBusy(false) }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-[1fr_340px]">
      <div className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-4xl font-semibold tracking-tight">Admin · Pick Top {MAX}</h1>
            <p className="text-sm text-ink-2">Select up to {MAX} live hackathons and send them to the HOD.</p>
          </div>
          <div className="flex gap-2">
            <select className="input !w-auto" value={filter} onChange={(e) => setFilter(e.target.value)}>
              <option value="">All live</option><option value="ongoing">Ongoing</option><option value="upcoming">Upcoming</option><option value="endingSoon">Ending soon</option>
            </select>
            <button className="btn-ghost" onClick={refresh} disabled={busy}><RefreshCw className={`size-4 ${busy ? 'animate-spin' : ''}`} /> Re-scrape</button>
          </div>
        </div>
        {data && <SourceStrip data={data} />}
        {error && <ErrorBox error={error} />}
        {loading && !data ? <Loader /> : data && !data.hackathons.length ? <Empty /> : (
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {data?.hackathons.map((h) => {
              const sel = picked.some((p) => p._id === h._id)
              return <HackathonCard key={h._id} h={h} selectable selected={sel} disabled={!sel && picked.length >= MAX} onToggle={() => toggle(h)} />
            })}
          </div>
        )}
      </div>

      <aside className="space-y-4 lg:sticky lg:top-20 lg:h-fit">
        <div className="glass space-y-4 !border-ink p-5 shadow-[5px_5px_0_0_var(--color-ink)]">
          <div className="flex items-center justify-between">
            <h2 className="text-xl font-semibold">Your Top {MAX}</h2>
            <span className="text-sm text-ink-2">{picked.length}/{MAX}</span>
          </div>
          {picked.length === 0 ? <p className="text-sm text-ink-3">Click cards to select.</p> : (
            <ol className="space-y-2">
              {picked.map((h, i) => (
                <li key={h._id} className="flex items-start gap-2 rounded-md bg-paper border border-line p-2.5 text-sm">
                  <span className="grid size-6 shrink-0 place-items-center rounded-[4px] bg-ink font-mono text-[11px] font-semibold text-paper">{i + 1}</span>
                  <div className="min-w-0 flex-1"><div className="truncate font-semibold">{h.title}</div><div className="text-xs text-ink-3">{h.source} · {fmtDate(h.deadline)}</div></div>
                  <button onClick={() => toggle(h)} className="text-ink-3 hover:text-ink"><X className="size-4" /></button>
                </li>
              ))}
            </ol>
          )}
          <textarea className="input min-h-20" placeholder="Note for HOD (optional)" value={note} onChange={(e) => setNote(e.target.value)} />
          {msg && (msg.ok ? <p className="rounded-md bg-leaf-soft p-3 text-sm text-leaf">{msg.text}</p> : <ErrorBox error={msg.text} />)}
          <button className="btn-primary w-full" disabled={busy || picked.length === 0} onClick={send}><Send className="size-4" /> Send to HOD</button>
        </div>

        <div className="glass p-5">
          <h2 className="mb-3 text-xl font-semibold">Sent lists</h2>
          {history.length === 0 ? <p className="text-sm text-ink-3">Nothing sent yet.</p> : (
            <ul className="space-y-3">
              {history.slice(0, 8).map((s) => (
                <li key={s._id} className="text-sm">
                  <div className="flex items-center justify-between gap-2"><span className="text-ink-2">{fmtDate(s.createdAt, true)}</span><SelectionStatus s={s.status} /></div>
                  <div className="mt-1 truncate text-xs text-ink-3">{s.hackathons.map((h) => h.title).join(' · ')}</div>
                  {s.hodNote && <div className="mt-1 text-xs text-ink-2">HOD: {s.hodNote}</div>}
                </li>
              ))}
            </ul>
          )}
        </div>
      </aside>
    </div>
  )
}

function AdminTabs() {
  const [tab, setTab] = useState<'hackathons' | 'internships'>('hackathons')
  return (
    <div className="space-y-6">
      <PanelTabs tabs={[['hackathons', 'Hackathons'], ['internships', 'Internships']]} value={tab} onChange={setTab} />
      {tab === 'hackathons' ? <AdminPanel /> : <AdminInternships />}
    </div>
  )
}

export default function Admin() {
  return <RoleGate role="admin"><AdminTabs /></RoleGate>
}
