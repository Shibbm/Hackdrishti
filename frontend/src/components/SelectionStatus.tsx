import type { Selection } from '../lib/types'

const MAP: Record<Selection['status'], string> = {
  pending: 'bg-mustard-soft text-mustard ring-mustard/30',
  approved: 'bg-leaf-soft text-leaf ring-leaf/30',
  rejected: 'bg-accent-soft text-accent-dark ring-accent/30',
  superseded: 'bg-paper-2 text-ink-3 ring-line',
}
const LABEL: Record<Selection['status'], string> = { pending: 'Waiting for HOD', approved: 'Approved & Scheduled', rejected: 'Rejected', superseded: 'Replaced' }

export default function SelectionStatus({ s }: { s: Selection['status'] }) {
  return <span className={`rounded-[4px] px-2 py-0.5 font-mono text-[11px] font-semibold uppercase tracking-[0.05em] ring-1 ${MAP[s]}`}>{LABEL[s]}</span>
}
