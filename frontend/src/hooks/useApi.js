import { useState, useEffect, useCallback, useRef } from 'react'

export class ApiError extends Error {
  constructor(status, detail) {
    super(detail)
    this.status = status
  }
}

async function fetchJSON(path, signal) {
  const res = await fetch(`/api${path}`, { signal })
  let body = null
  try { body = await res.json() } catch { /* non-JSON error page */ }
  if (!res.ok) throw new ApiError(res.status, body?.detail || `${res.status} ${res.statusText}`)
  return body
}

// Fetch `path` and re-fetch every `refreshMs` while the tab is visible.
// A null path disables the request (used for panels that wait on a selection).
export function useApi(path, refreshMs = null) {
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(path != null)
  const ctrl = useRef(null)

  const load = useCallback(async () => {
    if (path == null) return
    ctrl.current?.abort()
    const c = new AbortController()
    ctrl.current = c
    try {
      const result = await fetchJSON(path, c.signal)
      setData(result)
      setError(null)
    } catch (e) {
      if (e.name !== 'AbortError') setError(e)
    } finally {
      if (!c.signal.aborted) setLoading(false)
    }
  }, [path])

  useEffect(() => {
    setLoading(path != null)
    setData(null)
    setError(null)
    load()
    if (!refreshMs) return () => ctrl.current?.abort()
    const id = setInterval(() => { if (!document.hidden) load() }, refreshMs)
    return () => { clearInterval(id); ctrl.current?.abort() }
  }, [load, refreshMs, path])

  return { data, error, loading, refresh: load }
}
