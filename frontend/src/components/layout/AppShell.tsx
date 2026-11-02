import { Outlet, useLocation } from 'react-router-dom'
import { ProtectedRoute } from '../../auth'
import { AppNavigation } from './AppNavigation'
import { Sidebar } from './Sidebar'

/**
 * Unified persistent shell for all authenticated pages.
 * - On desktop (≥ 820px): Sidebar stays permanently mounted on the left.
 * - On mobile (< 820px): Bottom navigation is visible on main tabs, and hidden on detail pages.
 * - Switching between groups, tabs, or detail views NEVER unmounts the shell or sidebar,
 *   achieving true instant 0ms SPA transitions with zero layout jumps.
 */
export function AppShellLayout() {
  const location = useLocation()
  const path = location.pathname
  const isMainTab = ['/', '/overview', '/groups', '/activity', '/profile', '/requests'].includes(path)
  const isWide = path === '/' || path === '/groups'

  return (
    <ProtectedRoute>
      <div className="app-layout">
        {/* Desktop sidebar — stays permanently mounted */}
        <Sidebar />

        {/* Content area */}
        <div className={`app-main-area${!isMainTab ? ' no-bottom-nav' : ''}`}>
          <main className={`page-content${isWide ? ' page-wide' : ''}`}>
            <Outlet />
          </main>

          {/* Mobile bottom nav — only on top-level tabs */}
          {isMainTab && <AppNavigation />}
        </div>
      </div>
    </ProtectedRoute>
  )
}

// Backward compatibility exports
export const MainTabShell = AppShellLayout
export const DetailShell = AppShellLayout
