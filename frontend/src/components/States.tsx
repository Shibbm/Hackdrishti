import { Radar, AlertTriangle } from 'lucide-react'

export function Loader({ label = 'Fetching live hackathons…' }: { label?: string }) {
  return (
    <div className="grid place-items-center py-24 text-ink-3">
      <Radar className="size-9 animate-spin text-accent [animation-duration:3s]" />
      <p className="mt-4 font-mono text-xs uppercase tracking-[0.08em]">{label}</p>
    </div>
  )
}

export function Empty({ title = 'No Live Hackathons Found', text }: { title?: string; text?: string }) {
  return (
    <div className="grid place-items-center rounded-[10px] border-2 border-dashed border-line px-6 py-20 text-center">
      <Radar className="size-10 text-ink-3" />
      <h3 className="mt-4 text-2xl font-semibold text-ink">{title}</h3>
      {text && <p className="mt-2 max-w-md text-sm text-ink-2">{text}</p>}
    </div>
  )
}

export function ErrorBox({ error }: { error: string }) {
  return (
    <div className="flex items-start gap-3 rounded-md border border-accent/40 bg-accent-soft p-4 text-sm text-accent-dark">
      <AlertTriangle className="mt-0.5 size-4 shrink-0" /> {error}
    </div>
  )
}
