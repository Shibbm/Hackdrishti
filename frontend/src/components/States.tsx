import { Radar, AlertTriangle } from 'lucide-react'

export function Loader({ label = 'Fetching live hackathons…' }: { label?: string }) {
  return (
    <div className="grid place-items-center py-24 text-slate-400">
      <Radar className="size-10 animate-spin text-indigo-400 [animation-duration:2.5s]" />
      <p className="mt-4 text-sm">{label}</p>
    </div>
  )
}

export function Empty({ title = 'No Live Hackathons Found', text }: { title?: string; text?: string }) {
  return (
    <div className="glass grid place-items-center px-6 py-20 text-center">
      <Radar className="size-12 text-slate-500" />
      <h3 className="mt-4 text-xl font-bold text-white">{title}</h3>
      {text && <p className="mt-2 max-w-md text-sm text-slate-400">{text}</p>}
    </div>
  )
}

export function ErrorBox({ error }: { error: string }) {
  return (
    <div className="flex items-start gap-3 rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-sm text-rose-200">
      <AlertTriangle className="mt-0.5 size-4 shrink-0" /> {error}
    </div>
  )
}
