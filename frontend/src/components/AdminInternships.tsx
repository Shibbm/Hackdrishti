import { useCallback, useEffect, useState } from 'react'
import { RefreshCw, Send, X } from 'lucide-react'
import { fmtDate } from '../lib/format'
import { internshipsApi, NO_FILTERS, type Internship, type InternshipSelection } from '../lib/internships'
import { useInternships } from '../lib/useInternships'
import InternshipCard from './InternshipCard'
import InternshipFilterBar from './InternshipFilterBar'
import { InternshipGrid, Refreshing } from './InternshipGrid'
import SelectionStatus from './SelectionStatus'
import { ErrorBox } from './States'

const MAX = 5

export default function AdminInternships() {
  const [filters, setFilters] = useState(NO_FILTERS)
  const { data, error, reload } = useInternships(filters)
  const [picked, setPicked] = useState<Internship[]>([])
  const [note, setNote] = useState('')
  const [busy, setBusy] = useState(false)
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null)
  const [history, setHistory] = useState<InternshipSelection[]>([])
  const loadHistory = useCallback(() => internshipsApi.adminSelections().then(setHistory).catch((e: Error) => setMsg({ ok: false, text: e.message })), [])
  useEffect(() => { loadHistory() }, [loadHistory])

  const toggle = (i: Internship) =>
    setPicked((p) => (p.some((x) => x._id === i._id) ? p.filter((x) => x._id !== i._id) : p.length < MAX ? [...p, i] : p))

  const run = async (job: () => Promise<string>) => {
    setBusy(true); setMsg(null)
    try { setMsg({ ok: true, text: await job() }) }
    catch (e) { setMsg({ ok: false, text: (e as Error).message }) } finally { setBusy(false) }
  }
  const send = () => run(async () => {
    const r = await internshipsApi.select(picked.map((p) => p._id), note || undefined)
    setPicked([]); setNote(''); loadHistory()
    return `${r.count} internships sent to HOD for approval.`
  })
  const refresh = () => run(async () => { const r = await internshipsApi.refresh(); reload(); return r.message })

  return (
    <div className="grid gap-6 lg:grid-cols-[1fr_340px]">
      <div className="min-w-0 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-4xl font-semibold tracking-tight">Admin · Pick {MAX} Internships</h1>
            <p className="text-sm text-ink-2">Select up to {MAX} live internships and send them to the HOD.</p>
          </div>
          <button className="btn-ghost" onClick={refresh} disabled={busy}><RefreshCw className={`size-4 ${busy ? 'animate-spin' : ''}`} /> Refresh sources</button>
        </div>
        <InternshipFilterBar value={filters} onChange={setFilters} counts={data?.domains} />
        {data && (
          <p className="font-mono text-[11px] text-ink-3">
            {Object.entries(data.sources).map(([n, s]) => `${n} ${s.ok ? s.count : 'unavailable'}`).join(' · ')}
          </p>
        )}
        {error && <ErrorBox error={error} />}
        {data?.internships.length ? (
          <InternshipGrid key={JSON.stringify(filters)} items={data.internships} className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {(i) => {
              const sel = picked.some((p) => p._id === i._id)
              return <InternshipCard key={i._id} i={i} selectable selected={sel} disabled={!sel && picked.length >= MAX} onToggle={() => toggle(i)} />
            }}
          </InternshipGrid>
        ) : <Refreshing filtered={!!data?.total} onClear={() => setFilters(NO_FILTERS)} />}
      </div>

      <aside className="space-y-4 lg:sticky lg:top-20 lg:h-fit">
        <div className="glass space-y-4 !border-ink p-5 shadow-[5px_5px_0_0_var(--color-ink)]">
          <div className="flex items-center justify-between"><h2 className="text-xl font-semibold">Your Top {MAX}</h2><span className="text-sm text-ink-2">{picked.length}/{MAX}</span></div>
          {picked.length === 0 ? <p className="text-sm text-ink-3">Click cards to select.</p> : (
            <ol className="space-y-2">
              {picked.map((i, n) => (
                <li key={i._id} className="flex items-start gap-2 rounded-md border border-line bg-paper p-2.5 text-sm">
                  <span className="grid size-6 shrink-0 place-items-center rounded-[4px] bg-ink font-mono text-[11px] font-semibold text-paper">{n + 1}</span>
                  <div className="min-w-0 flex-1"><div className="truncate font-semibold">{i.title}</div><div className="truncate text-xs text-ink-3">{i.company} · {i.stipend}</div></div>
                  <button aria-label={`Remove ${i.title}`} onClick={() => toggle(i)} className="text-ink-3 hover:text-ink"><X className="size-4" /></button>
                </li>
              ))}
            </ol>
          )}
          <textarea className="input min-h-20" aria-label="Note for HOD" placeholder="Note for HOD (optional)" value={note} onChange={(e) => setNote(e.target.value)} />
          {msg && (msg.ok ? <p className="rounded-md bg-leaf-soft p-3 text-sm text-leaf">{msg.text}</p> : <ErrorBox error={msg.text} />)}
          <button className="btn-primary w-full" disabled={busy || picked.length === 0} onClick={send}><Send className="size-4" /> Send to HOD</button>
        </div>
        <div className="glass p-5">
          <h2 className="mb-3 text-xl font-semibold">Sent internships</h2>
          {history.length === 0 ? <p className="text-sm text-ink-3">Nothing sent yet.</p> : (
            <ul className="space-y-3">
              {history.slice(0, 10).map((s) => (
                <li key={s._id} className="text-sm">
                  <div className="flex items-center justify-between gap-2"><span className="text-ink-2">{fmtDate(s.createdAt)}</span><SelectionStatus s={s.status} /></div>
                  <div className="mt-1 truncate text-xs text-ink-3">{s.title} · {s.company}</div>
                </li>
              ))}
            </ul>
          )}
        </div>
      </aside>
    </div>
  )
}
