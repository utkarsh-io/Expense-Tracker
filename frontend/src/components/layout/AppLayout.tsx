import type { ReactNode } from 'react'

/**
 * AppLayout legacy compatibility wrapper.
 * The outer app shell and persistent navigation are now handled at the router level
 * so that navigation between tabs is instantaneous without DOM teardown or navbar flicker.
 */
export function AppLayout({
  children,
}: {
  children: ReactNode
  nav?: boolean
  wide?: boolean
}) {
  return <>{children}</>
}
