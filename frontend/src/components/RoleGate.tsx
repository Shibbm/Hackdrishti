import { useState, type ReactNode } from 'react'
import { KeyRound, LogOut } from 'lucide-react'
import { api, keyStore } from '../lib/api'
import type { Role } from '../lib/types'
import { ErrorBox } from './States'

export default function RoleGate({ role, children }: { role: Role; children: ReactNode }) {
  const [authed, setAuthed] = useState(() => !!keyStore.get(role))
  const [key, setKey] = useState('')
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  const name = role === 'admin' ? 'Admin' : 'HOD'

  if (authed)
    return (
      <>
        <div className="mb-4 flex justify-end">
          <button className="btn-ghost !py-1.5 text-xs" onClick={() => { keyStore.clear(role); setAuthed(false) }}>
            <LogOut className="size-3.5" /> Lock {name} panel
          </button>
        </div>
        {children}
      </>
    )

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setBusy(true); setErr('')
    try {
      await api.login(role, key)
      keyStore.set(role, key)
      setAuthed(true)
    } catch (e) {
      setErr((e as Error).message)
    } finally { setBusy(false) }
  }

  return (
    <form onSubmit={submit} className="glass mx-auto mt-16 max-w-md space-y-4 p-8">
      <div className="grid size-12 place-items-center rounded-2xl bg-indigo-500/20"><KeyRound className="size-6 text-indigo-300" /></div>
      <div>
        <h1 className="text-2xl font-bold">{name} Panel</h1>
        <p className="text-sm text-slate-400">Enter the {name} access key from the server .env</p>
      </div>
      <input className="input" type="password" placeholder={`${name} access key`} value={key} onChange={(e) => setKey(e.target.value)} required autoFocus />
      {err && <ErrorBox error={err} />}
      <button className="btn-primary w-full" disabled={busy}>{busy ? 'Checking…' : 'Unlock'}</button>
    </form>
  )
}
