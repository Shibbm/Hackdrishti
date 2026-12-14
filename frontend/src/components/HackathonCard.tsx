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
    <div className={`grid place-items-center bg-gradient-to-br from-violet-700/60 via-fuchsia-600/40 to-blue-600/50 font-display text-4xl font-black text-white/80 ${className}`}>
      {h.title.slice(0, 2).toUpperCase()}
    </div>
  )
}

export default function HackathonCard({ h, selectable, selected, onToggle, disabled }: Props) {
  const body = (
    <>
      <div className="relative h-44 overflow-hidden bg-gradient-to-br from-violet-900/60 via-fuchsia-900/40 to-blue-900/60">
        <Cover h={h} className="h-full w-full transition duration-700 ease-out group-hover:scale-110" />
        <div className="absolute inset-0 bg-gradient-to-t from-[#0d0819] via-[#0d0819]/30 to-transparent" />
        <div className="absolute bottom-3 left-3"><DeadlineBadge deadline={h.deadline} /></div>
        <div className="absolute left-3 right-12 top-3 flex flex-wrap gap-2">
          <SourceBadge source={h.source} />
          <StatusBadge h={h} />
        </div>
        {selectable && (
          <div className={`absolute right-3 top-3 grid size-7 place-items-center rounded-lg border-2 transition ${selected ? 'border-fuchsia-400 bg-gradient-to-br from-violet-600 to-fuchsia-600' : 'border-white/40 bg-slate-950/60'}`}>
            {selected && <Check className="size-4 text-white" />}
          </div>
        )}
      </div>
      <div className="flex flex-1 flex-col gap-4 p-5">
        <div>
          <h3 className="line-clamp-2 text-base font-bold leading-snug text-white transition group-hover:text-fuchsia-100 sm:text-lg">{h.title}</h3>
          {h.organizer && <p className="mt-0.5 truncate text-xs text-slate-400">by {h.organizer}</p>}
        </div>
        <div className="mt-auto space-y-2 text-sm text-slate-300">
          <div className="flex items-center gap-2"><Trophy className="size-4 shrink-0 text-amber-400" /> <span className="truncate">{h.prize || 'See website'}</span></div>
          <div className="flex items-center gap-2"><CalendarClock className="size-4 shrink-0 text-rose-400" /> <span className="truncate">{fmtDate(h.deadline, true)}</span>
            {h.deadline && <span className="ml-auto shrink-0 text-xs font-semibold text-rose-300">{timeLeft(h.deadline)}</span>}
          </div>
          <div className="flex items-center gap-2"><MapPin className="size-4 shrink-0 text-sky-400" /> <span className="truncate">{h.mode}{h.location && h.location !== 'Online' ? ` · ${h.location}` : ''}</span></div>
        </div>
        {!selectable && (
          <div className="space-y-2.5 border-t border-white/10 pt-4">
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
            <p className="text-[11px] font-medium leading-snug text-amber-300">{GOOGLE_FORM_NOTE}</p>
          </div>
        )}
      </div>
    </>
  )
  const cls = `group glass-card fade-up flex flex-col overflow-hidden text-left ${selected ? 'border-fuchsia-400 ring-2 ring-fuchsia-500/50' : ''} ${disabled ? 'opacity-40' : ''}`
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
