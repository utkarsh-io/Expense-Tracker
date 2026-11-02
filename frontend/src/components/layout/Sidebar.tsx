import { Link, NavLink } from 'react-router-dom'
import {
  ChartNoAxesColumnIncreasing,
  UsersRound,
  Zap,
  UserRound,
  Plus,
} from 'lucide-react'
import { useAuth } from '../../auth'
import { useAsync, getCachedData, setCachedData } from '../../hooks'
import { api } from '../../api'
import { Brand } from '../ui/Brand'

const NAV_ITEMS = [
  { to: '/', label: 'Overview', icon: ChartNoAxesColumnIncreasing, end: true },
  { to: '/groups', label: 'Groups', icon: UsersRound, end: false },
  { to: '/activity', label: 'Activity', icon: Zap, end: false },
  { to: '/profile', label: 'Profile', icon: UserRound, end: false },
]

// Warm colour palette for group indicator dots
const DOT_PALETTE = [
  '#C0402A', // terracotta
  '#1E824C', // sage
  '#2563EB', // blue
  '#D97706', // amber
  '#7C3AED', // violet
  '#DB2777', // pink
  '#0891B2', // cyan
]

function dotColor(index: number) {
  return DOT_PALETTE[index % DOT_PALETTE.length]
}

export function Sidebar() {
  const { user } = useAuth()
  const groups = useAsync(() => api.listGroups(), [], 'groups-list')

  const prefetchGroup = (groupId: string) => {
    const key = `group-${groupId}`
    if (!getCachedData(key)) {
      Promise.all([
        api.getGroup(groupId),
        api.summary(groupId),
        api.listExpenses(groupId),
      ])
        .then(([detail, sum, exp]) => {
          setCachedData(key, { group: detail, summary: sum })
          setCachedData(`expenses-${groupId}--`, exp)
        })
        .catch(() => {})
    }
  }

  const initials = (user?.display_name ?? '?')
    .split(' ')
    .map((w) => w[0])
    .join('')
    .toUpperCase()
    .slice(0, 2)

  return (
    <aside className="app-sidebar" aria-label="Sidebar navigation">
      {/* ─── Brand ────────────────────────────── */}
      <div className="sidebar-brand">
        <Brand compact />
      </div>

      {/* ─── Primary nav ──────────────────────── */}
      <nav className="sidebar-nav">
        {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
          <NavLink
            key={to}
            to={to}
            end={end}
            className={({ isActive }) =>
              `sidebar-nav-item${isActive ? ' sidebar-nav-item--active' : ''}`
            }
          >
            <Icon size={18} strokeWidth={2} />
            <span>{label}</span>
          </NavLink>
        ))}
      </nav>

      {/* ─── Groups list ──────────────────────── */}
      {(groups.data?.length ?? 0) > 0 && (
        <div className="sidebar-groups">
          <div className="sidebar-groups-header">
            <span>Your groups</span>
            <Link to="/groups/new" className="sidebar-add-btn" title="New group" aria-label="Create a new group">
              <Plus size={13} />
            </Link>
          </div>

          <div className="sidebar-groups-list">
            {(groups.data ?? []).slice(0, 9).map((group, i) => (
              <NavLink
                key={group.id}
                to={`/groups/${group.id}`}
                onMouseEnter={() => prefetchGroup(group.id)}
                onTouchStart={() => prefetchGroup(group.id)}
                className={({ isActive }) =>
                  `sidebar-group-item${isActive ? ' sidebar-group-item--active' : ''}`
                }
              >
                <span
                  className="sidebar-group-dot"
                  style={{ background: dotColor(i) }}
                />
                <span className="sidebar-group-name">{group.name}</span>
              </NavLink>
            ))}
          </div>
        </div>
      )}

      {/* ─── Spacer ───────────────────────────── */}
      <div className="sidebar-spacer" />

      {/* ─── User profile footer ──────────────── */}
      <Link to="/profile" className="sidebar-user-footer">
        <div className="sidebar-user-avatar">
          {user?.avatar_url ? (
            <img src={user.avatar_url} alt="" />
          ) : (
            <span>{initials}</span>
          )}
        </div>
        <div className="sidebar-user-text">
          <span className="sidebar-user-name">{user?.display_name}</span>
          <span className="sidebar-user-email">{user?.email}</span>
        </div>
      </Link>
    </aside>
  )
}
