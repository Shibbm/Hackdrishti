import { Link } from 'react-router-dom'
import { CalendarClock, MapPin, Trophy, Check, ExternalLink } from 'lucide-react'
import type { Hackathon } from '../lib/types'
import { fmtDate, timeLeft } from '../lib/format'
import { DeadlineBadge, SourceBadge, StatusBadge } from './Badges'
import { GOOGLE_FORM_NOTE, GOOGLE_FORM_URL } from '../lib/googleForm'

interface Props {
  h: Hackathon
  selectable?: boolean
  selected?: boolean
  onToggle?: () => void
  disabled?: boolean
}

export function Cover({ h, className = '' }: { h: Pick<Hackathon, 'image' | 'title'>; className?: string }) {
  return h.image ? (
    <img src={h.image} alt="" loading="lazy" className={`object-cover ${className}`} onError={(e) => ((e.currentTarget.style.display = 'none'))} />
  ) : (
    <div className={`hatch grid place-items-center font-display text-4xl font-semibold italic text-ink/70 ${className}`}>
      {h.title.slice(0, 2).toUpperCase()}
    </div>
  )
}

export default function HackathonCard({ h, selectable, selected, onToggle, disabled }: Props) {
  const body = (
    <>
      <div className="hatch relative h-40 overflow-hidden border-b border-line">
        <Cover h={h} className="h-full w-full transition duration-300 ease-out group-hover:scale-[1.03]" />
        <div className="absolute bottom-3 left-3"><DeadlineBadge deadline={h.deadline} /></div>
        <div className="absolute left-3 right-12 top-3 flex flex-wrap gap-2">
          <SourceBadge source={h.source} />
          <StatusBadge h={h} />
        </div>
        {selectable && (
          <div className={`absolute right-3 top-3 grid size-7 place-items-center rounded-lg border-2 transition ${selected ? 'border-ink bg-accent' : 'border-ink bg-card'}`}>
            {selected && <Check className="size-4 text-white" />}
          </div>
        )}
      </div>
      <div className="flex flex-1 flex-col gap-4 p-4 sm:p-5">
        <div>
          <h3 className="line-clamp-2 text-lg font-semibold leading-snug text-ink decoration-accent decoration-2 underline-offset-4 group-hover:underline">{h.title}</h3>
          {h.organizer && <p className="mt-1 truncate text-xs text-ink-3">by {h.organizer}</p>}
        </div>
        <div className="mt-auto divide-y divide-dashed divide-line border-y border-dashed border-line text-sm text-ink-2">
          <div className="flex items-center gap-2 py-1.5"><Trophy className="size-3.5 shrink-0 text-ink-3" /> <span className="truncate">{h.prize || 'See website'}</span></div>
          <div className="flex items-center gap-2 py-1.5"><CalendarClock className="size-3.5 shrink-0 text-ink-3" /> <span className="truncate">{fmtDate(h.deadline, true)}</span>
            {h.deadline && <span className="ml-auto shrink-0 font-mono text-[11px] font-semibold text-accent">{timeLeft(h.deadline)}</span>}
          </div>
          <div className="flex items-center gap-2 py-1.5"><MapPin className="size-3.5 shrink-0 text-ink-3" /> <span className="truncate">{h.mode}{h.location && h.location !== 'Online' ? ` · ${h.location}` : ''}</span></div>
        </div>
        {!selectable && (
          <div className="space-y-2.5">
            <div className="flex flex-col gap-2 sm:flex-row">
              <span className="btn-track flex-1 !py-2">Register for Tracking</span>
              {GOOGLE_FORM_URL && (
                <span
                  role="link"
                  tabIndex={0}
                  onClick={(e) => { e.preventDefault(); e.stopPropagation(); window.open(GOOGLE_FORM_URL, '_blank', 'noopener,noreferrer') }}
                  onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); e.stopPropagation(); window.open(GOOGLE_FORM_URL, '_blank', 'noopener,noreferrer') } }}
                  className="btn-success flex-1 !py-2"
                >
                  Google Form <ExternalLink className="size-3.5" />
                </span>
              )}
            </div>
            <p className="border-l-2 border-mustard pl-2 text-[11px] leading-snug text-ink-2">{GOOGLE_FORM_NOTE}</p>
          </div>
        )}
      </div>
    </>
  )
  const cls = `group glass-card fade-up flex flex-col overflow-hidden text-left ${selected ? '!border-ink shadow-[4px_4px_0_0_var(--color-accent)]' : ''} ${disabled ? 'opacity-40' : ''}`
  if (selectable)
    return (
      <button type="button" onClick={onToggle} disabled={disabled} className={cls}>
        {body}
      </button>
    )
  return (
    <Link to={`/hackathon/${h._id}`} className={cls}>
      {body}
    </Link>
  )
}
