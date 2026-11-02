import { useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { ArrowRight, CheckCircle2, Trash2 } from 'lucide-react'
import { api } from '../../api'
import { useAuth } from '../../auth'
import { useAsync } from '../../hooks'
import { formatDate, formatMoney } from '../../presenters'
import { AppLayout } from '../../components/layout/AppLayout'
import { Avatar } from '../../components/ui/Avatar'
import { BackHeader } from '../../components/ui/BackHeader'
import { ErrorMessage } from '../../components/ui/ErrorMessage'
import { StatusView } from '../../components/ui/StatusView'
import { AttachmentGallery } from '../expenses/components/AttachmentGallery'

export function SettlementDetailPage() {
  const { groupId = '', settlementId = '' } = useParams()
  const navigate = useNavigate()
  const { user } = useAuth()
  const [error, setError] = useState<string | null>(null)
  const state = useAsync(async () => {
    const [group, settlement, attachments] = await Promise.all([
      api.getGroup(groupId), api.getSettlement(groupId, settlementId),
      api.listAttachments(groupId, 'settlement', settlementId),
    ])
    return { group, settlement, attachments }
  }, [groupId, settlementId])
  const canManage = !!user && !!state.data && (user.id === state.data.settlement.created_by_user_id || state.data.group.current_user_role === 'owner')

  const remove = async () => {
    if (!window.confirm('Delete this recorded repayment? The group balances will update.')) return
    setError(null)
    try { await api.deleteSettlement(groupId, settlementId); navigate(`/groups/${groupId}/settlements`) }
    catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not delete repayment.') }
  }

  return <AppLayout nav={false}>
    <BackHeader title="Repayment details" fallback={`/groups/${groupId}/settlements`} />
    <StatusView loading={state.loading} error={state.error} onRetry={state.reload}>
      {state.data && (() => {
        const { group, settlement, attachments } = state.data
        const from = group.members.find(member => member.user_id === settlement.paid_by_user_id)
        const to = group.members.find(member => member.user_id === settlement.received_by_user_id)
        return <>
          <section className="settlement-detail-hero"><div className="settlement-detail-badge"><CheckCircle2 size={19} /> Recorded repayment</div><p className="eyebrow">{group.name}</p><h1>{formatMoney(settlement.amount_minor, settlement.currency_code)}</h1><p>{formatDate(settlement.settlement_date)}</p></section>
          <section className="settlement-detail-route"><div>{from && <Avatar person={from} size="lg" />}<span><small>PAID BY</small><b>{from?.display_name ?? 'Former member'}</b></span></div><ArrowRight size={22} /><div>{to && <Avatar person={to} size="lg" />}<span><small>RECEIVED BY</small><b>{to?.display_name ?? 'Former member'}</b></span></div></section>
          {settlement.note && <section className="schedule-card"><h2>Note</h2><p>{settlement.note}</p></section>}
          <AttachmentGallery attachments={attachments}
            onUpload={canManage ? async file => { await api.uploadAttachment(groupId, 'settlement', settlementId, file); state.reload() } : undefined}
            onDelete={canManage ? async id => { await api.deleteAttachment(groupId, 'settlement', settlementId, id); state.reload() } : undefined}
          />
          {canManage && <><ErrorMessage error={error} /><button className="danger-button full-button settlement-detail-delete" type="button" onClick={remove}><Trash2 size={17} /> Delete repayment</button></>}
        </>
      })()}
    </StatusView>
  </AppLayout>
}
