import { useCallback, useEffect, useState } from 'react'
import { internshipsApi, type InternshipFilters, type InternshipResponse } from './internships'

const RETRY_MS = 8000

// Loads the list for the given filters. While the list is empty (first scrape running,
// server waking up, or nothing matching yet) it asks again every few seconds.
export function useInternships(filters: InternshipFilters) {
  const [data, setData] = useState<InternshipResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [turn, setTurn] = useState(0)
  const key = JSON.stringify(filters)

  useEffect(() => {
    let cancelled = false
    let timer = 0
    setLoading(true)
    const wait = window.setTimeout(async () => {
      let again = true
      try {
        const r = await internshipsApi.list(JSON.parse(key))
        if (cancelled) return
        setData(r); setError('')
        again = r.internships.length === 0
      } catch (e) {
        if (cancelled) return
        setError((e as Error).message)
      }
      setLoading(false)
      if (again) timer = window.setTimeout(() => setTurn((t) => t + 1), RETRY_MS)
    }, 300)
    return () => { cancelled = true; clearTimeout(wait); clearTimeout(timer) }
  }, [key, turn])

  const reload = useCallback(() => setTurn((t) => t + 1), [])
  return { data, loading, error, reload }
}
