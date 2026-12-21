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
    <div className="flex items-start gap-3 border-b border-dashed border-line py-3.5">
      <span className="grid size-8 shrink-0 place-items-center rounded-md border border-line bg-paper"><Icon className="size-4 text-ink-2" /></span>
      <div className="min-w-0"><div className="meta">{label}</div><div className="mt-0.5 break-words font-medium text-ink">{children}</div></div>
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
      <Link to="/" className="inline-flex items-center gap-2 text-sm font-medium text-ink-2 underline decoration-line underline-offset-4 transition hover:-translate-x-0.5 hover:text-ink hover:decoration-accent"><ArrowLeft className="size-4" /> All hackathons</Link>
      <div className="grid gap-6 border-b-2 border-ink pb-8 md:grid-cols-[1.2fr_1fr] md:items-end">
        <div className="order-2 md:order-1">
          <div className="mb-4 flex flex-wrap gap-2"><SourceBadge source={h.source} /><StatusBadge h={h} /><DeadlineBadge deadline={h.deadline} /></div>
          <h1 className="font-display text-4xl font-semibold leading-[1.05] tracking-tight text-ink sm:text-5xl lg:text-6xl">{h.title}</h1>
        </div>
        <div className="hatch relative order-1 h-52 overflow-hidden rounded-[10px] border-2 border-ink shadow-[6px_6px_0_0_var(--color-accent)] sm:h-64 md:order-2">
          <Cover h={h} className="h-full w-full" />
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-[1fr_400px] lg:items-start">
        <div className="space-y-6">
          <div className="grid gap-x-8 border-t border-dashed border-line sm:grid-cols-2">
            <Row icon={Trophy} label="Prize">{h.prize || 'See official website'}</Row>
            <Row icon={CalendarClock} label="Deadline">{fmtDate(h.deadline, true)} {h.deadline && <span className="ml-1 text-sm text-accent">({timeLeft(h.deadline)})</span>}</Row>
            <Row icon={CalendarDays} label="Starts">{fmtDate(h.startDate)}</Row>
            <Row icon={MapPin} label="Mode / Location">{h.mode}{h.location && h.location !== 'Online' ? ` · ${h.location}` : ''}</Row>
            {h.organizer && <Row icon={Building2} label="Organizer">{h.organizer}</Row>}
            {h.participants ? <Row icon={Users} label="Registered">{h.participants.toLocaleString()}</Row> : null}
          </div>
          {h.description && <p className="max-w-prose text-[15px] leading-relaxed text-ink-2">{h.description}</p>}
          {!!h.themes?.length && (
            <div className="flex flex-wrap gap-2">{h.themes.map((t) => <span key={t} className="rounded-[4px] border border-line bg-card px-2.5 py-1 font-mono text-[11px] text-ink-2">{t}</span>)}</div>
          )}
          {officialUrl ? (
            <>
              <a href={officialUrl} target="_blank" rel="noopener noreferrer" className="btn-visit w-full !px-8 !py-3.5 text-base sm:w-auto">
                Visit Official Website <ExternalLink className="size-4" />
              </a>
              <p className="break-all text-xs text-ink-3">Source: {officialUrl}</p>
            </>
          ) : (
            <div className="space-y-2">
              <button type="button" disabled aria-disabled="true" title="Fill the form to unlock" className="btn-visit w-full cursor-not-allowed !px-8 !py-3.5 text-base opacity-50 !shadow-none sm:w-auto">
                <Lock className="size-4" /> Visit Official Website
              </button>
              <p className="rounded-md border-l-4 border-mustard bg-mustard-soft px-4 py-2.5 text-sm text-ink">{OFFICIAL_LOCK_NOTE}</p>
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
