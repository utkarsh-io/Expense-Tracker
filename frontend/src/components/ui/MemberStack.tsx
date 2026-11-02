import type { GroupMember } from '../../api'
import { Avatar } from './Avatar'

export function MemberStack({ members }: { members: GroupMember[] }) {
  return (
    <span className="member-stack">
      {members.slice(0, 4).map((member) => (
        <Avatar person={member} size="sm" key={member.user_id} />
      ))}
    </span>
  )
}
