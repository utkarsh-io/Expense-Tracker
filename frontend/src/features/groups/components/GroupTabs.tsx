import { Link } from 'react-router-dom'

export function GroupTabs({ active, groupId }: { active: 'expenses' | 'balances'; groupId: string }) {
  return (
    <div className="segmented tabs-2">
      <Link className={active === 'expenses' ? 'selected' : ''} to={`/groups/${groupId}`}>
        Expenses
      </Link>
      <Link className={active === 'balances' ? 'selected' : ''} to={`/groups/${groupId}/balances`}>
        Balances
      </Link>
    </div>
  )
}
