import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { Plus, Search } from 'lucide-react'
import { api, type GroupSummary } from '../../api'
import { useAsync, getCachedData, setCachedData } from '../../hooks'
import { StatusView } from '../../components/ui/StatusView'
import { GroupCard } from './components/GroupCard'

export function GroupsListPage() {
  const [query, setQuery] = useState('')
  const [summaries, setSummaries] = useState<Record<string, GroupSummary>>(() => {
    return getCachedData<Record<string, GroupSummary>>('groups-summaries') ?? {}
  })

  const state = useAsync(() => api.listGroups(), [], 'groups-list')

  useEffect(() => {
    let active = true
    if (!state.data?.length) return

    Promise.all(
      state.data.map(async (group) => {
        try {
          const sum = await api.summary(group.id)
          return { id: group.id, summary: sum }
        } catch {
          return null
        }
      }),
    ).then((results) => {
      if (!active) return
      const map: Record<string, GroupSummary> = {}
      for (const res of results) {
        if (res) map[res.id] = res.summary
      }
      setSummaries((prev) => {
        const next = { ...prev, ...map }
        setCachedData('groups-summaries', next)
        return next
      })
    })

    return () => {
      active = false
    }
  }, [state.data])

  const visible = (state.data ?? []).filter((group) =>
    `${group.name} ${group.description ?? ''}`.toLowerCase().includes(query.toLowerCase()),
  )

  return (
    <div className="groups-page-container">
      {/* Top Header */}
      <header className="groups-page-header">
        <div>
          <p className="eyebrow">Spaces</p>
          <h1 className="groups-page-title">Your Groups</h1>
          <p className="groups-page-subtitle">
            Shared expense pools, trip splits, and household budgets.
          </p>
        </div>

        <div className="groups-page-actions">
          <div className="groups-search-box">
            <Search size={15} />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search groups..."
              aria-label="Search groups"
            />
            {query && (
              <button
                type="button"
                className="groups-search-clear"
                onClick={() => setQuery('')}
                aria-label="Clear search"
              >
                ✕
              </button>
            )}
          </div>

          <Link to="/groups/new" className="primary-button add-group-btn">
            <Plus size={16} />
            <span>Add group</span>
          </Link>
        </div>
      </header>

      {/* Grid of groups */}
      <section className="groups-section">
        <StatusView
          loading={state.loading}
          error={state.error}
          onRetry={state.reload}
          empty={!state.loading && !state.error && visible.length === 0 && !query}
        >
          <div className="group-grid">
            {visible.map((group) => (
              <GroupCard group={group} summary={summaries[group.id]} key={group.id} />
            ))}

            {!query && (
              <Link to="/groups/new" className="group-new-tile">
                <div className="group-new-tile-icon">
                  <Plus size={22} />
                </div>
                <b>Create a group</b>
                <small>Start a new trip or shared pool</small>
              </Link>
            )}
          </div>
        </StatusView>

        {!state.loading && !state.error && visible.length === 0 && query && (
          <div className="empty-state">
            <Search size={28} />
            <h3>No matching groups found</h3>
            <p>Try searching with another keyword or name.</p>
          </div>
        )}
      </section>
    </div>
  )
}
