import { useCallback, useEffect, useState } from 'react'
import { CheckCircle2, Download, ExternalLink, MailCheck, Search, XCircle } from 'lucide-react'
import { fmtDate } from '../lib/format'
import { internshipsApi, type InternshipApplication, type InternshipSelection } from '../lib/internships'
import { DomainBadge } from './InternshipCard'
import SelectionStatus from './SelectionStatus'
import { Empty, ErrorBox, Loader } from './States'

const HEAD = 'border-b-2 border-ink bg-paper-2 font-mono text-[11px] uppercase tracking-[0.08em] text-ink-2'

function Head({ cols }: { cols: string[] }) {
  return <thead className={HEAD}><tr>{cols.map((c) => <th key={c} className="px-4 py-3 font-semibold">{c}</th>)}</tr></thead>
}

export function InternshipApprovals() {
  const [rows, setRows] = useState<InternshipSelection[] | null>(null)
  const [busy, setBusy] = useState(false)
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null)
  const load = useCallback(() => internshipsApi.hodSelections().then(setRows).catch((e: Error) => setMsg({ ok: false, text: e.message })), [])
  useEffect(() => { load() }, [load])

  const run = async (job: () => Promise<{ ok: boolean; text: string }>) => {
    setBusy(true); setMsg(null)
    try { setMsg(await job()); await load() }
    catch (e) { setMsg({ ok: false, text: (e as Error).message }) } finally { setBusy(false) }
  }
  const decide = (ids: string[], action: 'approve' | 'reject') => run(async () => {
    const r = await internshipsApi.decide(ids, action)
    return { ok: true, text: action === 'approve' ? `${r.count} approved. They go in the Monday & Thursday 10:00 AM mail.` : `${r.count} rejected.` }
  })
  const test = () => run(async () => {
    const r = await internshipsApi.testMail()
    return r.status === 'sent' ? { ok: true, text: `Test mail sent to ${r.to?.join(', ')}.` } : { ok: false, text: r.reason || 'Skipped' }
  })

  if (!rows) return msg ? <ErrorBox error={msg.text} /> : <Loader label="Loading…" />
  const current = rows.filter((r) => r.status !== 'superseded')
  const pending = current.filter((r) => r.status === 'pending')
  const note = pending.find((r) => r.adminNote)?.adminNote
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-2">
        <p className="text-sm text-ink-2">{pending.length ? `${pending.length} waiting for your decision.` : 'Nothing waiting.'}{note ? ` Admin note: ${note}` : ''}</p>
        <div className="flex flex-wrap gap-2 sm:ml-auto">
          <button className="btn-ghost" disabled={busy || !current.some((r) => r.status === 'approved')} onClick={test}><MailCheck className="size-4" /> Send Test Mail Now</button>
          <button className="btn-success" disabled={busy || !pending.length} onClick={() => decide(pending.map((r) => r._id), 'approve')}><CheckCircle2 className="size-4" /> Approve all</button>
        </div>
      </div>
      {msg && (msg.ok ? <p className="rounded-md bg-leaf-soft p-3 text-sm text-leaf">{msg.text}</p> : <ErrorBox error={msg.text} />)}
      {current.length === 0 ? <Empty title="No internships to review" text="When the Admin sends internships they will appear here." /> : (
        <div className="glass overflow-x-auto">
          <table className="w-full min-w-[900px] text-left text-sm">
            <Head cols={['Internship', 'Domain', 'Stipend', 'Location', 'Apply by', 'Status', 'Decision']} />
            <tbody className="divide-y divide-line">
              {current.map((r) => (
                <tr key={r._id} className="align-top hover:bg-paper">
                  <td className="max-w-72 px-4 py-3"><a href={r.apply_link} target="_blank" rel="noopener noreferrer" className="font-medium text-accent hover:underline">{r.title} <ExternalLink className="inline size-3" /></a><div className="text-xs text-ink-3">{r.company} · {r.source}</div></td>
                  <td className="px-4 py-3"><DomainBadge domain={r.domain} /></td>
                  <td className="px-4 py-3">{r.stipend}<div className="text-xs text-ink-3">{r.duration}</div></td>
                  <td className="px-4 py-3">{r.work_mode}<div className="text-xs text-ink-3">{r.location}</div></td>
                  <td className="whitespace-nowrap px-4 py-3">{r.apply_by ? fmtDate(r.apply_by) : 'Until filled'}</td>
                  <td className="whitespace-nowrap px-4 py-3"><SelectionStatus s={r.status} />{r.lastSentAt && <div className="mt-1 text-xs text-ink-3">Mailed {r.sendCount}x</div>}</td>
                  <td className="px-4 py-3">
                    <div className="flex gap-2">
                      {r.status !== 'approved' && <button className="btn-success !px-3 !py-1.5 text-xs" disabled={busy} onClick={() => decide([r._id], 'approve')}><CheckCircle2 className="size-3.5" /> Approve</button>}
                      {r.status !== 'rejected' && <button className="btn-danger !px-3 !py-1.5 text-xs" disabled={busy} onClick={() => decide([r._id], 'reject')}><XCircle className="size-3.5" /> Reject</button>}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

export function InternshipTracking() {
  const [rows, setRows] = useState<InternshipApplication[] | null>(null)
  const [q, setQ] = useState('')
  const [err, setErr] = useState('')
  const load = useCallback((query = '') => internshipsApi.applications(query).then((r) => { setRows(r); setErr('') }).catch((e: Error) => setErr(e.message)), [])
  useEffect(() => { load() }, [load])

  const csv = () => {
    const head = ['Name', 'Roll No.', 'Branch', 'Section', 'Email', 'Internship', 'Company', 'Domain', 'Link', 'Date']
    const body = (rows || []).map((r) => [r.fullName, r.rollNo, r.branch, r.section, r.collegeEmail, r.internship.title, r.internship.company, r.internship.domain, r.internship.apply_link, new Date(r.createdAt).toISOString()])
    // A leading = + - @ would run as a formula in Excel, so it is quoted.
    const cell = (c: string) => `"${(/^[=+\-@]/.test(c) ? `'${c}` : c).replace(/"/g, '""')}"`
    const a = document.createElement('a')
    a.href = URL.createObjectURL(new Blob([[head, ...body].map((l) => l.map(cell).join(',')).join('\n')], { type: 'text/csv' }))
    a.download = `hackdrishti-internships-${new Date().toISOString().slice(0, 10)}.csv`
    a.click()
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-2">
        <form className="relative flex-1 sm:max-w-sm" onSubmit={(e) => { e.preventDefault(); load(q) }}>
          <Search className="absolute left-3 top-1/2 size-4 -translate-y-1/2 text-ink-3" />
          <input className="input pl-9" aria-label="Search applications" placeholder="Search name, roll no., role or company" value={q} onChange={(e) => setQ(e.target.value)} />
        </form>
        <button className="btn-ghost ml-auto" onClick={csv} disabled={!rows?.length}><Download className="size-4" /> Export CSV</button>
      </div>
      {err && <ErrorBox error={err} />}
      {!rows ? (!err && <Loader label="Loading applications…" />) : rows.length === 0 ? <Empty title="No internship applications yet" text="Students are added when they click Apply Now and save their details." /> : (
        <div className="glass overflow-x-auto">
          <table className="w-full min-w-[720px] text-left text-sm">
            <Head cols={['Name', 'Roll No.', 'Branch', 'Section', 'Internship', 'Date']} />
            <tbody className="divide-y divide-line">
              {rows.map((r) => (
                <tr key={r._id} className="hover:bg-paper">
                  <td className="px-4 py-3"><div className="font-semibold">{r.fullName}</div><div className="text-xs text-ink-3">{r.collegeEmail}</div></td>
                  <td className="px-4 py-3 font-mono text-xs">{r.rollNo}</td>
                  <td className="px-4 py-3">{r.branch}</td>
                  <td className="px-4 py-3">{r.section}</td>
                  <td className="px-4 py-3"><a href={r.internship.apply_link} target="_blank" rel="noopener noreferrer" className="font-medium text-accent hover:underline">{r.internship.title}</a><div className="text-xs text-ink-3">{r.internship.company} · {r.internship.domain}</div></td>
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
