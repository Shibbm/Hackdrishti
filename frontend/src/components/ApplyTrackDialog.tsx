import { useEffect, useRef, useState } from 'react'
import { CheckCircle2, X } from 'lucide-react'
import { internshipsApi, type Internship } from '../lib/internships'
import { BRANCHES } from './RegisterForm'
import { ErrorBox } from './States'

const EMPTY = { fullName: '', rollNo: '', branch: '', section: '', collegeEmail: '' }
const KEY = 'hd_student_details'

function savedDetails() {
  try { return { ...EMPTY, ...JSON.parse(localStorage.getItem(KEY) || '{}') } as typeof EMPTY } catch { return EMPTY }
}

// Opens next to the company's page after "Apply Now", so the HOD's tracking table knows who applied.
export default function ApplyTrackDialog({ i, onClose }: { i: Internship; onClose: () => void }) {
  const ref = useRef<HTMLDialogElement>(null)
  const [f, setF] = useState(savedDetails)
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')
  const [done, setDone] = useState(false)
  useEffect(() => { ref.current?.showModal() }, [])
  const set = (k: keyof typeof EMPTY) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => setF({ ...f, [k]: e.target.value })

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setBusy(true); setErr('')
    try {
      await internshipsApi.apply({ ...f, internshipId: i._id })
      try { localStorage.setItem(KEY, JSON.stringify(f)) } catch { /* storage blocked: details are just not remembered */ }
      setDone(true)
    } catch (e) { setErr((e as Error).message) } finally { setBusy(false) }
  }

  return (
    <dialog ref={ref} onClose={onClose} aria-labelledby="apply-title" className="m-auto w-[min(30rem,calc(100vw-2rem))] rounded-[10px] border-2 border-ink bg-card p-6 text-ink shadow-[6px_6px_0_0_var(--color-ink)] backdrop:bg-ink/50">
      <button type="button" aria-label="Close" className="absolute right-4 top-4 cursor-pointer text-ink-3 hover:text-ink" onClick={() => ref.current?.close()}><X className="size-5" /></button>
      {done ? (
        <div className="flex flex-col items-center gap-3 py-4 text-center">
          <CheckCircle2 className="size-12 text-leaf" />
          <h3 id="apply-title" className="text-2xl font-semibold">Application saved</h3>
          <p className="text-sm text-ink-2">Your HOD can now see that you applied to <b className="text-ink">{i.title}</b> at {i.company}.</p>
          <button type="button" className="btn-primary mt-2" onClick={() => ref.current?.close()}>Done</button>
        </div>
      ) : (
        <form onSubmit={submit} className="space-y-4">
          <div className="border-b border-dashed border-line pb-4 pr-8">
            <h3 id="apply-title" className="text-2xl font-semibold">Applying to this internship?</h3>
            <p className="mt-1 text-sm text-ink-2">{i.company} opened in a new tab. Fill this too, so your HOD can track <b className="text-ink">{i.title}</b>.</p>
          </div>
          <div><label className="label" htmlFor="ap-name">Full Name</label><input id="ap-name" className="input" required value={f.fullName} onChange={set('fullName')} /></div>
          <div className="grid grid-cols-2 gap-3">
            <div><label className="label" htmlFor="ap-roll">Roll No.</label><input id="ap-roll" className="input" required value={f.rollNo} onChange={set('rollNo')} /></div>
            <div><label className="label" htmlFor="ap-sec">Section</label><input id="ap-sec" className="input" required maxLength={10} value={f.section} onChange={set('section')} /></div>
          </div>
          <div>
            <label className="label" htmlFor="ap-branch">Branch</label>
            <select id="ap-branch" className="input" required value={f.branch} onChange={set('branch')}>
              <option value="" disabled>Select branch</option>
              {BRANCHES.map((b) => <option key={b}>{b}</option>)}
            </select>
          </div>
          <div><label className="label" htmlFor="ap-mail">College Email</label><input id="ap-mail" className="input" type="email" required value={f.collegeEmail} onChange={set('collegeEmail')} placeholder="name.rollno@abes.ac.in" /></div>
          {err && <ErrorBox error={err} />}
          <button className="btn-track w-full !py-3" disabled={busy}>{busy ? 'Saving…' : 'Save my application'}</button>
        </form>
      )}
    </dialog>
  )
}
