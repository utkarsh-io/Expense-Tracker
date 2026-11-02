import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Plus,
  ArrowLeftRight,
  Search,
  CircleDollarSign,
} from 'lucide-react'
import {
  api,
  type Expense,
  type GroupDetail,
  type GroupSummary,
  type SettlementSuggestion,
} from '../../api'
import { useAuth } from '../../auth'
import { useAsync } from '../../hooks'
import { Avatar } from '../../components/ui/Avatar'
import { MemberStack } from '../../components/ui/MemberStack'
import { StatusView } from '../../components/ui/StatusView'
import { AppLayout } from '../../components/layout/AppLayout'
import { Brand } from '../../components/ui/Brand'
import {
  categoryIcons,
  categoryBgColors,
  formatMoney,
  groupIcons,
} from '../../presenters'
import { groupCovers, groupCoverNames } from '../../covers'

export function DashboardPage() {
  const { user } = useAuth()
  const [expenseFilter, setExpenseFilter] = useState<'all' | 'mine'>('all')

  // Load all user groups, summaries, recent expenses, and settlement suggestions
  const state = useAsync(async () => {
    const groups = await api.listGroups()
    if (!groups.length) {
      return {
        groupsWithDetails: [],
        summaries: {},
        recentExpenses: [],
        suggestions: [],
      }
    }

    const detailsAndSummaries = await Promise.all(
      groups.map(async (group) => {
        try {
          const [detail, summary, groupExpenses, sugg] = await Promise.all([
            api.getGroup(group.id),
            api.summary(group.id),
            api.listExpenses(group.id),
            api.suggestions(group.id).catch(() => ({ settlements: [] })),
          ])
          return {
            detail,
            summary,
            expenses: groupExpenses.slice(0, 8),
            suggestions: sugg.settlements.map((s) => ({ ...s, group: detail })),
          }
        } catch {
          return null
        }
      }),
    )

    const valid = detailsAndSummaries.filter(Boolean) as {
      detail: GroupDetail
      summary: GroupSummary
      expenses: Expense[]
      suggestions: (SettlementSuggestion & { group: GroupDetail })[]
    }[]

    const summariesMap: Record<string, GroupSummary> = {}
    const allExpenses: (Expense & { group: GroupDetail })[] = []
    const allSuggestions: (SettlementSuggestion & { group: GroupDetail })[] = []

    for (const item of valid) {
      summariesMap[item.detail.id] = item.summary
      item.expenses.forEach((exp) => allExpenses.push({ ...exp, group: item.detail }))
      item.suggestions.forEach((s) => allSuggestions.push(s))
    }

    // Sort recent expenses by date descending
    allExpenses.sort(
      (a, b) => new Date(b.expense_date).getTime() - new Date(a.expense_date).getTime(),
    )

    return {
      groupsWithDetails: valid.map((v) => v.detail),
      summaries: summariesMap,
      recentExpenses: allExpenses.slice(0, 10),
      suggestions: allSuggestions,
    }
  }, [], 'dashboard-overview')

  const {
    groupsWithDetails = [],
    summaries = {},
    recentExpenses = [],
    suggestions = [],
  } = state.data ?? {}
  const hasMoreGroups = groupsWithDetails.length > 3

  // Calculate aggregated balances from backend data
  const { netBalance, totalOwedToYou, totalYouOwe, currencyCode } = useMemo(() => {
    if (!groupsWithDetails.length) {
      return { netBalance: 0, totalOwedToYou: 0, totalYouOwe: 0, currencyCode: 'INR' }
    }

    let net = 0
    let owedToYou = 0
    let youOwe = 0
    const primaryCurrency = groupsWithDetails[0]?.currency_code || 'INR'

    for (const group of groupsWithDetails) {
      const sum = summaries[group.id]
      if (!sum) continue
      const bal = sum.current_user.net_balance_minor
      net += bal
      if (bal > 0) owedToYou += bal
      else if (bal < 0) youOwe += Math.abs(bal)
    }

    return {
      netBalance: net,
      totalOwedToYou: owedToYou,
      totalYouOwe: youOwe,
      currencyCode: primaryCurrency,
    }
  }, [groupsWithDetails, summaries])

  const firstName = user?.display_name ? user.display_name.split(' ')[0] : 'there'

  // Time-based greeting (e.g. "Good evening, Utkarsh")
  const greeting = useMemo(() => {
    const hour = new Date().getHours()
    if (hour < 12) return 'Good morning'
    if (hour < 17) return 'Good afternoon'
    return 'Good evening'
  }, [])

  const filteredExpenses = useMemo(() => {
    if (expenseFilter === 'mine') {
      return recentExpenses.filter((e) => e.paid_by_user_id === user?.id)
    }
    return recentExpenses
  }, [recentExpenses, expenseFilter, user?.id])

  return (
    <AppLayout wide>
      <StatusView loading={state.loading} error={state.error} onRetry={state.reload}>
        {/* =========================================================================
            1. DESKTOP (WEB) VIEW — Preserved as originally designed
            ========================================================================= */}
        <div className="desktop-dashboard-view">
          {/* Top Breadcrumb & Actions Bar */}
          <header className="desktop-top-bar">
            <div className="desktop-breadcrumbs">
              My workspace &nbsp;/&nbsp; <strong>Overview</strong>
            </div>

            <div className="desktop-top-actions">
              <Link to="/activity" className="desktop-search-input">
                <Search size={14} />
                <span>Search activity</span>
              </Link>

              <Link to="/requests" className="secondary-button" style={{ height: 38, fontSize: 13 }}>
                <ArrowLeftRight size={15} />
                <span>Settle up</span>
              </Link>

              <Link
                to="/choose-group?type=expense"
                className="primary-button"
                style={{ height: 38, fontSize: 13 }}
              >
                <Plus size={15} />
                <span>Add expense</span>
              </Link>
            </div>
          </header>

          {/* Desktop Greeting Block */}
          <div className="desktop-greeting">
            <h1>
              {greeting}, {firstName} <span style={{ color: '#E99C6A' }}>✨</span>
            </h1>
            <p>Good times, shared fairly. Here is where you stand today.</p>
          </div>

          {/* 3 Balance Summary Metric Cards */}
          <div className="desktop-metrics-grid">
            {/* 1. Total Balance */}
            <div className={`desktop-metric-card total-metric ${netBalance >= 0 ? 'positive' : 'negative'}`}>
              <div className="metric-header">
                <span>Your total balance</span>
                <CircleDollarSign size={16} />
              </div>
              <div className="metric-num">
                {netBalance > 0 ? '+' : ''}
                {formatMoney(netBalance, currencyCode, false, true)}
              </div>
              <div className="metric-footer-note">
                {netBalance > 0
                  ? "✓ Looking good! You're owed overall."
                  : netBalance < 0
                    ? 'You currently owe money across groups.'
                    : 'All settled up with everyone.'}
              </div>
            </div>

            {/* 2. You are owed */}
            <div className="desktop-metric-card">
              <div className="metric-header">
                <span>You are owed</span>
                <span style={{ color: 'var(--positive)', fontSize: 16 }}>↙</span>
              </div>
              <div className="metric-num" style={{ color: 'var(--positive)' }}>
                {formatMoney(totalOwedToYou, currencyCode)}
              </div>
              <div className="metric-footer-note">From group members</div>
            </div>

            {/* 3. You owe */}
            <div className="desktop-metric-card">
              <div className="metric-header">
                <span>You owe</span>
                <span style={{ color: 'var(--negative)', fontSize: 16 }}>↗</span>
              </div>
              <div className="metric-num" style={{ color: 'var(--negative)' }}>
                {formatMoney(totalYouOwe, currencyCode)}
              </div>
              <div className="metric-footer-note">To settle with friends</div>
            </div>
          </div>

          {/* 2-Column Desktop Stage: Left 1.7fr, Right 1fr */}
          <div className="desktop-stage-grid">
            {/* Left Column: Your groups + Recent expenses table */}
            <div className="desktop-left-column">
              {/* Your Groups */}
              <section>
                <div className="section-head-row">
                  <h2>Your groups</h2>
                  {hasMoreGroups && (
                    <div className="group-heading-actions">
                      <Link to="/groups/new" className="new-group-link"><Plus size={16} /> New group</Link>
                      <Link to="/groups" className="see-all-link">View all groups ↗</Link>
                    </div>
                  )}
                </div>

                {groupsWithDetails.length === 0 ? (
                  <div className="empty-state">
                    <p>You haven’t joined any groups yet.</p>
                    <Link to="/groups/new" className="primary-button" style={{ marginTop: 10 }}>
                      Create your first group
                    </Link>
                  </div>
                ) : (
                  <div className="desktop-groups-grid">
                    {groupsWithDetails.slice(0, 3).map((group) => {
                      const summary = summaries[group.id]
                      const coverImg = groupCovers[group.icon_key] || groupCovers.default
                      const net = summary ? summary.current_user.net_balance_minor : 0

                      return (
                        <Link className="desktop-group-card" to={`/groups/${group.id}`} key={group.id}>
                          <div className="desktop-group-banner">
                            <img src={coverImg} alt={group.name} loading="lazy" />
                            <span className="desktop-group-tag">
                              {groupIcons[group.icon_key]} {groupCoverNames[group.icon_key] || 'Group'}
                            </span>
                          </div>
                          <div className="desktop-group-body">
                            <div className="desktop-group-title-row">
                              <div>
                                <b>{group.name}</b>
                                <small>
                                  {group.members.length} members · {group.currency_code}
                                </small>
                              </div>
                              <span style={{ color: 'var(--muted)', fontSize: 14 }}>↗</span>
                            </div>
                            <div className="desktop-group-footer">
                              <div>
                                <small style={{ color: 'var(--muted)', fontSize: 11 }}>
                                  {net >= 0 ? 'You are owed' : 'You owe'}
                                </small>
                                <div className={net >= 0 ? 'positive-text' : 'negative-text'} style={{ fontSize: 15, fontWeight: 800 }}>
                                  {net > 0 ? '+' : ''}
                                  {formatMoney(net, group.currency_code)}
                                </div>
                              </div>
                              <MemberStack members={group.members} />
                            </div>
                          </div>
                        </Link>
                      )
                    })}
                    {!hasMoreGroups && (
                      <Link className="desktop-new-group-tile" to="/groups/new">
                        <span className="new-group-icon"><Plus size={25} /></span>
                        <b>New group</b>
                        <small>Start sharing expenses</small>
                      </Link>
                    )}
                  </div>
                )}
              </section>

              {/* Recent Expenses Table */}
              <section className="desktop-expenses-panel">
                <div className="desktop-panel-header">
                  <div className="segmented-filters">
                    <button
                      className={expenseFilter === 'all' ? 'active' : ''}
                      onClick={() => setExpenseFilter('all')}
                      type="button"
                    >
                      All expenses
                    </button>
                    <button
                      className={expenseFilter === 'mine' ? 'active' : ''}
                      onClick={() => setExpenseFilter('mine')}
                      type="button"
                    >
                      Paid by you
                    </button>
                  </div>

                  <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                    <Link to="/activity" className="see-all-link">
                      View all ↗
                    </Link>
                  </div>
                </div>

                <div className="desktop-table">
                  <div className="desktop-table-head">
                    <span>Expense</span>
                    <span>Group</span>
                    <span>Total</span>
                    <span style={{ textAlign: 'right' }}>Your Balance</span>
                  </div>

                  {filteredExpenses.length === 0 ? (
                    <div className="empty-activity" style={{ padding: 24 }}>
                      <p>No transactions found for this view.</p>
                    </div>
                  ) : (
                    filteredExpenses.map((expense) => {
                      const payer = expense.group.members.find((m) => m.user_id === expense.paid_by_user_id)
                      const isPayer = expense.paid_by_user_id === user?.id
                      const myShare = expense.splits.find((s) => s.user_id === user?.id)?.amount_minor ?? 0
                      const myImpact = isPayer ? expense.amount_minor - myShare : -myShare
                      const payerName = isPayer ? 'You' : payer?.display_name?.split(' ')[0] || 'Someone'
                      const bgTint = categoryBgColors[expense.category] || 'var(--panel-soft)'

                      return (
                        <Link
                          className="desktop-table-row"
                          to={`/groups/${expense.group_id}/expenses/${expense.id}`}
                          key={expense.id}
                        >
                          <div className="table-item-desc">
                            <span className="table-item-icon" style={{ backgroundColor: bgTint }}>
                              {categoryIcons[expense.category] || '🧾'}
                            </span>
                            <div>
                              <b>{expense.description}</b>
                              <small>
                                {expense.expense_date} · {isPayer ? 'You paid' : `${payerName} paid`}
                              </small>
                            </div>
                          </div>

                          <div className="table-item-group">{expense.group.name}</div>

                          <div className="table-item-total">
                            {formatMoney(expense.amount_minor, expense.currency_code)}
                          </div>

                          <div className="table-item-impact">
                            {myImpact !== 0 ? (
                              <div style={{ textAlign: 'right' }}>
                                <div className={myImpact > 0 ? 'positive-text' : 'negative-text'} style={{ fontWeight: 800 }}>
                                  {myImpact > 0 ? '+' : '-'}
                                  {formatMoney(Math.abs(myImpact), expense.currency_code)}
                                </div>
                                <small style={{ fontSize: 10, color: 'var(--muted)' }}>
                                  {myImpact > 0 ? 'you lent' : 'you borrowed'}
                                </small>
                              </div>
                            ) : (
                              <span style={{ fontSize: 12, color: 'var(--muted)', textAlign: 'right' }}>Settled</span>
                            )}
                          </div>
                        </Link>
                      )
                    })
                  )}
                </div>
              </section>
            </div>

            {/* Right Column: Suggested Repayments ("Who owes who") */}
            <aside className="desktop-right-column">
              <div className="sidebar-widget-card">
                <div className="sidebar-widget-head">
                  <div>
                    <h3>Who owes who</h3>
                    <small style={{ color: 'var(--muted)', fontSize: 12 }}>Suggested settlement transfers</small>
                  </div>
                  <span className="widget-count-badge">{suggestions.length} transfers</span>
                </div>

                {suggestions.length === 0 ? (
                  <div className="empty-widget-state">
                    <p>Everyone is settled up! 🎉</p>
                  </div>
                ) : (
                  <div className="sidebar-transfers-list">
                    {suggestions.slice(0, 5).map((item, index) => {
                      const fromMember = item.group.members.find((m) => m.user_id === item.from_user_id)
                      const toMember = item.group.members.find((m) => m.user_id === item.to_user_id)
                      const isIncoming = item.to_user_id === user?.id
                      const isOutgoing = item.from_user_id === user?.id

                      return (
                        <div className="sidebar-transfer-item" key={index}>
                          <div className="transfer-member-info">
                            {fromMember && <Avatar person={fromMember} size="sm" />}
                            <div>
                              <b className="transfer-names">
                                {fromMember?.display_name || 'Member'} → {toMember?.display_name || 'Member'}
                              </b>
                              <small className="transfer-group-name">{item.group.name}</small>
                            </div>
                          </div>

                          <div className="transfer-amount-info">
                            <strong className={isIncoming ? 'positive-text' : isOutgoing ? 'negative-text' : ''}>
                              {formatMoney(item.amount_minor, item.group.currency_code)}
                            </strong>
                          </div>
                        </div>
                      )
                    })}
                  </div>
                )}

                <Link to="/requests" className="primary-button full-button" style={{ marginTop: 14 }}>
                  <ArrowLeftRight size={15} />
                  <span>Settle a balance</span>
                </Link>
              </div>
            </aside>
          </div>
        </div>

        {/* =========================================================================
            2. MOBILE (PHONE) VIEW — Matching your mockup 1:1
            ========================================================================= */}
        <div className="mobile-dashboard-view">
          {/* Top Bar: Brand left, Search & Profile Avatar right */}
          <div className="mobile-top-bar">
            <Brand compact />
            <div className="top-bar-right">
              <Link to="/groups" className="top-search-btn" aria-label="Search groups">
                <Search size={20} />
              </Link>
              <Link to="/profile" className="top-avatar-circle" aria-label="Profile">
                {user?.avatar_url ? (
                  <img src={user.avatar_url} alt={user.display_name} />
                ) : (
                  <span>{user?.avatar_initials || 'UT'}</span>
                )}
              </Link>
            </div>
          </div>

          {/* Greeting Block */}
          <header className="mobile-greeting-block">
            <h1 className="mobile-greeting-title">
              {greeting}, {firstName}
            </h1>
            <p className="mobile-greeting-sub">Here’s your balance breakdown.</p>
          </header>

          {/* Consolidated Hero Balance Card */}
          <section
            className={`consolidated-balance-card ${
              netBalance > 0 ? 'positive' : netBalance < 0 ? 'negative' : 'neutral'
            }`}
          >
            <div className="card-top-row">
              <span className="balance-label">Total Balance</span>
              <span
                className={`balance-status-badge ${
                  netBalance > 0 ? 'positive' : netBalance < 0 ? 'negative' : 'neutral'
                }`}
              >
                {netBalance > 0
                  ? '✓ Owed overall'
                  : netBalance < 0
                    ? 'You owe'
                    : 'All settled'}
              </span>
            </div>

            <div
              className={`balance-hero-amount ${
                netBalance > 0 ? 'positive' : netBalance < 0 ? 'negative' : 'neutral'
              }`}
            >
              {netBalance > 0 ? '+' : ''}
              {formatMoney(netBalance, currencyCode, false, true)}
            </div>

            <div className="card-divider" />

            <div className="card-bottom-row">
              <div className="sub-balance-col">
                <span className="sub-label">You are owed: </span>
                <strong className="positive-text">
                  {formatMoney(totalOwedToYou, currencyCode)}
                </strong>
              </div>
              <div className="sub-balance-col">
                <span className="sub-label">You owe: </span>
                <strong className="negative-text">
                  {formatMoney(totalYouOwe, currencyCode)}
                </strong>
              </div>
            </div>
          </section>

          {/* Action Buttons Row */}
          <div className="mobile-actions-row">
            <Link
              to="/choose-group?type=expense"
              className="mobile-btn-primary"
            >
              <Plus size={18} />
              <span>Add expense</span>
            </Link>
            <Link to="/requests" className="mobile-btn-secondary">
              <ArrowLeftRight size={17} />
              <span>Settle up</span>
            </Link>
          </div>

          {/* Your Groups Section */}
          <section className="dashboard-section-block">
            <div className="section-head-row">
              <h2>Your groups</h2>
              {hasMoreGroups && (
                <div className="group-heading-actions">
                  <Link to="/groups/new" className="new-group-link"><Plus size={15} /> New group</Link>
                  <Link to="/groups" className="see-all-link">View all</Link>
                </div>
              )}
            </div>

            {groupsWithDetails.length === 0 ? (
              <div className="empty-state">
                <p>You haven’t joined any groups yet.</p>
                <Link to="/groups/new" className="primary-button" style={{ marginTop: 10 }}>
                  Create your first group
                </Link>
              </div>
            ) : (
              <>
                <div className="groups-horizontal-scroll">
                  {groupsWithDetails.slice(0, 3).map((group) => {
                    const summary = summaries[group.id]
                    const coverImg = groupCovers[group.icon_key] || groupCovers.default
                    const net = summary ? summary.current_user.net_balance_minor : 0

                    return (
                      <Link
                        className="group-scroll-card"
                        to={`/groups/${group.id}`}
                        key={group.id}
                      >
                        <div className="group-scroll-banner">
                          <img src={coverImg} alt={group.name} loading="lazy" />
                        </div>
                        <div className="group-scroll-content">
                          <b className="group-scroll-name">{group.name}</b>
                          <span className="group-scroll-members">
                            {group.members.length} member
                            {group.members.length > 1 ? 's' : ''}
                          </span>
                          <strong
                            className={`group-scroll-balance ${
                              net >= 0 ? 'positive-text' : 'negative-text'
                            }`}
                          >
                            {net > 0 ? '+' : ''}
                            {formatMoney(net, group.currency_code)}
                          </strong>
                        </div>
                      </Link>
                    )
                  })}
                  {!hasMoreGroups && (
                    <Link className="group-scroll-card mobile-new-group-tile" to="/groups/new">
                      <span className="new-group-icon"><Plus size={24} /></span>
                      <b>New group</b>
                      <small>Start sharing expenses</small>
                    </Link>
                  )}
                </div>
                <div className="scroll-indicator-bar" />
              </>
            )}
          </section>

          {/* Recent Activity Card */}
          <section className="recent-activity-container">
            <div className="section-head-row inside-card">
              <h2>Recent activity</h2>
              <Link to="/activity" className="see-all-link">
                See all
              </Link>
            </div>

            {recentExpenses.length === 0 ? (
              <div className="empty-activity">
                <p>No recent activity yet. Add your first expense above!</p>
              </div>
            ) : (
              <div className="recent-activity-list">
                {recentExpenses.map((expense) => {
                  const payer = expense.group.members.find(
                    (m) => m.user_id === expense.paid_by_user_id,
                  )
                  const isPayer = expense.paid_by_user_id === user?.id
                  const myShare =
                    expense.splits.find((s) => s.user_id === user?.id)?.amount_minor ?? 0
                  const myImpact = isPayer ? expense.amount_minor - myShare : -myShare
                  const payerName = isPayer
                    ? 'You'
                    : payer?.display_name?.split(' ')[0] || 'Someone'
                  const bgTint =
                    categoryBgColors[expense.category] || 'var(--panel-soft)'

                  return (
                    <Link
                      className="activity-item-row"
                      to={`/groups/${expense.group_id}/expenses/${expense.id}`}
                      key={expense.id}
                    >
                      <div
                        className="activity-icon-squircle"
                        style={{ backgroundColor: bgTint }}
                      >
                        {categoryIcons[expense.category] || '🧾'}
                      </div>

                      <div className="activity-item-info">
                        <b className="activity-item-title">{expense.description}</b>
                        <span className="activity-item-meta">
                          {expense.group.name} · {payerName} paid
                        </span>
                      </div>

                      <div className="activity-item-amount-col">
                        {myImpact !== 0 ? (
                          <strong
                            className={`activity-impact-text ${
                              myImpact > 0 ? 'positive-text' : 'negative-text'
                            }`}
                          >
                            {myImpact > 0 ? '+' : '-'}
                            {formatMoney(Math.abs(myImpact), expense.currency_code)}
                          </strong>
                        ) : (
                          <span className="activity-settled-text">Settled</span>
                        )}
                      </div>
                    </Link>
                  )
                })}
              </div>
            )}
          </section>
        </div>
      </StatusView>
    </AppLayout>
  )
}
