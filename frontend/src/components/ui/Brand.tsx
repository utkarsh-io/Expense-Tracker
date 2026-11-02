import { Link } from 'react-router-dom'

export function Brand({ compact = false }: { compact?: boolean }) {
  return (
    <Link className={`brand${compact ? ' brand-compact' : ''}`} to="/" aria-label="Hisab home">
      <span className="brand-mark">H</span>
      <span>hisab</span>
    </Link>
  )
}
