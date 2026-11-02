import { Link } from 'react-router-dom'
import { ArrowUpRight, Users } from 'lucide-react'
import { api, type Group, type GroupSummary, type GroupDetail } from '../../../api'
import { formatMoney, groupIcons } from '../../../presenters'
import { groupCoverNames, groupCovers } from '../../../covers'
import { MemberStack } from '../../../components/ui/MemberStack'
import { getCachedData, setCachedData } from '../../../hooks'

export function GroupCard({
  group,
  summary,
}: {
  group: Group | GroupDetail
  summary?: GroupSummary
}) {
  const coverImg = groupCovers[group.icon_key] || groupCovers.default
  const net = summary ? summary.current_user.net_balance_minor : 0
  const members = 'members' in group ? group.members : []
  const memberCount = summary?.member_count ?? (members.length > 0 ? members.length : 1)

  // Prefetch group details and expenses on hover/touch so clicking opens in 0ms
  const prefetch = () => {
    const key = `group-${group.id}`
    if (!getCachedData(key)) {
      Promise.all([
        api.getGroup(group.id),
        api.summary(group.id),
        api.listExpenses(group.id),
      ])
        .then(([detail, sum, exp]) => {
          setCachedData(key, { group: detail, summary: sum })
          setCachedData(`expenses-${group.id}--`, exp)
        })
        .catch(() => {})
    }
  }

  return (
    <Link
      className="group-card"
      to={`/groups/${group.id}`}
      key={group.id}
      onMouseEnter={prefetch}
      onTouchStart={prefetch}
    >
      <div className="group-card-cover">
        <img src={coverImg} alt={group.name} loading="lazy" />
        <span className="group-card-tag">
          {groupIcons[group.icon_key]} {groupCoverNames[group.icon_key] || 'Group'}
        </span>
      </div>

      <div className="group-card-body">
        <div className="group-card-header">
          <div className="group-card-title-group">
            <b className="group-card-title">{group.name}</b>
            <small className="group-card-desc">
              {group.description || `${memberCount} ${memberCount === 1 ? 'member' : 'members'} · ${group.currency_code}`}
            </small>
          </div>
          <span className="group-card-arrow">
            <ArrowUpRight size={17} />
          </span>
        </div>

        <div className="group-card-footer">
          <div>
            <span className="group-card-balance-sub">
              {net >= 0 ? 'You are owed' : 'You owe'}
            </span>
            <div className={`group-card-balance ${net >= 0 ? 'positive-text' : 'negative-text'}`}>
              {net > 0 ? '+' : ''}
              {formatMoney(net, group.currency_code)}
            </div>
          </div>

          {members.length > 0 ? (
            <MemberStack members={members} />
          ) : (
            <span className="group-card-member-pill">
              <Users size={12} />
              <span>{memberCount}</span>
            </span>
          )}
        </div>
      </div>
    </Link>
  )
}
