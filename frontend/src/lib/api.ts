import type { Hackathon, LiveResponse, MailLog, Registration, Role, Selection } from './types'

const BASE = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '')

export const keyStore = {
  get: (role: Role) => localStorage.getItem(`hr_${role}_key`) || '',
  set: (role: Role, k: string) => localStorage.setItem(`hr_${role}_key`, k),
  clear: (role: Role) => localStorage.removeItem(`hr_${role}_key`),
}

async function req<T>(path: string, opts: RequestInit & { role?: Role } = {}): Promise<T> {
  const { role, ...init } = opts
  const headers: Record<string, string> = { 'Content-Type': 'application/json' }
  if (role) headers['x-access-key'] = keyStore.get(role)
  const res = await fetch(`${BASE}${path}`, { ...init, headers: { ...headers, ...(init.headers as Record<string, string>) } })
  const body = await res.json().catch(() => ({}))
  if (!res.ok) throw new Error(body.error || `Request failed (${res.status})`)
  return body as T
}

const post = (body?: unknown) => ({ method: 'POST', body: body ? JSON.stringify(body) : undefined })

export const api = {
  live: (params: Record<string, string> = {}) => {
    const q = new URLSearchParams(Object.entries(params).filter(([, v]) => v)).toString()
    return req<LiveResponse>(`/api/hackathons/live${q ? `?${q}` : ''}`)
  },
  hackathon: (id: string) => req<Hackathon>(`/api/hackathons/${id}`),
  refresh: () => req<{ total: number }>('/api/hackathons/refresh', post()),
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
