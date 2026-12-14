import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ArrowLeft, CalendarClock, CalendarDays, ExternalLink, Lock, MapPin, Trophy, Users, Building2 } from 'lucide-react'
import { api } from '../lib/api'
import type { Hackathon } from '../lib/types'
import { fmtDate, timeLeft } from '../lib/format'
import { Cover } from '../components/HackathonCard'
import { DeadlineBadge, SourceBadge, StatusBadge } from '../components/Badges'
import { Empty, Loader } from '../components/States'
import RegisterForm from '../components/RegisterForm'
import { getUnlockedOfficialUrl, OFFICIAL_LOCK_NOTE, saveUnlockedOfficialUrl } from '../lib/officialAccess'

function Row({ icon: Icon, label, children }: { icon: typeof Trophy; label: string; children: React.ReactNode }) {
  return (
    <div className="flex items-start gap-3 rounded-2xl border border-white/10 bg-white/[0.04] p-4 backdrop-blur transition hover:border-violet-400/30 hover:bg-white/[0.06]">
      <span className="grid size-9 shrink-0 place-items-center rounded-xl bg-gradient-to-br from-violet-600/40 to-fuchsia-600/30"><Icon className="size-4.5 text-violet-200" /></span>
      <div className="min-w-0"><div className="text-xs uppercase tracking-wider text-slate-500">{label}</div><div className="mt-0.5 break-words font-semibold text-slate-100">{children}</div></div>
    </div>
  )
}

export default function HackathonDetail() {
  const { id = '' } = useParams()
  const [h, setH] = useState<Hackathon | null>(null)
  const [err, setErr] = useState('')
  useEffect(() => { api.getHackathon(id).then(setH).catch((e:any) => setErr(e.message)) }, [id])
  // Official website stays locked until the tracking form is submitted for this hackathon.
  const [officialUrl, setOfficialUrl] = useState('')
  useEffect(() => { setOfficialUrl(h ? getUnlockedOfficialUrl(h._id) : '') }, [h])

  if (err) return <Empty title="Hackathon not available" text={`${err}. It may have ended or been removed from its source.`} />
  if (!h) return <Loader label="Loading hackathon…" />

  return (
    <div className="space-y-6">
      <Link to="/" className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/5 px-4 py-1.5 text-sm font-medium text-slate-300 transition hover:-translate-x-0.5 hover:border-violet-400/40 hover:text-white"><ArrowLeft className="size-4" /> All hackathons</Link>
      <div className="glass overflow-hidden">
        <div className="relative h-60 bg-gradient-to-br from-violet-900/60 via-fuchsia-900/40 to-blue-900/60 sm:h-80">
          <Cover h={h} className="h-full w-full" />
          <div className="absolute inset-0 bg-gradient-to-t from-[#0d0819] via-[#0d0819]/50 to-transparent" />
          <div className="absolute bottom-0 p-5 sm:p-8">
            <div className="mb-3 flex flex-wrap gap-2"><SourceBadge source={h.source} /><StatusBadge h={h} /><DeadlineBadge deadline={h.deadline} /></div>
            <h1 className="font-display text-2xl font-black leading-tight text-white sm:text-4xl lg:text-5xl">{h.title}</h1>
          </div>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-[1fr_400px] lg:items-start">
        <div className="space-y-6">
          <div className="grid gap-3 sm:grid-cols-2">
            <Row icon={Trophy} label="Prize">{h.prize || 'See official website'}</Row>
            <Row icon={CalendarClock} label="Deadline">{fmtDate(h.deadline, true)} {h.deadline && <span className="ml-1 text-sm text-rose-300">({timeLeft(h.deadline)})</span>}</Row>
            <Row icon={CalendarDays} label="Starts">{fmtDate(h.startDate)}</Row>
            <Row icon={MapPin} label="Mode / Location">{h.mode}{h.location && h.location !== 'Online' ? ` · ${h.location}` : ''}</Row>
            {h.organizer && <Row icon={Building2} label="Organizer">{h.organizer}</Row>}
            {h.participants ? <Row icon={Users} label="Registered">{h.participants.toLocaleString()}</Row> : null}
          </div>
          {h.description && <p className="glass p-5 text-sm leading-relaxed text-slate-300 sm:p-6">{h.description}</p>}
          {!!h.themes?.length && (
            <div className="flex flex-wrap gap-2">{h.themes.map((t) => <span key={t} className="rounded-full bg-violet-500/10 px-3 py-1 text-xs font-medium text-violet-200 ring-1 ring-violet-400/20">{t}</span>)}</div>
          )}
          {officialUrl ? (
            <>
              <a href={officialUrl} target="_blank" rel="noopener noreferrer" className="btn-visit w-full !px-8 !py-3.5 text-base sm:w-auto">
                Visit Official Website <ExternalLink className="size-4" />
              </a>
              <p className="break-all text-xs text-slate-500">Source: {officialUrl}</p>
            </>
          ) : (
            <div className="space-y-2">
              <button type="button" disabled aria-disabled="true" title="Fill the form to unlock" className="btn-visit w-full cursor-not-allowed !px-8 !py-3.5 text-base opacity-50 grayscale-[35%] sm:w-auto">
                <Lock className="size-4" /> Visit Official Website
              </button>
              <p className="rounded-xl border border-amber-400/20 bg-amber-500/10 px-4 py-2.5 text-sm font-medium text-amber-300">{OFFICIAL_LOCK_NOTE}</p>
            </div>
          )}
        </div>
        <RegisterForm
          hackathonId={h._id}
          title={h.title}
          onRegistered={(reg) => {
            const url = reg?.hackathon?.sourceUrl || h.sourceUrl
            saveUnlockedOfficialUrl(h._id, url)
            setOfficialUrl(url)
          }}
        />
      </div>
    </div>
  )
}
