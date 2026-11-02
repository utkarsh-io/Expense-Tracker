import type { ReactNode } from 'react'
import { ArrowLeft } from 'lucide-react'
import { useNavigate } from 'react-router-dom'

export function BackHeader({
  title,
  action,
  fallback = '/',
}: {
  title?: string
  action?: ReactNode
  fallback?: string
}) {
  const navigate = useNavigate()
  return (
    <header className="back-header">
      <button
        className="icon-button"
        type="button"
        onClick={() => (window.history.length > 1 ? navigate(-1) : navigate(fallback))}
        aria-label="Go back"
      >
        <ArrowLeft size={18} />
      </button>
      {title && <strong>{title}</strong>}
      <span className="header-action">{action}</span>
    </header>
  )
}
