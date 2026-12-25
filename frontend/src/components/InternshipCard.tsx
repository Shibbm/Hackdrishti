import { useState } from 'react'
import { CalendarClock, Check, Clock, ExternalLink, IndianRupee, MapPin } from 'lucide-react'
import type { Internship } from '../lib/internships'
import { fmtDate, timeLeft } from '../lib/format'
import { SourceBadge } from './Badges'

export function DomainBadge({ domain }: { domain: string }) {
  return <span className="inline-flex rounded-[4px] bg-ink px-2 py-0.5 font-mono text-[10.5px] font-semibold uppercase tracking-[0.06em] text-paper">{domain}</span>
}

function InternshipStatus({ status }: { status: Internship['status'] }) {
  if (status === 'closing_soon')
    return <span className="inline-flex items-center rounded-[4px] border border-red-700 bg-red-600 px-2 py-0.5 font-mono text-[11px] font-semibold uppercase tracking-[0.04em] text-white">Closing Soon</span>
  if (status === 'upcoming')
    return <span className="inline-flex items-center rounded-[4px] bg-paper-2 px-2 py-0.5 font-mono text-[10.5px] font-semibold uppercase tracking-[0.06em] text-ink-2">Upcoming</span>
  return (
    <span className="inline-flex items-center gap-1.5 rounded-[4px] bg-leaf-soft px-2 py-0.5 font-mono text-[10.5px] font-semibold uppercase tracking-[0.06em] text-leaf">
      <span className="live-dot size-1.5 rounded-full bg-leaf" /> Ongoing
    </span>
  )
}

interface Props {
  i: Internship
  onApply?: () => void
  selectable?: boolean
  selected?: boolean
  onToggle?: () => void
  disabled?: boolean
}

export default function InternshipCard({ i, onApply, selectable, selected, onToggle, disabled }: Props) {
  const [logoFailed, setLogoFailed] = useState(false)
  const body = (
    <>
      <div className="hatch relative h-32 overflow-hidden border-b border-line">
        <div className="grid h-full place-items-center pt-4 font-display text-4xl font-semibold italic text-ink/70">
          {i.logo && !logoFailed ? <img src={i.logo} alt="" onError={() => setLogoFailed(true)} loading="lazy" className="max-h-16 max-w-[55%] rounded-md bg-card object-contain p-1" /> : i.company.slice(0, 2).toUpperCase()}
        </div>
        <div className="absolute left-3 right-12 top-3 flex flex-wrap gap-2"><SourceBadge source={i.source} /></div>
        <div className="absolute bottom-3 left-3"><InternshipStatus status={i.status} /></div>
        {selectable && (
          <div className={`absolute right-3 top-3 grid size-7 place-items-center rounded-lg border-2 transition ${selected ? 'border-ink bg-accent' : 'border-ink bg-card'}`}>
            {selected && <Check className="size-4 text-white" />}
          </div>
        )}
      </div>
      <div className="flex flex-1 flex-col gap-4 p-4 sm:p-5">
        <div>
          <p className="truncate text-sm font-medium text-ink-2" title={i.company}>{i.company}</p>
          <h3 className="mb-2.5 mt-0.5 line-clamp-2 text-lg font-semibold leading-snug text-ink" title={i.title}>{i.title}</h3>
          <DomainBadge domain={i.domain} />
        </div>
        <div className="mt-auto divide-y divide-dashed divide-line border-y border-dashed border-line text-sm text-ink-2">
          <div className="flex items-center gap-2 py-1.5"><MapPin className="size-3.5 shrink-0 text-ink-3" /> <span className="truncate" title={i.location}>{i.work_mode}{i.location && i.location !== i.work_mode ? ` · ${i.location}` : ''}</span></div>
          <div className="flex items-center gap-2 py-1.5"><IndianRupee className="size-3.5 shrink-0 text-ink-3" /> <span className="truncate">Stipend: {i.stipend}</span></div>
          <div className="flex items-center gap-2 py-1.5"><Clock className="size-3.5 shrink-0 text-ink-3" /> <span className="truncate">Duration: {i.duration}</span></div>
          <div className="flex items-center gap-2 py-1.5"><CalendarClock className="size-3.5 shrink-0 text-ink-3" /> <span className="truncate">Apply by: {i.apply_by ? fmtDate(i.apply_by) : 'Until filled'}</span>
            {i.apply_by && <span className="ml-auto shrink-0 font-mono text-[11px] font-semibold text-accent">{timeLeft(i.apply_by)?.replace(/ \d+[hm]/, '')}</span>}
          </div>
        </div>
        {i.skills.length > 0 && (
          <div className="flex flex-wrap gap-1.5">
            {i.skills.slice(0, 5).map((s) => <span key={s} className="rounded-[4px] border border-line bg-paper px-2 py-0.5 font-mono text-[11px] text-ink-2">{s}</span>)}
            {i.skills.length > 5 && <span className="py-0.5 font-mono text-[11px] text-ink-3">+{i.skills.length - 5}</span>}
          </div>
        )}
        {!selectable && (
          <a href={i.apply_link} target="_blank" rel="noopener noreferrer" onClick={onApply} className="btn-track w-full !py-2">
            Apply Now <ExternalLink className="size-3.5" />
          </a>
        )}
      </div>
    </>
  )
  const cls = `group glass-card fade-up flex min-w-0 flex-col overflow-hidden text-left ${selected ? '!border-ink shadow-[4px_4px_0_0_var(--color-accent)]' : ''} ${disabled ? 'opacity-40' : ''}`
  return selectable
    ? <button type="button" onClick={onToggle} disabled={disabled} aria-pressed={selected} className={cls}>{body}</button>
    : <article className={cls}>{body}</article>
}
