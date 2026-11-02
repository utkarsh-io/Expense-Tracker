import type { ReactNode } from 'react'
import { CircleDollarSign } from 'lucide-react'

export function StatusView({
  loading,
  error,
  onRetry,
  empty,
  children,
}: {
  loading: boolean
  error: string | null
  onRetry: () => void
  empty?: boolean
  children: ReactNode
}) {
  if (loading) {
    return (
      <div className="content-status">
        <span className="loading-spinner" />
        <p>Loading…</p>
      </div>
    )
  }
  if (error) {
    return (
      <div className="content-status error">
        <strong>Couldn’t load this page</strong>
        <p>{error}</p>
        <button className="secondary-button" type="button" onClick={onRetry}>
          Try again
        </button>
      </div>
    )
  }
  if (empty) {
    return (
      <div className="empty-state">
        <CircleDollarSign size={32} />
        <h3>Nothing here yet</h3>
        <p>Create the first item to get started.</p>
      </div>
    )
  }
  return <>{children}</>
}
