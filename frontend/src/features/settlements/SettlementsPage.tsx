import { useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { ChevronRight, CircleDollarSign } from 'lucide-react'
import {
  api,
  type BalancesResponse,
  type GroupDetail,
  type SettlementSuggestion,
} from '../../api'
import { useAsync } from '../../hooks'
import { formatDate, formatMoney } from '../../presenters'
import { Avatar } from '../../components/ui/Avatar'
import { AppLayout } from '../../components/layout/AppLayout'
import { BackHeader } from '../../components/ui/BackHeader'
import { StatusView } from '../../components/ui/StatusView'
import { ErrorMessage } from '../../components/ui/ErrorMessage'

export function SettlementsPage() {
  const { groupId = '' } = useParams()
  const [mutationError, setMutationError] = useState<string | null>(null)
  const [recordingKey, setRecordingKey] = useState<string | null>(null)

  const state = useAsync(async () => {
    const [group, balances, suggestions, history] = await Promise.all([
      api.getGroup(groupId),
      api.balances(groupId),
      api.suggestions(groupId),
      api.listSettlements(groupId),
    ])
    return { group, balances, suggestions, history }
  }, [groupId])

  const record = async (suggestion: SettlementSuggestion) => {
    if (recordingKey) return
    setRecordingKey(`${suggestion.from_user_id}-${suggestion.to_user_id}`)
    setMutationError(null)
    try {
      await api.createSettlement(groupId, {
        paid_by_user_id: suggestion.from_user_id,
        received_by_user_id: suggestion.to_user_id,
        amount_minor: suggestion.amount_minor,
        settlement_date: new Date().toISOString().slice(0, 10),
        note: 'Recorded from suggested repayment',
      })
      state.reload()
    } catch (error) {
      setMutationError(error instanceof Error ? error.message : 'Could not record repayment.')
    } finally {
      setRecordingKey(null)
    }
  }

  return (
    <AppLayout nav={false}>
      <BackHeader title="Repayments" />
      <StatusView loading={state.loading} error={state.error} onRetry={state.reload}>
        {state.data && <SettlementContent data={state.data} onRecord={record} recordingKey={recordingKey} />}
      </StatusView>
      <ErrorMessage error={mutationError} />
    </AppLayout>
  )
}

export function SettlementContent({
  data,
  onRecord,
  recordingKey,
}: {
  data: {
    group: GroupDetail
    balances: BalancesResponse
    suggestions: { settlements: SettlementSuggestion[] }
    history: {
      id: string
      paid_by_user_id: string
      received_by_user_id: string
      amount_minor: number
      settlement_date: string
    }[]
  }
  onRecord: (suggestion: SettlementSuggestion) => void
  recordingKey: string | null
}) {
  const member = (id: string) => data.group.members.find((item) => item.user_id === id)

  return (
    <>
      <section className="settlement-hero">
        <p className="eyebrow">Suggested plan</p>
        <h1>
          {data.suggestions.settlements.length
            ? 'Settle with fewer transfers'
            : 'This group is settled'}
        </h1>
        <strong>{data.suggestions.settlements.length} {data.suggestions.settlements.length === 1 ? 'transfer' : 'transfers'}</strong>
        <p>Suggestions update automatically after a repayment is recorded.</p>
      </section>

      <div className="settlement-list">
        {data.suggestions.settlements.map((item) => {
          const from = member(item.from_user_id)
          const to = member(item.to_user_id)
          return (
            <article
              className="settlement-card"
              key={`${item.from_user_id}-${item.to_user_id}`}
            >
              <div className="settlement-route">
                <div className="settlement-person">
                  {from && <Avatar person={from} />}
                  <span className="settlement-person-copy">
                    <b>{from?.display_name ?? 'Member'}</b>
                    <small>pays</small>
                  </span>
                </div>
                <ChevronRight className="settlement-direction" size={18} aria-hidden="true" />
                <div className="settlement-person">
                  {to && <Avatar person={to} />}
                  <span className="settlement-person-copy">
                    <b>{to?.display_name ?? 'Member'}</b>
                    <small>receives</small>
                  </span>
                </div>
              </div>
              <strong>{formatMoney(item.amount_minor, data.group.currency_code)}</strong>
              <div className="card-actions single-action">
                <Link
                  className="secondary-button"
                  to={`/groups/${data.group.id}/transactions/new?type=transfer`}
                >
                  Record manually
                </Link>
                <button
                  className="primary-button"
                  type="button"
                  disabled={recordingKey !== null}
                  onClick={() => onRecord(item)}
                >
                  {recordingKey === `${item.from_user_id}-${item.to_user_id}` ? 'Recording…' : 'Mark as paid'}
                </button>
              </div>
            </article>
          )
        })}
      </div>

      {data.history.length > 0 && (
        <>
          <div className="list-heading">
            <div>
              <p className="eyebrow">History</p>
              <h2>Recorded repayments</h2>
            </div>
          </div>
          <div className="balance-list">
            {data.history.map((item) => (
              <Link className="balance-row settlement-history-row" key={item.id} to={`/groups/${data.group.id}/settlements/${item.id}`}>
                <CircleDollarSign />
                <span>
                  <b>
                    {member(item.paid_by_user_id)?.display_name} →{' '}
                    {member(item.received_by_user_id)?.display_name}
                  </b>
                  <small>{formatDate(item.settlement_date)}</small>
                </span>
                <strong>{formatMoney(item.amount_minor, data.group.currency_code)}</strong>
                <ChevronRight size={17} />
              </Link>
            ))}
          </div>
        </>
      )}
    </>
  )
}
