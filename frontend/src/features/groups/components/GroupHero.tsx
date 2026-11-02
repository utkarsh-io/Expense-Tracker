import type { GroupDetail } from '../../../api'
import { groupColors, groupIcons } from '../../../presenters'
import { groupCovers } from '../../../covers'
import { MemberStack } from '../../../components/ui/MemberStack'

export function GroupHero({ group }: { group: GroupDetail }) {
  const coverImg = groupCovers[group.icon_key] || groupCovers.default
  return (
    <section className="group-hero">
      <div className="group-hero-banner">
        <img src={coverImg} alt="" />
      </div>
      <div className="group-hero-content">
        <span className="group-hero-icon" style={{ background: groupColors[group.icon_key] }} aria-hidden="true">
          {groupIcons[group.icon_key]}
        </span>
        <div className="group-hero-copy">
          <h1>{group.name}</h1>
          <p className="group-hero-meta">
            <span>Shared by {group.members.length} {group.members.length === 1 ? 'person' : 'people'}</span>
            <span aria-hidden="true">·</span>
            <span>Currency: {group.currency_code}</span>
          </p>
          {group.description && <p className="group-hero-description">{group.description}</p>}
        </div>
        <MemberStack members={group.members} />
      </div>
    </section>
  )
}
