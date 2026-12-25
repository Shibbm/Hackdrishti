import { useCallback, useEffect, useState } from 'react'
import { CalendarCheck2, CheckCircle2, Download, ExternalLink, MailCheck, Search, XCircle } from 'lucide-react'
import RoleGate from '../components/RoleGate'
import { InternshipApprovals, InternshipTracking } from '../components/HodInternships'
import SelectionStatus from '../components/SelectionStatus'
import { Cover } from '../components/HackathonCard'
import { SourceBadge } from '../components/Badges'
import { Empty, ErrorBox, Loader } from '../components/States'
import { api } from '../lib/api'
import type { MailLog, Registration, Selection } from '../lib/types'
import { fmtDate, timeLeft } from '../lib/format'

type Tab = 'approvals' | 'internships' | 'tracking' | 'mails'

function SelectionCard({ s, onChange, students }: { s: Selection; onChange: () => void; students: string[] }) {
  const [busy, setBusy] = useState<string | null>(null)
  const [note, setNote] = useState('')
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null)

  const run = async (kind: 'approve' | 'reject' | 'test') => {
    if (kind === 'reject' && !confirm('Reject this Top 5 list?')) return
    setBusy(kind); setMsg(null)
    try {
      if (kind === 'approve') { await api.hod.approve(s._id, note || undefined); setMsg({ ok: true, text: 'Approved. Mail will go out every Monday & Thursday at 10:00 AM.' }) }
      if (kind === 'reject') { await api.hod.reject(s._id, note || undefined); setMsg({ ok: true, text: 'Rejected.' }) }
      if (kind === 'test') {
        const r = await api.hod.testMail(s._id)
        setMsg(r.status === 'sent' ? { ok: true, text: `Test mail sent to ${r.to?.join(', ')} (${r.count} hackathons).` } : { ok: false, text: r.reason || 'Skipped' })
      }
      onChange()
    } catch (e) { setMsg({ ok: false, text: (e as Error).message }) } finally { setBusy(null) }
  }

  return (
    <div className="glass space-y-5 p-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2"><h3 className="text-xl font-semibold">Top {s.hackathons.length} from Admin</h3><SelectionStatus s={s.status} /></div>
          <p className="text-xs text-ink-3">Received {fmtDate(s.createdAt, true)}{s.approvedAt ? ` · Approved ${fmtDate(s.approvedAt, true)}` : ''}{s.lastSentAt ? ` · Last mailed ${fmtDate(s.lastSentAt, true)} (${s.sendCount}x)` : ''}</p>
          {s.adminNote && <p className="mt-1 text-sm text-ink-2">Admin note: {s.adminNote}</p>}
        </div>
        {s.status === 'approved' && (
          <span className="inline-flex items-center gap-2 rounded-md bg-leaf-soft px-3 py-2 text-sm text-leaf"><CalendarCheck2 className="size-4" /> Every {s.schedule.days.join(' & ')}, {s.schedule.time}</span>
        )}
      </div>

      <div className="space-y-3">
        {s.hackathons.map((h, i) => {
          const ended = h.deadline && new Date(h.deadline) < new Date()
          return (
            <div key={i} className={`flex flex-col gap-4 rounded-md bg-paper border border-line p-3 sm:flex-row ${ended ? 'opacity-50' : ''}`}>
              <Cover h={h} className="h-28 w-full shrink-0 rounded-lg sm:w-44" />
              <div className="min-w-0 flex-1 space-y-1.5">
                <div className="flex items-center gap-2"><span className="text-xs font-bold text-accent">#{i + 1}</span><SourceBadge source={h.source} />{ended && <span className="text-xs text-accent">Ended</span>}</div>
                <h4 className="font-bold">{h.title}</h4>
                <div className="grid gap-x-6 gap-y-1 text-sm text-ink-2 sm:grid-cols-2">
                  <div><span className="text-ink-3">Prize:</span> {h.prize || 'See website'}</div>
                  <div><span className="text-ink-3">Deadline:</span> {fmtDate(h.deadline, true)} {h.deadline && !ended && <span className="text-accent">({timeLeft(h.deadline)})</span>}</div>
                  <div><span className="text-ink-3">Starts:</span> {fmtDate(h.startDate)}</div>
                  <div><span className="text-ink-3">Mode:</span> {h.mode}{h.location && h.location !== 'Online' ? ` · ${h.location}` : ''}</div>
                  {h.organizer && <div><span className="text-ink-3">Organizer:</span> {h.organizer}</div>}
                </div>
                <a href={h.sourceUrl} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 break-all text-sm font-medium text-accent hover:text-accent-dark">{h.sourceUrl} <ExternalLink className="size-3.5 shrink-0" /></a>
              </div>
            </div>
          )
        })}
      </div>

      {msg && (msg.ok ? <p className="rounded-md bg-leaf-soft p-3 text-sm text-leaf">{msg.text}</p> : <ErrorBox error={msg.text} />)}
      <div className="flex flex-col gap-3 border-t border-line pt-4 lg:flex-row lg:items-center">
        {s.status === 'pending' && <input className="input lg:max-w-sm" placeholder="Note / reason (optional)" value={note} onChange={(e) => setNote(e.target.value)} />}
        <div className="flex flex-wrap gap-2 lg:ml-auto">
          <button className="btn-ghost" disabled={!!busy} onClick={() => run('test')} title={`Sends now to ${students.join(', ')}`}>
            <MailCheck className="size-4" /> {busy === 'test' ? 'Sending…' : 'Send Test Mail Now'}
          </button>
          {s.status === 'pending' && (<>
            <button className="btn-danger" disabled={!!busy} onClick={() => run('reject')}><XCircle className="size-4" /> Reject</button>
            <button className="btn-success" disabled={!!busy} onClick={() => run('approve')}><CheckCircle2 className="size-4" /> Approve & Schedule (Mon & Thu, 10 AM)</button>
          </>)}
        </div>
      </div>
    </div>
  )
}

function Approvals() {
  const [list, setList] = useState<Selection[] | null>(null)
  const [students, setStudents] = useState<string[]>([])
  const [err, setErr] = useState('')
  const load = useCallback(() => api.hod.selections().then(setList).catch((e: any) => setErr(e.message)), [])
  useEffect(() => { load(); api.hod.config().then((c) => setStudents(c.studentEmails)).catch(() => {}) }, [load])
  if (err) return <ErrorBox error={err} />
  if (!list) return <Loader label="Loading…" />
  const active = list.filter((s) => s.status === 'pending' || s.status === 'approved')
  const past = list.filter((s) => s.status === 'rejected' || s.status === 'superseded')
  return (
    <div className="space-y-6">
      {students.length > 0 && <p className="text-sm text-ink-2">Mail recipients: <span className="text-ink">{students.join(', ')}</span></p>}
      {active.length === 0 ? <Empty title="Nothing to review" text="When the Admin sends a Top 5 list it will appear here." /> : active.map((s) => <SelectionCard key={s._id} s={s} onChange={load} students={students} />)}
      {past.length > 0 && (
        <details className="glass p-5">
          <summary className="cursor-pointer font-semibold text-ink-2">History ({past.length})</summary>
          <ul className="mt-3 space-y-2 text-sm">
            {past.map((s) => <li key={s._id} className="flex items-center gap-3"><SelectionStatus s={s.status} /><span className="text-ink-3">{fmtDate(s.createdAt, true)}</span><span className="truncate text-ink-2">{s.hackathons.map((h) => h.title).join(' · ')}</span></li>)}
          </ul>
        </details>
      )}
    </div>
  )
}

function Tracking() {
  const [rows, setRows] = useState<Registration[] | null>(null)
  const [q, setQ] = useState('')
  const [err, setErr] = useState('')
  const load = useCallback((query = '') => api.hod.registrations({ q: query }).then(setRows).catch((e: any) => setErr(e.message)), [])
  useEffect(() => { load() }, [load])

  const csv = () => {
    if (!rows) return
    const head = ['Name', 'Roll No.', 'Branch', 'Section', 'Email', 'Hackathon', 'Source', 'Link', 'Date']
    const body = rows.map((r) => [r.fullName, r.rollNo, r.branch, r.section, r.collegeEmail, r.hackathon.title, r.hackathon.source, r.hackathon.sourceUrl, new Date(r.createdAt).toISOString()])
    const text = [head, ...body].map((l) => l.map((c) => `"${String(c).replace(/"/g, '""')}"`).join(',')).join('\n')
    const a = document.createElement('a')
    a.href = URL.createObjectURL(new Blob([text], { type: 'text/csv' }))
    a.download = `hackdrishti-registrations-${new Date().toISOString().slice(0, 10)}.csv`
    a.click()
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-2">
        <form className="relative flex-1 sm:max-w-sm" onSubmit={(e) => { e.preventDefault(); load(q) }}>
          <Search className="absolute left-3 top-1/2 size-4 -translate-y-1/2 text-ink-3" />
          <input className="input pl-9" placeholder="Search name, roll no. or hackathon" value={q} onChange={(e) => setQ(e.target.value)} />
        </form>
        <button className="btn-ghost ml-auto" onClick={csv} disabled={!rows?.length}><Download className="size-4" /> Export CSV</button>
      </div>
      {err && <ErrorBox error={err} />}
      {!rows ? <Loader label="Loading registrations…" /> : rows.length === 0 ? <Empty title="No registrations yet" text="Students register from a hackathon's detail page." /> : (
        <div className="glass overflow-x-auto">
          <table className="w-full min-w-[720px] text-left text-sm">
            <thead className="border-b-2 border-ink bg-paper-2 font-mono text-[11px] uppercase tracking-[0.08em] text-ink-2">
              <tr>{['Name', 'Roll No.', 'Branch', 'Section', 'Hackathon', 'Date'].map((h) => <th key={h} className="px-4 py-3 font-semibold">{h}</th>)}</tr>
            </thead>
            <tbody className="divide-y divide-line">
              {rows.map((r) => (
                <tr key={r._id} className="hover:bg-paper">
                  <td className="px-4 py-3"><div className="font-semibold">{r.fullName}</div><div className="text-xs text-ink-3">{r.collegeEmail}</div></td>
                  <td className="px-4 py-3 font-mono text-xs">{r.rollNo}</td>
                  <td className="px-4 py-3">{r.branch}</td>
                  <td className="px-4 py-3">{r.section}</td>
                  <td className="px-4 py-3"><a href={r.hackathon.sourceUrl} target="_blank" rel="noopener noreferrer" className="font-medium text-accent hover:underline">{r.hackathon.title}</a><div className="text-xs text-ink-3">{r.hackathon.source}</div></td>
                  <td className="whitespace-nowrap px-4 py-3 text-ink-2">{fmtDate(r.createdAt, true)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

function Mails() {
  const [logs, setLogs] = useState<MailLog[] | null>(null)
  useEffect(() => { api.hod.mailLogs().then(setLogs).catch(() => setLogs([])) }, [])
  if (!logs) return <Loader label="Loading…" />
  if (!logs.length) return <Empty title="No mails yet" />
  return (
    <div className="glass divide-y divide-line">
      {logs.map((l) => (
        <div key={l._id} className="flex flex-wrap items-center gap-3 px-4 py-3 text-sm">
          <span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${l.status === 'sent' ? 'bg-leaf-soft text-leaf' : l.status === 'failed' ? 'bg-accent-soft text-accent' : 'bg-paper-2 text-ink-2'}`}>{l.status}</span>
          <span className="text-xs uppercase text-ink-3">{l.type}</span>
          <span className="flex-1 truncate">{l.subject}</span>
          <span className="text-xs text-ink-3">{l.to.join(', ')}</span>
          <span className="text-xs text-ink-3">{fmtDate(l.createdAt, true)}</span>
          {l.error && <span className="w-full text-xs text-accent">{l.error}</span>}
        </div>
      ))}
    </div>
  )
}

function HodPanel() {
  const [tab, setTab] = useState<Tab>('approvals')
  const TABS: [Tab, string][] = [['approvals', 'Top 5 Approvals'], ['internships', 'Internships'], ['tracking', 'Student Tracking'], ['mails', 'Mail Log']]
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-4xl font-semibold tracking-tight">HOD Panel</h1>
        <p className="text-sm text-ink-2">Review the Admin's Top 5, schedule the student mail, and track who took which hackathon.</p>
      </div>
      <div className="flex w-fit max-w-full gap-1 overflow-x-auto overflow-y-hidden border-b-2 border-ink">
        {TABS.map(([id, label]) => (
          <button key={id} onClick={() => setTab(id)} className={`-mb-[2px] whitespace-nowrap rounded-t-md border-2 px-4 py-2 text-sm font-semibold transition ${tab === id ? 'border-ink border-b-paper bg-paper text-ink' : 'border-transparent text-ink-3 hover:text-ink'}`}>{label}</button>
        ))}
      </div>
      {tab === 'approvals' && <Approvals />}
      {tab === 'internships' && <InternshipApprovals />}
      {tab === 'tracking' && (
        <div className="space-y-10">
          <section className="space-y-4"><h2 className="text-2xl font-semibold">Hackathons</h2><Tracking /></section>
          <section className="space-y-4"><h2 className="text-2xl font-semibold">Internships</h2><InternshipTracking /></section>
        </div>
      )}
      {tab === 'mails' && <Mails />}
    </div>
  )
}

export default function Hod() {
  return <RoleGate role="hod"><HodPanel /></RoleGate>
}
