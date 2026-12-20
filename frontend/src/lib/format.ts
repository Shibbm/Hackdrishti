const validDate = (d?: string | null) => {
  if (!d) return null
  const t = new Date(d)
  return Number.isNaN(t.getTime()) ? null : t
}

// Each hackathon's own deadline, shown in IST. Missing or bad date -> "Date TBA".
export const fmtDate = (d?: string | null, withTime = false) => {
  const t = validDate(d)
  return t
    ? t.toLocaleString('en-IN', {
        day: '2-digit', month: 'short', year: 'numeric', timeZone: 'Asia/Kolkata',
        ...(withTime ? { hour: '2-digit', minute: '2-digit' } : {}),
      })
    : 'Date TBA'
}

export function timeLeft(d?: string | null) {
  const t = validDate(d)
  if (!t) return null
  const ms = t.getTime() - Date.now()
  if (ms <= 0) return 'Ended'
  const days = Math.floor(ms / 86400000)
  const hrs = Math.floor((ms % 86400000) / 3600000)
  if (days > 0) return `${days}d ${hrs}h left`
  const mins = Math.floor((ms % 3600000) / 60000)
  return `${hrs}h ${mins}m left`
}

export const timeAgo = (d?: string | null) => {
  if (!d) return 'never'
  const m = Math.round((Date.now() - new Date(d).getTime()) / 60000)
  if (m < 1) return 'just now'
  if (m < 60) return `${m} min ago`
  const h = Math.round(m / 60)
  return h < 24 ? `${h} h ago` : `${Math.round(h / 24)} d ago`
}

export const SOURCE_COLORS: Record<string, string> = {
  Devpost: 'bg-sky-500/15 text-sky-300 ring-sky-400/30',
  DoraHacks: 'bg-orange-500/15 text-orange-300 ring-orange-400/30',
  Unstop: 'bg-blue-500/15 text-blue-300 ring-blue-400/30',
  HackerEarth: 'bg-indigo-500/15 text-indigo-300 ring-indigo-400/30',
  MLH: 'bg-rose-500/15 text-rose-300 ring-rose-400/30',
  Devfolio: 'bg-teal-500/15 text-teal-300 ring-teal-400/30',
  Meetup: 'bg-red-500/15 text-red-300 ring-red-400/30',
  'Official Site': 'bg-emerald-500/15 text-emerald-300 ring-emerald-400/30',
}
