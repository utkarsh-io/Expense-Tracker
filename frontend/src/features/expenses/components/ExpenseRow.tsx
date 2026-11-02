import { Link } from 'react-router-dom'
import { ChevronRight } from 'lucide-react'
import type { Expense, GroupDetail } from '../../../api'
import { categoryIcons, formatMoney } from '../../../presenters'

export function ExpenseRow({ expense, group }: { expense: Expense; group: GroupDetail }) {
  const payer = group.members.find((member) => member.user_id === expense.paid_by_user_id)
  const income = expense.transaction_type === 'income'
  return (
    <Link className={`transaction-row${income ? ' income' : ''}`} to={`/groups/${group.id}/expenses/${expense.id}`}>
      <span className="transaction-icon">{categoryIcons[expense.category] || '🧾'}</span>
      <span className="transaction-copy">
        <b>{expense.description}</b>
        <small>
          <span className="transaction-category">{expense.category.replace('_', ' ')} · </span>
          {income ? 'Received by' : 'Paid by'} <strong>{payer?.display_name ?? 'Unknown'}</strong>
        </small>
      </span>
      <b className="transaction-amount">
        {income ? '+' : ''}
        {formatMoney(expense.amount_minor, expense.currency_code)}
      </b>
      <ChevronRight className="chevron" size={18} />
    </Link>
  )
}
