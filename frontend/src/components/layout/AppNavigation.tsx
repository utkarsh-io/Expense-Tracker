import { NavLink } from 'react-router-dom'
import {
  UsersRound,
  Zap,
  ChartNoAxesColumnIncreasing,
  UserRound,
} from 'lucide-react'

export const navItems = [
  { to: '/', label: 'Overview', icon: ChartNoAxesColumnIncreasing },
  { to: '/groups', label: 'Groups', icon: UsersRound },
  { to: '/activity', label: 'Activity', icon: Zap },
  { to: '/profile', label: 'Profile', icon: UserRound },
]

export function AppNavigation() {
  return (
    <nav className="app-nav" aria-label="Main navigation">
      {navItems.map(({ to, label, icon: Icon }) => (
        <NavLink
          className={({ isActive }) => `nav-item${isActive ? ' active' : ''}`}
          to={to}
          key={to}
          end={to === '/'}
        >
          <Icon size={20} strokeWidth={2.1} />
          <span>{label}</span>
        </NavLink>
      ))}
    </nav>
  )
}
