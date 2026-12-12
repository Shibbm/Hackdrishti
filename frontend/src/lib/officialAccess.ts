// Official website access gate (HackDrishti, by Shivam Singh Chauhan).
// The official registration link of a hackathon is only revealed after the
// student has submitted the HackDrishti tracking form for that hackathon.
// The unlocked link is the one returned by the backend in the registration
// response, and is remembered per hackathon in this browser so a student who
// already registered does not get locked out again on reload.

const KEY = (hackathonId: string) => `hd_official_unlocked_${hackathonId}`

export function getUnlockedOfficialUrl(hackathonId: string): string {
  if (!hackathonId) return ''
  try { return localStorage.getItem(KEY(hackathonId)) || '' } catch { return '' }
}

export function saveUnlockedOfficialUrl(hackathonId: string, url: string) {
  if (!hackathonId || !url) return
  try { localStorage.setItem(KEY(hackathonId), url) } catch { /* storage blocked: unlock lasts for this page only */ }
}

export const OFFICIAL_LOCK_NOTE =
  'To visit the official website and register for the event, filling out this form is mandatory.'
