import { useState } from 'react'
import { useParams, useNavigate, Link } from 'react-router-dom'
import { Trash2 } from 'lucide-react'
import { api, type Expense, type GroupDetail } from '../../api'
import { useAsync } from '../../hooks'
import { formatDate, formatMoney, categoryIcons } from '../../presenters'
import { Avatar } from '../../components/ui/Avatar'
import { AppLayout } from '../../components/layout/AppLayout'
import { BackHeader } from '../../components/ui/BackHeader'
import { StatusView } from '../../components/ui/StatusView'
import { ErrorMessage } from '../../components/ui/ErrorMessage'
import { AttachmentGallery } from './components/AttachmentGallery'
import { useAuth } from '../../auth'

export function ExpenseDetailPage() {
  const { expenseId = '', groupId = '' } = useParams()
  const navigate = useNavigate()
  const { user } = useAuth()
  const [mutationError, setMutationError] = useState<string | null>(null)

  const state = useAsync(async () => {
    const [group, expense, attachments] = await Promise.all([
      api.getGroup(groupId),
      api.getExpense(groupId, expenseId),
      api.listAttachments(groupId, 'expense', expenseId),
    ])
    return { group, expense, attachments }
  }, [groupId, expenseId])

  const remove = async () => {
    if (!window.confirm('Delete this expense?')) return
    try {
      await api.deleteExpense(groupId, expenseId)
      navigate(`/groups/${groupId}`)
    } catch (error) {
      setMutationError(error instanceof Error ? error.message : 'Could not delete the expense.')
    }
  }

  const type = state.data?.expense.transaction_type ?? 'expense'

  return (
    <AppLayout nav={false}>
      <BackHeader
        title={type === 'income' ? 'Income details' : 'Expense details'}
        action={
          <Link
            className="text-button"
            to={`/groups/${groupId}/transactions/new?type=${type}&edit=${expenseId}`}
          >
            Edit
          </Link>
        }
      />
      <StatusView loading={state.loading} error={state.error} onRetry={state.reload}>
        {state.data && (
          <>
            <ExpenseDetails group={state.data.group} expense={state.data.expense} />
            <AttachmentGallery attachments={state.data.attachments}
              onUpload={user && (user.id === state.data.expense.created_by_user_id || state.data.group.current_user_role === 'owner') ? async file => { await api.uploadAttachment(groupId, 'expense', expenseId, file); state.reload() } : undefined}
              onDelete={user && (user.id === state.data.expense.created_by_user_id || state.data.group.current_user_role === 'owner') ? async id => { await api.deleteAttachment(groupId, 'expense', expenseId, id); state.reload() } : undefined}
            />
          </>
        )}
      </StatusView>
      <ErrorMessage error={mutationError} />
      {state.data && (
        <button className="danger-button full-button" type="button" onClick={remove}>
          <Trash2 size={17} /> Delete {type}
        </button>
      )}
    </AppLayout>
  )
}

function ExpenseDetails({ group, expense }: { group: GroupDetail; expense: Expense }) {
  const payer = group.members.find((member) => member.user_id === expense.paid_by_user_id)
  const income = expense.transaction_type === 'income'

  return (
    <>
      <section className="detail-hero">
        <span>{categoryIcons[expense.category]}</span>
        <p className="eyebrow">
          {expense.transaction_type} · {expense.category}
        </p>
        <h1>{expense.description}</h1>
        <p>{formatDate(expense.expense_date)}</p>
        <strong className={income ? 'positive-text' : ''}>
          {income ? '+' : ''}
          {formatMoney(expense.amount_minor, expense.currency_code)}
        </strong>
      </section>

      <section className="detail-section">
        <h2>{income ? 'Received by' : 'Paid by'}</h2>
        <article className="person-amount-card">
          {payer && <Avatar person={payer} size="lg" />}
          <span className="person-amount-copy">
            <b>{payer?.display_name ?? 'Unknown member'}</b>
            <small>{income ? 'Received for the group' : 'Paid for the group'}</small>
          </span>
          <strong>{formatMoney(expense.amount_minor, expense.currency_code)}</strong>
        </article>
      </section>

      <section className="detail-section">
        <div className="section-title compact">
          <h2>Split between</h2>
          <span>
            {expense.splits.length} people · {expense.split_type}
          </span>
        </div>
        <div className="split-list">
          {expense.splits.map((share) => {
            const member = group.members.find((item) => item.user_id === share.user_id)
            return (
              <article key={share.user_id}>
                {member && <Avatar person={member} />}
                <span className="split-person-copy">
                  <b>{member?.display_name ?? 'Former member'}</b>
                  <small>{income ? 'income share' : `${expense.split_type} split`}</small>
                </span>
                <strong>{formatMoney(share.amount_minor, expense.currency_code)}</strong>
              </article>
            )
          })}
        </div>
      </section>
    </>
  )
}
