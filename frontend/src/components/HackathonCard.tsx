import { Link } from 'react-router-dom'
import { CalendarClock, MapPin, Trophy, Check, ExternalLink } from 'lucide-react'
import type { Hackathon } from '../lib/types'
import { fmtDate, timeLeft } from '../lib/format'
import { SourceBadge, StatusBadge } from './Badges'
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
    <div className={`grid place-items-center bg-gradient-to-br from-indigo-600/40 to-fuchsia-600/30 text-3xl font-black text-white/70 ${className}`}>
      {h.title.slice(0, 2).toUpperCase()}
    </div>
  )
}

export default function HackathonCard({ h, selectable, selected, onToggle, disabled }: Props) {
  const body = (
    <>
      <div className="relative h-40 overflow-hidden bg-slate-900">
        <Cover h={h} className="h-full w-full transition duration-500 group-hover:scale-105" />
        <div className="absolute inset-0 bg-gradient-to-t from-slate-950 via-slate-950/20 to-transparent" />
        <div className="absolute left-3 top-3 flex gap-2">
          <SourceBadge source={h.source} />
          <StatusBadge h={h} />
        </div>
        {selectable && (
          <div className={`absolute right-3 top-3 grid size-7 place-items-center rounded-lg border-2 transition ${selected ? 'border-indigo-400 bg-indigo-500' : 'border-white/40 bg-slate-950/60'}`}>
            {selected && <Check className="size-4 text-white" />}
          </div>
        )}
      </div>
      <div className="flex flex-1 flex-col gap-3 p-4">
        <div>
          <h3 className="line-clamp-2 text-base font-bold leading-snug text-white">{h.title}</h3>
          {h.organizer && <p className="mt-0.5 truncate text-xs text-slate-400">by {h.organizer}</p>}
        </div>
        <div className="mt-auto space-y-1.5 text-sm text-slate-300">
          <div className="flex items-center gap-2"><Trophy className="size-4 text-amber-400" /> <span className="truncate">{h.prize || 'See website'}</span></div>
          <div className="flex items-center gap-2"><CalendarClock className="size-4 text-rose-400" /> {fmtDate(h.deadline, true)}
            {h.deadline && <span className="ml-auto text-xs font-semibold text-rose-300">{timeLeft(h.deadline)}</span>}
          </div>
          <div className="flex items-center gap-2"><MapPin className="size-4 text-sky-400" /> <span className="truncate">{h.mode}{h.location && h.location !== 'Online' ? ` · ${h.location}` : ''}</span></div>
        </div>
        {!selectable && (
          <div className="space-y-2 border-t border-white/5 pt-3">
            <div className="flex gap-2">
              <span className="btn-primary flex-1 !py-2">Register</span>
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
  const cls = `group glass flex flex-col overflow-hidden text-left transition hover:-translate-y-1 hover:border-indigo-400/40 hover:shadow-2xl hover:shadow-indigo-500/10 ${selected ? 'border-indigo-400 ring-2 ring-indigo-500/40' : ''} ${disabled ? 'opacity-40' : ''}`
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
