import { useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { MoreHorizontal, Plus, Settings2, Search, CircleDollarSign, ChevronRight } from 'lucide-react'
import { api, type Expense, type ExpenseCategory, type GroupDetail, type GroupSummary, type MemberBalance } from '../../api'
import { useAsync, setCachedData } from '../../hooks'
import { formatMoney } from '../../presenters'
import { Avatar } from '../../components/ui/Avatar'
import { AppLayout } from '../../components/layout/AppLayout'
import { BackHeader } from '../../components/ui/BackHeader'
import { StatusView } from '../../components/ui/StatusView'
import { GroupHero } from './components/GroupHero'
import { GroupTabs } from './components/GroupTabs'
import { ExpenseRow } from '../expenses/components/ExpenseRow'

function expensesByDate(expenses: Expense[]) {
  const days = new Map<string, Expense[]>()
  for (const expense of expenses) {
    const day = days.get(expense.expense_date) ?? []
    day.push(expense)
    days.set(expense.expense_date, day)
  }
  return [...days].sort(([a], [b]) => b.localeCompare(a))
}

function displayDate(date: string) {
  const [year, month, day] = date.split('-').map(Number)
  return new Intl.DateTimeFormat('en-IN', { day: 'numeric', month: 'long', year: 'numeric' })
    .format(new Date(year, month - 1, day))
}

export function GroupDetailPage({ view }: { view: 'expenses' | 'balances' }) {
  const { groupId = '' } = useParams()
  const state = useAsync(async () => {
    // Run recurring processing non-blocking in background
    api.processRecurring(groupId).catch(() => {})
    const [group, summary, initialExpenses] = await Promise.all([
      api.getGroup(groupId),
      api.summary(groupId),
      api.listExpenses(groupId),
    ])
    // Seed initial expenses cache so ExpensesView loads instantly
    setCachedData(`expenses-${groupId}--`, initialExpenses)
    return { group, summary }
  }, [groupId], `group-${groupId}`)

  return (
    <AppLayout nav={false}>
      <div className="group-detail-page">
        <BackHeader
          action={
            <Link className="icon-button" to={`/groups/${groupId}/settings`} aria-label="Group settings">
              <MoreHorizontal size={18} />
            </Link>
          }
        />
        <StatusView loading={state.loading} error={state.error} onRetry={state.reload}>
          {state.data && (
            <>
              <GroupHero group={state.data.group} />
              <GroupTabs active={view} groupId={groupId} />
              {view === 'expenses' ? (
                <ExpensesView group={state.data.group} summary={state.data.summary} />
              ) : (
                <BalancesView group={state.data.group} summary={state.data.summary} />
              )}
            </>
          )}
        </StatusView>
      </div>
    </AppLayout>
  )
}

function ExpensesView({ group, summary }: { group: GroupDetail; summary: GroupSummary }) {
  const [filtersOpen, setFiltersOpen] = useState(false)
  const [query, setQuery] = useState('')
  const [category, setCategory] = useState<ExpenseCategory | ''>('')
  const state = useAsync(
    () => api.listExpenses(group.id, { search: query || undefined, category: category || undefined }),
    [group.id, query, category],
    `expenses-${group.id}-${query}-${category}`,
  )

  return (
    <>
      <div className="stat-grid">
        <article className="stat-card">
          <small>Total spent</small>
          <strong>{formatMoney(summary.total_expenses_minor, summary.currency_code)}</strong>
          <span>{summary.expense_count} expenses · {formatMoney(summary.total_income_minor, summary.currency_code)} income</span>
        </article>
        <article className="stat-card accent">
          <small>Your share</small>
          <strong>{formatMoney(summary.current_user.share_minor, summary.currency_code)}</strong>
          <span>Your income share {formatMoney(summary.current_user.income_share_minor, summary.currency_code)}</span>
        </article>
      </div>

      <div className="list-heading">
        <div>
          <h2>Activity</h2>
        </div>
        <div className="group-list-actions">
          <button
            className={`filter-button${filtersOpen ? ' active' : ''}`}
            type="button"
            onClick={() => setFiltersOpen((v) => !v)}
          >
            <Settings2 size={16} /> Filter
          </button>
          <Link
            className="group-add-expense"
            to={`/groups/${group.id}/transactions/new?type=expense`}
            state={{ group }}
            aria-label="Add expense"
          >
            <span className="group-add-icon"><Plus size={22} aria-hidden="true" /></span>
            <span className="group-add-label">Add expense</span>
          </Link>
        </div>
      </div>

      {filtersOpen && (
        <div className="expense-filters">
          <label>
            <Search size={16} />
            <input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search expenses…" />
          </label>
          <div>
            {(['', 'food', 'groceries', 'transport', 'accommodation', 'entertainment', 'shopping', 'travel', 'other'] as const).map(
              (item) => (
                <button
                  className={category === item ? 'selected' : ''}
                  type="button"
                  onClick={() => setCategory(item)}
                  key={item || 'all'}
                >
                  {item || 'All'}
                </button>
              ),
            )}
          </div>
        </div>
      )}

      <StatusView loading={state.loading} error={state.error} onRetry={state.reload} empty={!state.data?.length}>
        <div className="transaction-timeline">
          {expensesByDate(state.data ?? []).map(([date, expenses]) => (
            <section className="transaction-day" key={date}>
              <h3>{displayDate(date)}</h3>
              <div className="transaction-list">
                {expenses.map((expense) => (
                  <ExpenseRow expense={expense} group={group} key={expense.id} />
                ))}
              </div>
            </section>
          ))}
        </div>
      </StatusView>
      <div className="group-add-clearance" aria-hidden="true" />

    </>
  )
}

function BalancesView({ group, summary }: { group: GroupDetail; summary: GroupSummary }) {
  const state = useAsync(() => api.balances(group.id), [group.id])
  const net = summary.current_user.net_balance_minor

  return (
    <>
      <Link className="balance-summary-card" to={`/groups/${group.id}/settlements`}>
        <span className="summary-illustration">
          <CircleDollarSign size={24} />
        </span>
        <span className="balance-summary-copy">
          <small>Your position</small>
          <strong>
            {net >= 0 ? 'You are owed ' : 'You owe '}
            {formatMoney(Math.abs(net), group.currency_code)}
          </strong>
          <p>View the fewest transfers needed to settle up.</p>
        </span>
        <ChevronRight className="chevron" size={18} />
      </Link>

      <div className="list-heading">
        <div>
          <p className="eyebrow">Net position</p>
          <h2>Everyone’s balance</h2>
        </div>
      </div>

      <StatusView loading={state.loading} error={state.error} onRetry={state.reload} empty={!state.data?.balances.length}>
        <div className="balance-list">
          {state.data?.balances.map((balance: MemberBalance) => (
            <article className="balance-row" key={balance.user_id}>
              <Avatar
                person={{
                  user_id: balance.user_id,
                  display_name: balance.display_name,
                  avatar_initials: balance.avatar_initials,
                  avatar_url: balance.avatar_url,
                }}
              />
              <span>
                <b>{balance.display_name}</b>
                <small>Paid {formatMoney(balance.total_paid_minor, group.currency_code)}</small>
              </span>
              <strong className={balance.net_balance_minor >= 0 ? 'positive-text' : 'negative-text'}>
                {formatMoney(balance.net_balance_minor, group.currency_code, true)}
              </strong>
            </article>
          ))}
        </div>
      </StatusView>

      <Link className="primary-button full-button" to={`/groups/${group.id}/settlements`}>
        View suggested repayments
      </Link>
    </>
  )
}
