import { type DependencyList, useCallback, useEffect, useState } from 'react'
import { onApiMutation } from './api'

interface CacheEntry<T> {
  data: T
  timestamp: number
}

const memoryCache = new Map<string, CacheEntry<unknown>>()

/**
 * Invalidate cached items by key prefix, RegExp pattern, or clear all if no argument.
 */
export function invalidateCache(pattern?: string | RegExp) {
  if (!pattern) {
    memoryCache.clear()
    return
  }
  for (const key of memoryCache.keys()) {
    if (typeof pattern === 'string') {
      if (key === pattern || key.startsWith(pattern)) {
        memoryCache.delete(key)
      }
    } else if (pattern.test(key)) {
      memoryCache.delete(key)
    }
  }
}

/**
 * Manually update the cache (e.g. for optimistic updates).
 */
export function setCachedData<T>(key: string, data: T) {
  memoryCache.set(key, { data, timestamp: Date.now() })
}

/**
 * Retrieve cached data synchronously if available.
 */
export function getCachedData<T>(key: string): T | undefined {
  const entry = memoryCache.get(key)
  return entry ? (entry.data as T) : undefined
}

// Invalidate memory cache whenever a backend mutation (POST/PATCH/DELETE) succeeds
onApiMutation(() => {
  invalidateCache()
})

export function useAsync<T>(
  loader: () => Promise<T>,
  dependencies: DependencyList,
  cacheKey?: string,
  options?: { maxAgeMs?: number },
) {
  const maxAge = options?.maxAgeMs ?? 180_000 // 3 minutes fresh window

  // Check if we already have valid cached data
  const cachedEntry = cacheKey ? (memoryCache.get(cacheKey) as CacheEntry<T> | undefined) : undefined
  const hasCachedData = cachedEntry !== undefined

  const [data, setData] = useState<T | null>(() => {
    if (hasCachedData && cachedEntry) {
      return cachedEntry.data
    }
    return null
  })

  // If we already have cached data in memory, never block the UI with a full loading spinner!
  const [loading, setLoading] = useState<boolean>(!hasCachedData)
  const [error, setError] = useState<string | null>(null)
  const [version, setVersion] = useState(0)

  const reload = useCallback(() => {
    if (cacheKey) {
      memoryCache.delete(cacheKey)
    }
    setVersion((v) => v + 1)
  }, [cacheKey])

  useEffect(() => {
    let active = true

    const currentEntry = cacheKey ? (memoryCache.get(cacheKey) as CacheEntry<T> | undefined) : undefined
    const hasData = currentEntry !== undefined
    const isFresh = currentEntry && Date.now() - currentEntry.timestamp < maxAge

    // If data is very fresh (e.g. within maxAge), skip redundant background fetch
    if (isFresh && currentEntry.data !== undefined) {
      setLoading(false)
      return
    }

    // Only set loading if there is no data to display on screen
    if (!hasData) {
      setLoading(true)
    }
    setError(null)

    loader()
      .then((value) => {
        if (!active) return
        if (cacheKey) {
          memoryCache.set(cacheKey, { data: value, timestamp: Date.now() })
        }
        setData(value)
      })
      .catch((reason: unknown) => {
        if (!active) return
        // If there was no cached data, display the error in the UI
        if (!hasData) {
          setError(reason instanceof Error ? reason.message : 'Something went wrong.')
        } else {
          // Keep existing cached data visible, log background refresh error
          console.warn('Background refresh error:', reason)
        }
      })
      .finally(() => {
        if (active) {
          setLoading(false)
        }
      })

    return () => {
      active = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...dependencies, version, cacheKey])

  const setManualData = useCallback(
    (updater: T | ((prev: T | null) => T)) => {
      setData((prev) => {
        const next = typeof updater === 'function' ? (updater as (p: T | null) => T)(prev) : updater
        if (cacheKey) {
          memoryCache.set(cacheKey, { data: next, timestamp: Date.now() })
        }
        return next
      })
    },
    [cacheKey],
  )

  return { data, error, loading, reload, setData: setManualData }
}
