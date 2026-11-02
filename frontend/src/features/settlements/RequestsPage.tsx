import { Link } from 'react-router-dom'
import { ChevronRight } from 'lucide-react'
import { api } from '../../api'
import { useAsync } from '../../hooks'
import { formatMoney } from '../../presenters'
import { Avatar } from '../../components/ui/Avatar'
import { AppLayout } from '../../components/layout/AppLayout'
import { StatusView } from '../../components/ui/StatusView'
import { Brand } from '../../components/ui/Brand'

export function RequestsPage() {
  const state = useAsync(async () => {
    const groups = await api.listGroups()
    return (
      await Promise.all(
        groups.map(async (group) => {
          const [detail, suggestions] = await Promise.all([
            api.getGroup(group.id),
            api.suggestions(group.id).catch(() => ({ settlements: [] })),
          ])
          return suggestions.settlements.map((suggestion) => ({ group: detail, suggestion }))
        }),
      )
    ).flat()
  }, [])

  return (
    <AppLayout>
      <header className="page-title">
        <Brand compact />
        <p className="eyebrow">Money in motion</p>
        <h1>Repayments</h1>
        <p>Every suggested transfer across your active groups.</p>
      </header>
      <StatusView
        loading={state.loading}
        error={state.error}
        onRetry={state.reload}
        empty={!state.data?.length}
      >
        <div className="request-list">
          {state.data?.map(({ group, suggestion }) => {
            const from = group.members.find((item) => item.user_id === suggestion.from_user_id)
            const to = group.members.find((item) => item.user_id === suggestion.to_user_id)
            return (
              <Link
                className="request-card"
                to={`/groups/${group.id}/settlements`}
                key={`${group.id}-${suggestion.from_user_id}-${suggestion.to_user_id}`}
              >
                {from && <Avatar person={from} size="lg" />}
                <span>
                  <b>
                    {from?.display_name} pays {to?.display_name}
                  </b>
                  <small>{group.name} · suggested repayment</small>
                </span>
                <strong>{formatMoney(suggestion.amount_minor, group.currency_code)}</strong>
                <ChevronRight />
              </Link>
            )
          })}
        </div>
      </StatusView>
    </AppLayout>
  )
}
