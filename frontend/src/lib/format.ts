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
  Devpost: 'bg-[#2c6e8f]',
  DoraHacks: 'bg-[#d0771b]',
  Unstop: 'bg-[#3f5a9e]',
  HackerEarth: 'bg-[#5b4b8a]',
  MLH: 'bg-[#c2372b]',
  Devfolio: 'bg-[#2f8072]',
  Meetup: 'bg-[#b5384f]',
  'Official Site': 'bg-[#2d6a45]',
  Cutshort: 'bg-[#7a4a86]',
  Internshala: 'bg-[#1f7fa8]',
  GullyHire: 'bg-[#b06a1e]',
  'India-Tech-Internships': 'bg-[#1d1b17]',
  'Summer-2026-Internships': 'bg-[#4d5b6b]',
}
