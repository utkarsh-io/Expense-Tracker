import type { CSSProperties } from 'react'
import { colorForId } from '../../presenters'

export type Person = {
  user_id?: string
  id?: string
  display_name: string
  avatar_initials: string
  avatar_url: string | null
}

export function Avatar({ person, size = 'md' }: { person: Person; size?: 'sm' | 'md' | 'lg' }) {
  const id = person.user_id ?? person.id ?? person.display_name
  return person.avatar_url ? (
    <img className={`avatar avatar-${size}`} src={person.avatar_url} alt={person.display_name} />
  ) : (
    <span
      className={`avatar avatar-${size}`}
      style={{ '--avatar': colorForId(id) } as CSSProperties}
    >
      {person.avatar_initials}
    </span>
  )
}
