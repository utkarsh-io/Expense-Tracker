import { type FormEvent, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { CalendarDays, ChevronRight, Pause, Play, Repeat2, Trash2 } from 'lucide-react'
import {
  api, type ExpenseCategory, type GroupDetail, type RecurrenceFrequency,
  type RecurringTransaction, type SplitPayload,
} from '../../api'
import { useAuth } from '../../auth'
import { useAsync } from '../../hooks'
import { formatDate, formatMoney, categoryIcons } from '../../presenters'
import { Avatar } from '../../components/ui/Avatar'
import { AppLayout } from '../../components/layout/AppLayout'
import { BackHeader } from '../../components/ui/BackHeader'
import { StatusView } from '../../components/ui/StatusView'
import { ErrorMessage } from '../../components/ui/ErrorMessage'
import { buildSplit, minorToAmountInput } from '../expenses/TransactionEditorPage'

const frequencies: RecurrenceFrequency[] = ['daily', 'weekly', 'monthly', 'yearly']
const frequencyUnits: Record<RecurrenceFrequency, string> = { daily: 'day', weekly: 'week', monthly: 'month', yearly: 'year' }
const categories: ExpenseCategory[] = [
  'other', 'food', 'groceries', 'transport', 'accommodation', 'entertainment',
  'shopping', 'health', 'bills', 'education', 'gifts', 'sports', 'travel',
]

export function RecurringSchedulePage() {
  const { groupId = '', ruleId = '' } = useParams()
  const { user } = useAuth()
  const navigate = useNavigate()
  const [editing, setEditing] = useState(false)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const state = useAsync(async () => {
    const [group, rule, occurrences] = await Promise.all([
      api.getGroup(groupId), api.getRecurring(groupId, ruleId),
      api.listRecurringOccurrences(groupId, ruleId),
    ])
    return { group, rule, occurrences }
  }, [groupId, ruleId])

  const rule = state.data?.rule
  const canManage = !!rule && !!user && (rule.created_by_user_id === user.id || state.data?.group.current_user_role === 'owner')
  const changeStatus = async () => {
    if (!rule) return
    setSaving(true); setError(null)
    try {
      await api.updateRecurringStatus(groupId, ruleId, rule.status === 'active' ? 'paused' : 'active')
      state.reload()
    } catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not update the schedule.') }
    finally { setSaving(false) }
  }
  const archive = async () => {
    if (!rule || !window.confirm(`Stop repeating “${rule.description}”? Existing transactions will remain.`)) return
    setSaving(true); setError(null)
    try { await api.archiveRecurring(groupId, ruleId); navigate(`/groups/${groupId}/settings`) }
    catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not stop the schedule.'); setSaving(false) }
  }

  return <AppLayout nav={false}>
    <BackHeader title={editing ? 'Edit schedule' : 'Recurring payment'} fallback={`/groups/${groupId}/settings`} />
    <StatusView loading={state.loading} error={state.error} onRetry={state.reload}>
      {state.data && (editing ? <ScheduleEditor
        group={state.data.group} rule={state.data.rule} saving={saving}
        onCancel={() => setEditing(false)}
        onSave={async (body) => {
          setSaving(true); setError(null)
          try { await api.editRecurring(groupId, ruleId, body); setEditing(false); state.reload() }
          catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not save the schedule.') }
          finally { setSaving(false) }
        }}
      /> : <>
        <section className="schedule-hero">
          <div className="schedule-icon">{categoryIcons[state.data.rule.category]}</div>
          <div className="schedule-hero-copy"><p className="eyebrow">{state.data.group.name} · recurring {rule?.transaction_type}</p><h1>{rule?.description}</h1><strong>{formatMoney(rule!.amount_minor, rule!.currency_code)}</strong><span>Every {rule!.interval_count > 1 ? `${rule!.interval_count} ` : ''}{frequencyUnits[rule!.frequency]}{rule!.interval_count > 1 ? 's' : ''}</span></div>
          <span className={`schedule-status ${rule!.status}`}>{rule!.status}</span>
        </section>
        <section className="schedule-next"><CalendarDays size={22} /><span><small>NEXT OCCURRENCE</small><b>{formatDate(rule!.next_due_date)}</b></span></section>
        <p className="schedule-last">{rule!.last_generated_date ? `Last added ${formatDate(rule!.last_generated_date)}` : `Starts ${formatDate(rule!.start_date)}`}{rule!.end_date ? ` · ends ${formatDate(rule!.end_date)}` : ''}</p>
        <section className="schedule-card"><h2>Payment details</h2><div className="schedule-fact"><span>{rule!.transaction_type === 'income' ? 'Received by' : 'Paid by'}</span><b>{state.data.group.members.find(member => member.user_id === rule!.paid_by_user_id)?.display_name ?? 'Former member'}</b></div><div className="schedule-fact"><span>Category</span><b>{rule!.category}</b></div><div className="schedule-fact"><span>Started</span><b>{formatDate(rule!.start_date)}</b></div></section>
        <section className="schedule-card"><div className="section-title compact"><h2>Split between</h2><span>{rule!.split_type}</span></div><div className="schedule-splits">{rule!.preview_splits.map(share => { const member = state.data!.group.members.find(item => item.user_id === share.user_id); return <div key={share.user_id}>{member && <Avatar person={member} />}<b>{member?.display_name ?? 'Former member'}</b><strong>{formatMoney(share.amount_minor, rule!.currency_code)}</strong></div> })}</div></section>
        <section className="schedule-card"><div className="section-title compact"><h2>Recent payments</h2><span>{state.data.occurrences.length ? 'Latest 20' : 'No payments yet'}</span></div>{state.data.occurrences.map(item => <Link className="schedule-occurrence" to={`/groups/${groupId}/expenses/${item.id}`} key={item.id}><CalendarDays size={18} /><span>{formatDate(item.expense_date)}</span><b>{formatMoney(item.amount_minor, item.currency_code)}</b><ChevronRight size={17} /></Link>)}</section>
        <ErrorMessage error={error} />
        {canManage && <div className="schedule-actions"><button className="primary-button" type="button" onClick={() => setEditing(true)}>Edit schedule</button><button className="secondary-button" type="button" disabled={saving} onClick={changeStatus}>{rule!.status === 'active' ? <><Pause size={16} /> Pause</> : <><Play size={16} /> Resume</>}</button><button className="schedule-stop" type="button" disabled={saving} onClick={archive}><Trash2 size={15} /> Stop recurring</button></div>}
      </>)}
    </StatusView>
    {editing && <ErrorMessage error={error} />}
  </AppLayout>
}

type EditBody = Parameters<typeof api.editRecurring>[2]

function ScheduleEditor({ group, rule, saving, onCancel, onSave }: {
  group: GroupDetail; rule: RecurringTransaction; saving: boolean;
  onCancel: () => void; onSave: (body: EditBody) => Promise<void>
}) {
  const [description, setDescription] = useState(rule.description)
  const [amount, setAmount] = useState((rule.amount_minor / 100).toFixed(2))
  const [payer, setPayer] = useState(rule.paid_by_user_id)
  const [category, setCategory] = useState(rule.category)
  const [frequency, setFrequency] = useState(rule.frequency)
  const [intervalCount, setIntervalCount] = useState(rule.interval_count)
  const [endDate, setEndDate] = useState(rule.end_date ?? '')
  const [splitMode, setSplitMode] = useState<SplitPayload['type']>(rule.split.type)
  const [selected, setSelected] = useState<string[]>(() => rule.preview_splits.map(item => item.user_id))
  const [values, setValues] = useState<Record<string, string>>(() => {
    if (rule.split.type === 'exact') return Object.fromEntries(rule.split.shares.map(item => [item.user_id, minorToAmountInput(item.amount_minor)]))
    if (rule.split.type === 'percentage') return Object.fromEntries(rule.split.percentages.map(item => [item.user_id, String(item.percentage)]))
    if (rule.split.type === 'shares') return Object.fromEntries(rule.split.shares.map(item => [item.user_id, String(item.shares)]))
    return {}
  })
  const submit = (event: FormEvent) => {
    event.preventDefault()
    const amountMinor = Math.round(Number(amount) * 100)
    if (!Number.isSafeInteger(amountMinor) || amountMinor <= 0 || !selected.length) return
    onSave({ description: description.trim(), category, amount_minor: amountMinor, paid_by_user_id: payer,
      split: buildSplit(splitMode, selected, values, amountMinor), frequency,
      interval_count: intervalCount, end_date: endDate || null })
  }
  return <form className="schedule-edit" onSubmit={submit}>
    <p className="schedule-edit-note"><Repeat2 size={17} /> Changes apply to future payments. Existing transactions stay as recorded.</p>
    <p className="eyebrow">{group.name}</p>
    <section className="schedule-card schedule-edit-grid"><label className="field"><span>Title</span><input required maxLength={200} value={description} onChange={event => setDescription(event.target.value)} /></label><label className="field"><span>Amount ({rule.currency_code})</span><input required type="number" min="0.01" step="0.01" value={amount} onChange={event => setAmount(event.target.value)} /></label><label className="field"><span>{rule.transaction_type === 'income' ? 'Received by' : 'Paid by'}</span><select value={payer} onChange={event => setPayer(event.target.value)}>{group.members.map(member => <option key={member.user_id} value={member.user_id}>{member.display_name}</option>)}</select></label><label className="field"><span>Category</span><select value={category} onChange={event => setCategory(event.target.value as ExpenseCategory)}>{categories.map(item => <option value={item} key={item}>{item}</option>)}</select></label></section>
    <section className="schedule-card schedule-edit-grid"><label className="field"><span>Repeat</span><select value={frequency} onChange={event => setFrequency(event.target.value as RecurrenceFrequency)}>{frequencies.map(item => <option value={item} key={item}>{item[0].toUpperCase() + item.slice(1)}</option>)}</select></label><label className="field"><span>Every</span><input type="number" min={1} max={365} required value={intervalCount} onChange={event => setIntervalCount(Number(event.target.value))} /></label><label className="field"><span>End date (optional)</span><input type="date" min={rule.start_date} value={endDate} onChange={event => setEndDate(event.target.value)} /></label></section>
    <section className="schedule-card"><div className="section-title compact"><h2>Split between</h2><select className="compact-select" value={splitMode} onChange={event => setSplitMode(event.target.value as SplitPayload['type'])}><option value="equal">Equal</option><option value="exact">Exact</option><option value="percentage">Percentage</option><option value="shares">Shares</option></select></div><div className="schedule-edit-members">{group.members.map(member => { const included = selected.includes(member.user_id); return <label key={member.user_id}><input type="checkbox" checked={included} onChange={() => setSelected(current => included ? current.filter(id => id !== member.user_id) : [...current, member.user_id])} /><Avatar person={member} /><span>{member.display_name}</span>{included && splitMode !== 'equal' && <input type="number" min="0" step={splitMode === 'percentage' || splitMode === 'exact' ? '.01' : '1'} value={values[member.user_id] ?? ''} placeholder={splitMode === 'exact' ? `Amount (${group.currency_code})` : splitMode === 'percentage' ? '%' : 'shares'} onChange={event => setValues(current => ({ ...current, [member.user_id]: event.target.value }))} onClick={event => event.stopPropagation()} />}</label> })}</div></section>
    <button className="primary-button full-button" type="submit" disabled={saving}>{saving ? 'Saving…' : 'Save schedule'}</button><button className="text-button schedule-cancel" type="button" onClick={onCancel}>Cancel</button>
  </form>
}
