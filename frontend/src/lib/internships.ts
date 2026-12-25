// Types and API calls of the Internships module.
import { req } from './api'

export const DOMAINS = ['Software Dev', 'Web Dev', 'AI/ML', 'Data Science', 'Cyber Security', 'UI/UX Design', 'Marketing/Business/HR', 'Core/Electronics', 'Research/Govt']

export interface Internship {
  _id: string
  externalId: string
  title: string
  company: string
  domain: string
  location: string
  work_mode: 'Remote' | 'Hybrid' | 'Onsite'
  stipend: string
  duration: string
  apply_by: string | null
  skills: string[]
  eligibility: string
  apply_link: string
  source: string
  posted_date: string | null
  status: 'ongoing' | 'upcoming' | 'closing_soon'
  logo?: string | null
}

export interface InternshipSource { ok: boolean; count: number; error?: string; note?: string }

export interface InternshipResponse {
  count: number
  total: number
  domains: Record<string, number>
  sources: Record<string, InternshipSource>
  fetchedAt: string | null
  refreshing: boolean
  internships: Internship[]
}

export type InternshipFilters = { domain: string; mode: string; stipend_min: number; location: string; search: string }
export const NO_FILTERS: InternshipFilters = { domain: '', mode: '', stipend_min: 0, location: '', search: '' }

export interface InternshipSelection extends Omit<Internship, 'status'> {
  internshipId: string
  batchId: string
  status: 'pending' | 'approved' | 'rejected' | 'superseded'
  adminNote?: string | null
  hodNote?: string | null
  sendCount: number
  lastSentAt?: string
  createdAt: string
}

export interface InternshipApplication {
  _id: string
  fullName: string
  rollNo: string
  branch: string
  section: string
  collegeEmail: string
  internship: Pick<Internship, 'title' | 'company' | 'domain' | 'source' | 'apply_link'>
  createdAt: string
}

const post = (body?: unknown) => ({ method: 'POST', body: body ? JSON.stringify(body) : undefined })

export const internshipsApi = {
  list: (f: InternshipFilters) => {
    const q = new URLSearchParams(Object.entries(f).filter(([, v]) => v).map(([k, v]) => [k, String(v)])).toString()
    return req<InternshipResponse>(`/api/internships${q ? `?${q}` : ''}`)
  },
  refresh: () => req<{ status: string; message: string }>('/api/internships/refresh'),
  apply: (data: Record<string, string>) => req<InternshipApplication>('/api/internships/apply', post(data)),
  adminSelections: () => req<InternshipSelection[]>('/api/admin/internship-selections', { role: 'admin' }),
  select: (ids: string[], note?: string) => req<{ count: number }>('/api/admin/select-internships', { ...post({ ids, note }), role: 'admin' }),
  hodSelections: () => req<InternshipSelection[]>('/api/hod/internship-selections', { role: 'hod' }),
  decide: (ids: string[], action: 'approve' | 'reject') => req<{ count: number }>('/api/hod/approve-internships', { ...post({ ids, action }), role: 'hod' }),
  testMail: () => req<{ status: string; to?: string[]; reason?: string }>('/api/hod/internships/test-mail', { ...post(), role: 'hod' }),
  applications: (q = '') => req<InternshipApplication[]>(`/api/hod/internship-applications${q ? `?q=${encodeURIComponent(q)}` : ''}`, { role: 'hod' }),
}
