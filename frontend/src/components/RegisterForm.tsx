import { useState } from 'react'
import { CheckCircle2, ExternalLink } from 'lucide-react'
import { api } from '../lib/api'
import { ErrorBox } from './States'
import { GOOGLE_FORM_NOTE, GOOGLE_FORM_URL } from '../lib/googleForm'
import type { Registration } from '../lib/types'

const EMPTY = { fullName: '', rollNo: '', branch: '', section: '', collegeEmail: '' }
const BRANCHES = ['CSE', 'CSE (AI&ML)', 'CSE (DS)', 'CS', 'IT', 'CSIT', 'ECE', 'EN', 'ME', 'CE', 'MCA']

export default function RegisterForm({ hackathonId, title, onRegistered }: { hackathonId: string; title: string; onRegistered?: (reg: Registration) => void }) {
  const [f, setF] = useState(EMPTY)
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')
  const [done, setDone] = useState(false)
  const set = (k: keyof typeof EMPTY) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => setF({ ...f, [k]: e.target.value })

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setBusy(true); setErr('')
    try {
      const reg = await api.register({ ...f, hackathonId })
      onRegistered?.(reg)
      setDone(true); setF(EMPTY)
    } catch (e) { setErr((e as Error).message) } finally { setBusy(false) }
  }

  if (done)
    return (
      <div className="glass fade-up relative flex flex-col items-center gap-3 overflow-hidden p-8 text-center lg:sticky lg:top-24">
        <div className="pointer-events-none absolute -top-20 left-1/2 size-48 -translate-x-1/2 rounded-full bg-emerald-500/25 blur-3xl" />
        <span className="grid size-16 place-items-center rounded-full bg-emerald-500/15 ring-1 ring-emerald-400/40"><CheckCircle2 className="size-9 text-emerald-400" /></span>
        <h3 className="text-lg font-bold">You're registered for tracking!</h3>
        <p className="text-sm text-slate-400">Your HOD can now see that you took <b className="text-slate-200">{title}</b>. Don't forget to also register on the official website.</p>
        {GOOGLE_FORM_URL && (
          <a href={GOOGLE_FORM_URL} target="_blank" rel="noopener noreferrer" className="btn-success mt-2">
            Fill Google Form (Compulsory) <ExternalLink className="size-4" />
          </a>
        )}
        <p className="text-xs font-medium text-amber-300">{GOOGLE_FORM_NOTE}</p>
        <button className="btn-ghost mt-2" onClick={() => setDone(false)}>Register another student</button>
      </div>
    )

  return (
    <form onSubmit={submit} className="glass relative space-y-4 overflow-hidden p-6 sm:p-7 lg:sticky lg:top-24">
      <div className="pointer-events-none absolute -right-16 -top-16 size-44 rounded-full bg-fuchsia-600/25 blur-3xl" />
      <div className="pointer-events-none absolute -bottom-20 -left-16 size-44 rounded-full bg-blue-600/20 blur-3xl" />
      <div className="relative">
        <span className="mb-3 inline-flex items-center rounded-full bg-violet-500/15 px-3 py-1 text-[11px] font-semibold uppercase tracking-wider text-violet-200 ring-1 ring-violet-400/30">Tracking form</span>
        <h3 className="text-xl font-bold">I'm taking this <span className="text-gradient">hackathon</span></h3>
        <p className="text-sm text-slate-400">All fields are compulsory. Saved for your HOD's tracking.</p>
      </div>
      <div><label className="label">Full Name</label><input className="input" required value={f.fullName} onChange={set('fullName')} placeholder="e.g. Sakshi Sharma" /></div>
      <div className="grid grid-cols-2 gap-3">
        <div><label className="label">Roll No.</label><input className="input" required value={f.rollNo} onChange={set('rollNo')} placeholder="2400321530xxx" /></div>
        <div><label className="label">Section</label><input className="input" required value={f.section} onChange={set('section')} placeholder="A" maxLength={10} /></div>
      </div>
      <div>
        <label className="label">Branch</label>
        <select className="input" required value={f.branch} onChange={set('branch')}>
          <option value="" disabled>Select branch</option>
          {BRANCHES.map((b) => <option key={b}>{b}</option>)}
        </select>
      </div>
      <div><label className="label">College Email</label><input className="input" type="email" required value={f.collegeEmail} onChange={set('collegeEmail')} placeholder="name.rollno@abes.ac.in" /></div>
      {err && <ErrorBox error={err} />}
      <button className="btn-track w-full !py-3 text-base" disabled={busy}>{busy ? 'Saving…' : 'Register for Tracking'}</button>
      <p className="text-center text-xs font-medium text-amber-300">{GOOGLE_FORM_NOTE}</p>
      {GOOGLE_FORM_URL && (
        <a href={GOOGLE_FORM_URL} target="_blank" rel="noopener noreferrer" className="btn-success w-full">
          Fill Google Form (Compulsory) <ExternalLink className="size-4" />
        </a>
      )}
    </form>
  )
}
