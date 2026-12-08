import type { Selection } from '../lib/types'

const MAP: Record<Selection['status'], string> = {
  pending: 'bg-amber-500/15 text-amber-300 ring-amber-400/30',
  approved: 'bg-emerald-500/15 text-emerald-300 ring-emerald-400/30',
  rejected: 'bg-rose-500/15 text-rose-300 ring-rose-400/30',
  superseded: 'bg-slate-500/15 text-slate-400 ring-slate-400/30',
}
const LABEL: Record<Selection['status'], string> = { pending: 'Waiting for HOD', approved: 'Approved & Scheduled', rejected: 'Rejected', superseded: 'Replaced' }

export default function SelectionStatus({ s }: { s: Selection['status'] }) {
  return <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ring-1 ${MAP[s]}`}>{LABEL[s]}</span>
}
