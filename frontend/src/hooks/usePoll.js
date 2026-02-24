/**
 * usePoll — polls a fetch function at a given interval.
 *
 * Design: Uses cleanup on unmount to prevent memory leaks.
 * Errors are captured in state, not thrown.
 *
 * @param {Function} fetchFn - async function that returns data
 * @param {number} intervalMs - polling interval in milliseconds
 * @param {boolean} enabled - whether polling is active
 */

import { useState, useEffect, useRef, useCallback } from 'react'

export function usePoll(fetchFn, intervalMs = 2000, enabled = true) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const timerRef = useRef(null)
  const mountedRef = useRef(true)

  const fetch_ = useCallback(async () => {
    try {
      const result = await fetchFn()
      if (mountedRef.current) {
        setData(result)
        setError(null)
        setLoading(false)
      }
    } catch (err) {
      if (mountedRef.current) {
        setError(err.message)
        setLoading(false)
      }
    }
  }, [fetchFn])

  useEffect(() => {
    mountedRef.current = true

    if (!enabled) {
      setLoading(false)
      return
    }

    fetch_() // immediate first fetch
    timerRef.current = setInterval(fetch_, intervalMs)

    return () => {
      mountedRef.current = false
      clearInterval(timerRef.current)
    }
  }, [fetch_, intervalMs, enabled])

  const refresh = useCallback(() => fetch_(), [fetch_])

  return { data, loading, error, refresh }
}
