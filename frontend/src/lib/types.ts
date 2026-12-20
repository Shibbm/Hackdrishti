export type Source = 'Devpost' | 'DoraHacks' | 'Unstop' | 'HackerEarth' | 'MLH' | 'Devfolio' | 'Meetup' | 'Official Site'

export interface Hackathon {
  _id: string
  externalId: string
  source: Source
  title: string
  organizer?: string | null
  prize?: string | null
  startDate?: string | null
  deadline?: string | null
  mode?: 'Online' | 'Offline' | 'Hybrid' | null
  location?: string | null
  sourceUrl: string
  image?: string | null
  themes?: string[]
  participants?: number | null
  description?: string | null
  status: 'ongoing' | 'upcoming'
  endingSoon: boolean
  hackathonId?: string
}

export interface SourceReport { ok: boolean; count: number; fetched?: number; error?: string }

export interface LiveResponse {
  fetchedAt: string | null
  sources: Record<string, SourceReport>
  counts: { all: number; ongoing: number; upcoming: number; endingSoon: number }
  total: number
  message?: string
  hackathons: Hackathon[]
}

export interface Selection {
  _id: string
  hackathons: Hackathon[]
  adminNote?: string
  hodNote?: string
  status: 'pending' | 'approved' | 'rejected' | 'superseded'
  schedule: { days: string[]; time: string; timezone: string }
  approvedAt?: string
  rejectedAt?: string
  lastSentAt?: string
  sendCount: number
  createdAt: string
}

export interface Registration {
  _id: string
  fullName: string
  rollNo: string
  branch: string
  section: string
  collegeEmail: string
  hackathon: { title: string; source: string; sourceUrl: string; deadline?: string }
  createdAt: string
}

export interface MailLog {
  _id: string
  type: 'scheduled' | 'test' | 'hod-notify'
  to: string[]
  subject: string
  status: 'sent' | 'failed' | 'skipped'
  error?: string
  hackathonCount?: number
  createdAt: string
}

export type Role = 'admin' | 'hod'
