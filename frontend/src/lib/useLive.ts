import { useCallback, useEffect, useState } from 'react'
import { api } from './api'
import type { LiveResponse } from './types'

export function useLive(params: Record<string, string> = {}) {
  const [data, setData] = useState<LiveResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const key = JSON.stringify(params)

  const load = useCallback(async () => {
    setLoading(true); setError('')
    try { setData(await api.live(JSON.parse(key))) }
    catch (e) { setError((e as Error).message) }
    finally { setLoading(false) }
  }, [key])

  useEffect(() => { load() }, [load])
  return { data, loading, error, reload: load }
}
