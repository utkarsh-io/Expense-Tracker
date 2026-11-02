import { useMemo, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { ChevronRight, Plus, Search } from 'lucide-react'
import { api, type GroupDetail } from '../../api'
import { useAsync } from '../../hooks'
import { groupCovers } from '../../covers'
import { AppLayout } from '../../components/layout/AppLayout'
import { BackHeader } from '../../components/ui/BackHeader'
import { StatusView } from '../../components/ui/StatusView'

const LAST_GROUP_KEY = 'splitly.last-entry-group'

export function GroupPickerPage() {
  const [params] = useSearchParams()
  const type = params.get('type') === 'income' ? 'income' : 'expense'
  const [query, setQuery] = useState('')
  const [lastGroupId, setLastGroupId] = useState(() => localStorage.getItem(LAST_GROUP_KEY))
  const state = useAsync(async () => {
    const groups = await api.listGroups()
    return Promise.all(groups.map(group => api.getGroup(group.id)))
  }, [])
  const groups = state.data ?? []
  const matches = useMemo(() => groups.filter(group =>
    `${group.name} ${group.description ?? ''}`.toLowerCase().includes(query.trim().toLowerCase())
  ), [groups, query])
  const recent = !query ? matches.find(group => group.id === lastGroupId) : undefined
  const others = recent ? matches.filter(group => group.id !== recent.id) : matches

  const groupLink = (group: GroupDetail) => <Link
    className="group-picker-row"
    key={group.id}
    to={`/groups/${group.id}/transactions/new?type=${type}`}
    state={{ group }}
    onClick={() => { localStorage.setItem(LAST_GROUP_KEY, group.id); setLastGroupId(group.id) }}
  ><img src={groupCovers[group.icon_key] || groupCovers.default} alt="" />
    <span><b>{group.name}</b><small>{group.members.length} {group.members.length === 1 ? 'member' : 'members'} · {group.currency_code}</small></span>
    <ChevronRight size={20} />
  </Link>

  return <AppLayout nav={false}>
    <BackHeader title={`Add ${type}`} fallback="/" />
    <header className="page-title group-picker-title"><p className="eyebrow">Quick entry</p><h1>Choose a group</h1><p>Where should this {type} go?</p></header>
    <label className="group-picker-search"><Search size={19} /><input value={query} onChange={event => setQuery(event.target.value)} placeholder="Search your groups" aria-label="Search your groups" /></label>
    <StatusView loading={state.loading} error={state.error} onRetry={state.reload}>
      {groups.length === 0 ? <div className="empty-state"><h2>No groups yet</h2><p>Create a group before adding your first {type}.</p><Link className="primary-button" to="/groups/new">Create group</Link></div> : <>
        {recent && <section className="group-picker-section"><p className="eyebrow">Recently used</p>{groupLink(recent)}</section>}
        <section className="group-picker-section"><p className="eyebrow">{query ? 'Search results' : 'Your groups'}</p>{others.length ? others.map(groupLink) : <div className="empty-state">No groups match your search.</div>}</section>
      </>}
    </StatusView>
    {groups.length > 0 && <Link className="secondary-button group-picker-create" to="/groups/new"><Plus size={18} /> Create a new group</Link>}
  </AppLayout>
}
