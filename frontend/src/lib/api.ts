import type { Hackathon, LiveResponse, MailLog, Registration, Role, Selection } from './types'

// Deployed backend (Render). Used when VITE_API_URL is not set in a production build,
// so the Vercel site still reaches the API. In dev, Vite proxies /api to localhost:8000.
const DEFAULT_PROD_API = 'https://hackdrishti-backend.onrender.com'
const BASE = (import.meta.env.VITE_API_URL || (import.meta.env.PROD ? DEFAULT_PROD_API : '')).replace(/\/$/, '')

export const keyStore = {
  get: (role: Role) => localStorage.getItem(`hr_${role}_key`) || '',
  set: (role: Role, k: string) => localStorage.setItem(`hr_${role}_key`, k),
  clear: (role: Role) => localStorage.removeItem(`hr_${role}_key`),
}

export async function req<T>(path: string, opts: RequestInit & { role?: Role } = {}): Promise<T> {
  const { role, ...init } = opts
  const headers: Record<string, string> = { 'Content-Type': 'application/json' }
  if (role) headers['x-access-key'] = keyStore.get(role)
  const res = await fetch(`${BASE}${path}`, { ...init, headers: { ...headers, ...(init.headers as Record<string, string>) } })
  const body = await res.json().catch(() => ({}))
  if (!res.ok) throw new Error(body.error || `Request failed (${res.status})`)
  return body as T
}

// ---------------------------------------------------------------------------
// Live hackathon helpers: the backend serves GET /live and GET /{id} at the root.
// /live returns { count, hackathons: { count, hackathons: [...] } } (nested), and items
// carry externalId (no _id) and status 'live' | 'ended'. Normalise to the UI's shape.
// ---------------------------------------------------------------------------
type RawHackathon = Partial<Hackathon> & Record<string, unknown>

function extractItems(body: unknown): RawHackathon[] {
  if (Array.isArray(body)) return body as RawHackathon[]
  if (body && typeof body === 'object') {
    const inner = (body as { hackathons?: unknown }).hackathons
    if (inner !== undefined) return extractItems(inner)
  }
  return []
}

export function normalizeHackathon(raw: RawHackathon): Hackathon {
  const id = String(raw._id || raw.externalId || raw.id || raw.slug || raw.title || '')
  const now = Date.now()
  const start = raw.startDate ? new Date(raw.startDate).getTime() : NaN
  const rawStatus = String(raw.status || '')
  const status: Hackathon['status'] =
    rawStatus === 'upcoming' || rawStatus === 'ongoing'
      ? rawStatus
      : !Number.isNaN(start) && start > now ? 'upcoming' : 'ongoing'
  return {
    ...(raw as Hackathon),
    _id: id,
    externalId: String(raw.externalId || id),
    title: String(raw.title || 'Untitled hackathon'),
    source: (raw.source || 'Devpost') as Hackathon['source'],
    sourceUrl: String(raw.sourceUrl || raw.url || ''),
    status,
    endingSoon: Boolean(raw.endingSoon),
  }
}

function isEnded(raw: RawHackathon) {
  if (String(raw.status) === 'ended') return true
  if (!raw.deadline) return false
  const t = new Date(raw.deadline).getTime()
  return !Number.isNaN(t) && t < Date.now()
}

// Last live list seen, so the detail page can show a hackathon even when the
// backend's /{id} lookup does not find it.
let liveCache: Hackathon[] = []
const LIVE_CACHE_KEY = 'hd_live_cache'

function rememberLive(items: Hackathon[]) {
  liveCache = items
  try { sessionStorage.setItem(LIVE_CACHE_KEY, JSON.stringify(items)) } catch { /* storage full or blocked */ }
}

// All live hackathons from the last /live load (unfiltered). Used for the home page stats.
export function getLiveSnapshot(): Hackathon[] {
  return liveCache
}

function findInLiveCache(id: string): Hackathon | null {
  if (!liveCache.length) {
    try { liveCache = JSON.parse(sessionStorage.getItem(LIVE_CACHE_KEY) || '[]') } catch { liveCache = [] }
  }
  return liveCache.find((h) => h._id === id || h.externalId === id) || null
}

function toLiveResponse(body: unknown, params: Record<string, string>): LiveResponse {
  const all = extractItems(body).filter((r) => r && typeof r === 'object' && !isEnded(r)).map(normalizeHackathon)
  rememberLive(all)
  const sources: LiveResponse['sources'] = {}
  for (const h of all) {
    const s = (sources[h.source] ||= { ok: true, count: 0 })
    s.count += 1
  }
  const counts = {
    all: all.length,
    ongoing: all.filter((h) => h.status === 'ongoing').length,
    upcoming: all.filter((h) => h.status === 'upcoming').length,
    endingSoon: all.filter((h) => h.endingSoon).length,
  }
  const q = (params.q || '').trim().toLowerCase()
  const hackathons = all.filter((h) => {
    if (params.status === 'endingSoon' && !h.endingSoon) return false
    if ((params.status === 'ongoing' || params.status === 'upcoming') && h.status !== params.status) return false
    if (params.source && h.source !== params.source) return false
    if (params.mode && h.mode !== params.mode) return false
    if (q && ![h.title, h.organizer, h.source, ...(h.themes || [])].some((v) => String(v || '').toLowerCase().includes(q))) return false
    return true
  })
  const b = (body && typeof body === 'object' ? body : {}) as { last_run?: unknown; fetchedAt?: unknown; hackathons?: { last_run?: unknown } }
  const lastRun = b.fetchedAt || b.last_run || b.hackathons?.last_run
  return {
    fetchedAt: typeof lastRun === 'string' ? lastRun : null,
    sources,
    counts,
    total: hackathons.length,
    hackathons,
  }
}

const post = (body?: unknown) => ({ method: 'POST', body: body ? JSON.stringify(body) : undefined })

export const api = {
  live: async (params: Record<string, string> = {}): Promise<LiveResponse> => toLiveResponse(await req<unknown>('/live'), params),
  getHackathon: async (id: string): Promise<Hackathon> => {
    // 1) Try the backend's /{id} route.
    try {
      const body = await req<RawHackathon & { error?: string }>(`/${encodeURIComponent(id)}`)
      if (body && !body.error && body.title) return normalizeHackathon(body)
    } catch { /* fall back to the live list below */ }
    // 2) Use the live list already loaded on the home page.
    const cached = findInLiveCache(id)
    if (cached) return cached
    // 3) Load the live list (retry once, Render may be waking up) and find the same id there,
    //    including items whose deadline just passed.
    for (let attempt = 0; attempt < 2; attempt++) {
      try {
        const body = await req<unknown>('/live')
        toLiveResponse(body, {})
        const raw = extractItems(body).find((r) => r && typeof r === 'object' && [r._id, r.externalId, r.id, r.slug].some((v) => v !== undefined && String(v) === id))
        if (raw) return normalizeHackathon(raw)
        break
      } catch { await new Promise((r) => setTimeout(r, 3000)) }
    }
    throw new Error('This hackathon is no longer in the live list')
  },
  refresh: async () => {
    const r = await req<{ ok?: boolean; count?: number; total?: number }>('/refresh', post())
    return { total: r.total ?? r.count ?? 0 }
  },
  login: (role: Role, key: string) => req<{ ok: boolean }>('/api/auth/login', post({ role, key })),
  register: (data: Record<string, string>) => req<Registration>('/api/registrations', post(data)),

  admin: {
    selections: () => req<Selection[]>('/api/admin/selections', { role: 'admin' }),
    send: (hackathonIds: string[], note?: string) => req<Selection>('/api/admin/selections', { ...post({ hackathonIds, note }), role: 'admin' }),
  },
  hod: {
    selections: (status?: string) => req<Selection[]>(`/api/hod/selections${status ? `?status=${status}` : ''}`, { role: 'hod' }),
    approve: (id: string, note?: string) => req<Selection>(`/api/hod/selections/${id}/approve`, { ...post({ note }), role: 'hod' }),
    reject: (id: string, reason?: string) => req<Selection>(`/api/hod/selections/${id}/reject`, { ...post({ reason }), role: 'hod' }),
    testMail: (id: string) => req<{ status: string; to?: string[]; count?: number; reason?: string }>(`/api/hod/selections/${id}/test-mail`, { ...post(), role: 'hod' }),
    registrations: (params: Record<string, string> = {}) => {
      const q = new URLSearchParams(Object.entries(params).filter(([, v]) => v)).toString()
      return req<Registration[]>(`/api/hod/registrations${q ? `?${q}` : ''}`, { role: 'hod' })
    },
    mailLogs: () => req<MailLog[]>('/api/hod/mail-logs', { role: 'hod' }),
    config: () => req<{ studentEmails: string[]; hodEmail: string; timezone: string }>('/api/hod/config', { role: 'hod' }),
  },
}
