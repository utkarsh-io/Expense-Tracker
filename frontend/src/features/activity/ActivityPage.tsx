import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ChevronRight, Search } from 'lucide-react'
import { api, type ActivityPage as ActivityData, type TransactionType } from '../../api'
import { useAsync, getCachedData, setCachedData } from '../../hooks'
import { categoryBgColors, categoryIcons, formatDate, formatMoney } from '../../presenters'
import { BackHeader } from '../../components/ui/BackHeader'
import { StatusView } from '../../components/ui/StatusView'

export function ActivityPage() {
  const groups = useAsync(() => api.listGroups(), [], 'groups-list')
  const [search, setSearch] = useState('')
  const [query, setQuery] = useState('')
  const [groupId, setGroupId] = useState('')
  const [type, setType] = useState<'' | TransactionType>('')
  const [offset, setOffset] = useState(0)
  const [items, setItems] = useState<ActivityData['items']>(() => {
    return getCachedData<ActivityData['items']>('activity-feed-initial') ?? []
  })
  const [hasMore, setHasMore] = useState(false)
  const [loading, setLoading] = useState(() => !getCachedData('activity-feed-initial'))
  const [error, setError] = useState<string | null>(null)
  const [retry, setRetry] = useState(0)

  useEffect(() => {
    const timer = window.setTimeout(() => setQuery(search.trim()), 250)
    return () => window.clearTimeout(timer)
  }, [search])

  useEffect(() => {
    let active = true
    const isInitial = !query && !groupId && !type && offset === 0
    const hasInitialCache = isInitial && getCachedData('activity-feed-initial')

    if (!hasInitialCache) {
      setLoading(true)
    }
    setError(null)

    api.listActivity({
      search: query || undefined,
      groupId: groupId || undefined,
      type: type || undefined,
      offset,
    })
      .then((result) => {
        if (!active) return
        setItems((current) => (offset === 0 ? result.items : [...current, ...result.items]))
        setHasMore(result.has_more)
        if (isInitial) {
          setCachedData('activity-feed-initial', result.items)
        }
      })
      .catch((reason) => {
        if (active && (!hasInitialCache || offset > 0)) {
          setError(reason instanceof Error ? reason.message : 'Could not load activity.')
        }
      })
      .finally(() => {
        if (active) setLoading(false)
      })

    return () => {
      active = false
    }
  }, [query, groupId, type, offset, retry])
  const filter = (nextGroup: string, nextType: '' | TransactionType) => {
    setOffset(0); setItems([]); setGroupId(nextGroup); setType(nextType)
  }

  return (
    <>
      <BackHeader title="Activity" fallback="/" />
    <header className="page-title"><p className="eyebrow">Across your groups</p><h1>Activity</h1><p>Every expense and income entry in one place.</p></header>
    <label className="activity-search"><Search size={19} /><input value={search} onChange={event => { setSearch(event.target.value); setOffset(0); setItems([]) }} placeholder="Search by name or category" aria-label="Search activity" /></label>
    <div className="activity-filters"><select aria-label="Filter by group" value={groupId} onChange={event => filter(event.target.value, type)}><option value="">All groups</option>{groups.data?.map(group => <option key={group.id} value={group.id}>{group.name}</option>)}</select><select aria-label="Filter by type" value={type} onChange={event => filter(groupId, event.target.value as '' | TransactionType)}><option value="">All entries</option><option value="expense">Expenses</option><option value="income">Income</option></select></div>
    {loading && offset === 0 ? <StatusView loading error={null} onRetry={() => setRetry(value => value + 1)}>{null}</StatusView> : error && offset === 0 ? <StatusView loading={false} error={error} onRetry={() => setRetry(value => value + 1)}>{null}</StatusView> : <>
      {items.length === 0 ? <div className="empty-state"><Search size={28} /><h2>No entries found</h2><p>Try another search or filter.</p></div> : <div className="activity-list">{items.map(({ expense, group_name }) => <Link className="activity-entry" key={expense.id} to={`/groups/${expense.group_id}/expenses/${expense.id}`}><span className="activity-entry-icon" style={{ background: categoryBgColors[expense.category] }}>{categoryIcons[expense.category]}</span><span className="activity-entry-copy"><b>{expense.description}</b><small>{group_name} · {formatDate(expense.expense_date)} · {expense.category}</small></span><strong className={expense.transaction_type === 'income' ? 'positive-text' : ''}>{expense.transaction_type === 'income' ? '+' : ''}{formatMoney(expense.amount_minor, expense.currency_code)}</strong><ChevronRight size={17} /></Link>)}</div>}
      {error && <p className="form-error">{error} <button className="text-button" type="button" onClick={() => setRetry(value => value + 1)}>Retry</button></p>}
      {hasMore && <button className="secondary-button full-button" type="button" disabled={loading} onClick={() => setOffset(current => current + 30)}>{loading ? 'Loading…' : 'Load more'}</button>}
    </>}
    </>
  )
}
