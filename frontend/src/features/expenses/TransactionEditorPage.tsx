import { type FormEvent, useEffect, useRef, useState } from 'react'
import { useLocation, useParams, useNavigate, useSearchParams } from 'react-router-dom'
import { Check, ImagePlus, Mic, Repeat2, Sparkles, Square } from 'lucide-react'
import {
  api,
  type AIExpenseDraft,
  type Expense,
  type ExpenseCategory,
  type GroupDetail,
  type RecurrenceFrequency,
  type SplitPayload,
} from '../../api'
import { useAsync } from '../../hooks'
import { Avatar } from '../../components/ui/Avatar'
import { AppLayout } from '../../components/layout/AppLayout'
import { BackHeader } from '../../components/ui/BackHeader'
import { StatusView } from '../../components/ui/StatusView'
import { ErrorMessage } from '../../components/ui/ErrorMessage'
import { categoryIcons, formatMoney } from '../../presenters'

export type TransactionKind = 'expense' | 'income' | 'transfer'

export const minorToAmountInput = (amountMinor: number) => (amountMinor / 100).toFixed(2)

export function buildSplit(
  type: string,
  selected: string[],
  values: Record<string, string>,
  amountMinor: number,
): SplitPayload {
  if (type === 'exact') {
    return {
      type: 'exact',
      shares: selected.map((user_id, index) => {
        const enteredAmount = values[user_id]
        return {
          user_id,
          amount_minor: enteredAmount !== undefined && enteredAmount !== ''
            ? Math.round(Number(enteredAmount) * 100)
            : index === selected.length - 1
              ? amountMinor - Math.floor(amountMinor / selected.length) * (selected.length - 1)
              : Math.floor(amountMinor / selected.length),
        }
      }),
    }
  }
  if (type === 'percentage') {
    return {
      type: 'percentage',
      percentages: selected.map((user_id, index) => ({
        user_id,
        percentage: Number(
          values[user_id] ||
            (index === selected.length - 1
              ? 100 - (Math.floor(10000 / selected.length) * (selected.length - 1)) / 100
              : Math.floor(10000 / selected.length) / 100),
        ),
      })),
    }
  }
  if (type === 'shares') {
    return {
      type: 'shares',
      shares: selected.map((user_id) => ({
        user_id,
        shares: Number(values[user_id] || 1),
      })),
    }
  }
  return { type: 'equal', user_ids: selected }
}

export function TransactionEditorPage() {
  const { groupId = '' } = useParams()
  const navigate = useNavigate()
  const location = useLocation()
  const [params, setParams] = useSearchParams()
  const requestedType = params.get('type')
  const kind = (requestedType === 'transfer' || requestedType === 'income' ? requestedType : 'expense') as TransactionKind
  const editingId = params.get('edit')
  const navigationGroup = (location.state as { group?: GroupDetail } | null)?.group
  const preloaded = !editingId && navigationGroup?.id === groupId
    ? {
        group: navigationGroup,
        categories: (Object.keys(categoryIcons) as ExpenseCategory[]).map((key) => ({ key, icon_key: key })),
        editing: null,
      }
    : null

  const state = useAsync(async () => {
    if (preloaded) return preloaded
    const [group, categories, editing] = await Promise.all([
      api.getGroup(groupId),
      api.categories(),
      editingId ? api.getExpense(groupId, editingId) : Promise.resolve(null),
    ])
    return { group, categories, editing }
  }, [groupId, editingId])
  const data = preloaded ?? state.data

  const title = editingId
    ? `Edit ${kind}`
    : kind === 'transfer'
      ? 'Record repayment'
      : kind === 'income'
        ? 'Add income'
        : 'Add expense'

  return (
    <AppLayout nav={false}>
      <BackHeader title={title} />
      <StatusView loading={!data && state.loading} error={state.error} onRetry={state.reload}>
        {data && (
          <TransactionForm
            kind={kind}
            setKind={(next) => setParams({ type: next })}
            group={data.group}
            categories={data.categories.map((item) => item.key)}
            editing={data.editing}
            onSaved={(path) => navigate(path)}
          />
        )}
      </StatusView>
    </AppLayout>
  )
}

export function TransactionForm({
  kind,
  setKind,
  group,
  categories,
  editing,
  onSaved,
}: {
  kind: TransactionKind
  setKind: (kind: TransactionKind) => void
  group: GroupDetail
  categories: ExpenseCategory[]
  editing: Expense | null
  onSaved: (path: string) => void
}) {
  const [description, setDescription] = useState(editing?.description ?? '')
  const [amount, setAmount] = useState(editing ? (editing.amount_minor / 100).toFixed(2) : '')
  const [category, setCategory] = useState<ExpenseCategory>(editing?.category ?? 'other')
  const [payer, setPayer] = useState(editing?.paid_by_user_id ?? group.members[0]?.user_id ?? '')
  const [receiver, setReceiver] = useState(
    group.members.find((member) => member.user_id !== payer)?.user_id ?? '',
  )
  const [date, setDate] = useState(editing?.expense_date ?? new Date().toISOString().slice(0, 10))
  const [selected, setSelected] = useState(
    editing?.splits.map((item) => item.user_id) ?? group.members.map((member) => member.user_id),
  )
  const [splitMode, setSplitMode] = useState<'equal' | 'exact' | 'percentage' | 'shares'>(
    editing?.split_type ?? 'equal',
  )
  const [values, setValues] = useState<Record<string, string>>(() =>
    Object.fromEntries(
      editing?.splits.map((item) => [
        item.user_id,
        editing.split_type === 'exact' ? minorToAmountInput(item.amount_minor) : String(item.split_value),
      ]) ?? [],
    ),
  )
  const [aiText, setAiText] = useState('')
  const [aiParsing, setAiParsing] = useState(false)
  const [aiNotes, setAiNotes] = useState<string[]>([])
  const [images, setImages] = useState<File[]>([])
  const [recurring, setRecurring] = useState(false)
  const [frequency, setFrequency] = useState<RecurrenceFrequency>('monthly')
  const [intervalCount, setIntervalCount] = useState(1)
  const [endDate, setEndDate] = useState('')
  const [voiceState, setVoiceState] = useState<'idle' | 'recording' | 'processing'>('idle')
  const [recordingSeconds, setRecordingSeconds] = useState(0)

  const recorderRef = useRef<MediaRecorder | null>(null)
  const streamRef = useRef<MediaStream | null>(null)
  const chunksRef = useRef<Blob[]>([])
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null)
  const limitRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const amountMinor = Math.round(Number(amount || 0) * 100)
  const toggle = (id: string) =>
    setSelected((current) =>
      current.includes(id) ? current.filter((item) => item !== id) : [...current, id],
    )

  const stopVoiceResources = () => {
    streamRef.current?.getTracks().forEach((track) => track.stop())
    streamRef.current = null
    recorderRef.current = null
    if (timerRef.current) clearInterval(timerRef.current)
    if (limitRef.current) clearTimeout(limitRef.current)
    timerRef.current = null
    limitRef.current = null
  }

  useEffect(() => () => {
    if (recorderRef.current?.state === 'recording') {
      recorderRef.current.onstop = null
      recorderRef.current.stop()
    }
    stopVoiceResources()
  }, [])

  const applyAIDraft = (draft: AIExpenseDraft) => {
    setKind(draft.transaction_type)
    if (draft.description) setDescription(draft.description)
    if (draft.amount_minor) setAmount((draft.amount_minor / 100).toFixed(2))
    setCategory(draft.category)
    setPayer(draft.paid_by_user_id)
    setDate(draft.expense_date)
    if (draft.received_by_user_id) setReceiver(draft.received_by_user_id)
    if (draft.split) {
      setSplitMode(draft.split.type)
      if (draft.split.type === 'equal') {
        setSelected(draft.split.user_ids)
        setValues({})
      } else if (draft.split.type === 'exact') {
        setSelected(draft.split.shares.map((item) => item.user_id))
        setValues(
          Object.fromEntries(
            draft.split.shares.map((item) => [item.user_id, minorToAmountInput(item.amount_minor)]),
          ),
        )
      } else if (draft.split.type === 'percentage') {
        setSelected(draft.split.percentages.map((item) => item.user_id))
        setValues(
          Object.fromEntries(
            draft.split.percentages.map((item) => [item.user_id, String(item.percentage)]),
          ),
        )
      } else {
        setSelected(draft.split.shares.map((item) => item.user_id))
        setValues(
          Object.fromEntries(
            draft.split.shares.map((item) => [item.user_id, String(item.shares)]),
          ),
        )
      }
    }
    if (draft.transcript) setAiText(draft.transcript)
    setAiNotes([
      ...draft.assumptions,
      ...draft.missing_fields.map((field) => `Please complete the ${field} field.`),
    ])
  }

  const parseWithAI = async () => {
    if (aiText.trim().length < 3) {
      setError('Describe the expense in a few words.')
      return
    }
    setAiParsing(true)
    setError(null)
    setAiNotes([])
    try {
      const draft = await api.parseExpense(group.id, aiText.trim(), kind)
      applyAIDraft(draft)
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not interpret the expense.')
    } finally {
      setAiParsing(false)
    }
  }

  const startVoice = async () => {
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === 'undefined') {
      setError('Voice recording is not supported by this browser.')
      return
    }
    setError(null)
    setAiNotes([])
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      const candidates = [
        'audio/webm;codecs=opus',
        'audio/mp4',
        'audio/ogg;codecs=opus',
        'audio/webm',
      ]
      const mimeType = candidates.find((type) => MediaRecorder.isTypeSupported(type))
      const recorder = mimeType ? new MediaRecorder(stream, { mimeType }) : new MediaRecorder(stream)
      streamRef.current = stream
      recorderRef.current = recorder
      chunksRef.current = []

      recorder.ondataavailable = (event) => {
        if (event.data.size) chunksRef.current.push(event.data)
      }
      recorder.onerror = () => {
        stopVoiceResources()
        setVoiceState('idle')
        setError('The recording could not be captured.')
      }
      recorder.onstop = async () => {
        const audio = new Blob(chunksRef.current, { type: recorder.mimeType || 'audio/webm' })
        stopVoiceResources()
        if (!audio.size) {
          setVoiceState('idle')
          setError('No audio was recorded.')
          return
        }
        setVoiceState('processing')
        try {
          applyAIDraft(await api.parseVoiceExpense(group.id, audio, kind))
        } catch (reason) {
          setError(reason instanceof Error ? reason.message : 'Could not interpret the recording.')
        } finally {
          setVoiceState('idle')
        }
      }
      recorder.start(250)
      setRecordingSeconds(0)
      setVoiceState('recording')
      timerRef.current = setInterval(() => setRecordingSeconds((seconds) => seconds + 1), 1000)
      limitRef.current = setTimeout(() => {
        if (recorder.state === 'recording') recorder.stop()
      }, 60_000)
    } catch (reason) {
      stopVoiceResources()
      setVoiceState('idle')
      setError(
        reason instanceof DOMException && reason.name === 'NotAllowedError'
          ? 'Allow microphone access to record an expense.'
          : 'Could not access the microphone.',
      )
    }
  }

  const stopVoice = () => {
    if (recorderRef.current?.state === 'recording') recorderRef.current.stop()
  }

  const chooseImages = (files: FileList | null) => {
    const next = [...(files ? Array.from(files) : [])].filter((file) =>
      ['image/jpeg', 'image/png', 'image/webp'].includes(file.type),
    )
    if (next.some((file) => file.size > 10 * 1024 * 1024) || images.length + next.length > 5) {
      setError('Choose up to 5 JPEG, PNG, or WebP images, each no larger than 10 MB.')
      return
    }
    setImages((current) => [...current, ...next])
    setError(null)
  }

  const parseWithImage = async () => {
    if (!images[0]) {
      setError('Choose a bill or payment screenshot first.')
      return
    }
    if (!aiText.trim()) {
      setError('Add a short instruction describing who paid or received and who is included.')
      return
    }
    setAiParsing(true)
    setError(null)
    setAiNotes([])
    try {
      applyAIDraft(await api.parseTransactionImage(group.id, images[0], aiText.trim(), kind))
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not read the image.')
    } finally {
      setAiParsing(false)
    }
  }

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    setSaving(true)
    setError(null)
    try {
      if (kind === 'transfer') {
        const saved = await api.createSettlement(group.id, {
          paid_by_user_id: payer,
          received_by_user_id: receiver,
          amount_minor: amountMinor,
          settlement_date: date,
          note: description || undefined,
        })
        try {
          await Promise.all(
            images.map((image) => api.uploadAttachment(group.id, 'settlement', saved.id, image)),
          )
        } catch {
          window.alert('The repayment was saved, but one or more images could not be uploaded.')
        }
        onSaved(`/groups/${group.id}/settlements`)
      } else {
        if (!selected.length) throw new Error('Select at least one participant.')
        const split = buildSplit(splitMode, selected, values, amountMinor)
        if (split.type === 'exact' && split.shares.reduce((total, share) => total + share.amount_minor, 0) !== amountMinor) {
          throw new Error(`Exact amounts must add up to ${formatMoney(amountMinor, group.currency_code)}.`)
        }
        const body = {
          transaction_type: kind,
          description,
          category,
          amount_minor: amountMinor,
          paid_by_user_id: payer,
          expense_date: date,
          split,
        }
        if (recurring && !editing) {
          await api.createRecurring(group.id, {
            ...body,
            frequency,
            interval_count: intervalCount,
            start_date: date,
            end_date: endDate || null,
          })
          onSaved(`/groups/${group.id}`)
          return
        }
        const saved = editing
          ? await api.updateExpense(group.id, editing.id, body)
          : await api.createExpense(group.id, body)
        if (!editing) {
          try {
            await Promise.all(
              images.map((image) => api.uploadAttachment(group.id, 'expense', saved.id, image)),
            )
          } catch {
            window.alert(`The ${kind} was saved, but one or more images could not be uploaded.`)
          }
        }
        onSaved(`/groups/${group.id}/expenses/${saved.id}`)
      }
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not save the transaction.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <form className="editor" onSubmit={submit}>
      {!editing && (
        <div className="segmented editor-tabs">
          <button
            className={kind === 'expense' ? 'selected' : ''}
            type="button"
            onClick={() => setKind('expense')}
          >
            Expense
          </button>
          <button
            className={kind === 'income' ? 'selected' : ''}
            type="button"
            onClick={() => setKind('income')}
          >
            Income
          </button>
          <button
            className={kind === 'transfer' ? 'selected' : ''}
            type="button"
            onClick={() => setKind('transfer')}
          >
            Repayment
          </button>
        </div>
      )}

      {!editing && (
        <section className={`ai-expense-card${voiceState === 'recording' ? ' is-recording' : ''}`}>
          <div className="ai-expense-heading">
            <span>
              <Sparkles size={18} />
            </span>
            <div>
              <b>Add with AI</b>
              <small>Type, speak, or attach an image with a short instruction.</small>
            </div>
          </div>
          <textarea
            value={aiText}
            onChange={(event) => setAiText(event.target.value)}
            maxLength={1000}
            rows={3}
            placeholder={
              kind === 'transfer'
                ? 'e.g. I paid John; this screenshot is the payment confirmation'
                : kind === 'income'
                  ? 'e.g. Alex received this hotel refund, shared with everyone'
                  : 'e.g. I paid; split between me, John, Tom and Dave'
            }
          />
          <div className="ai-expense-actions">
            <button
              className="secondary-button"
              type="button"
              disabled={aiParsing || voiceState !== 'idle'}
              onClick={parseWithAI}
            >
              <Sparkles size={16} />
              {aiParsing ? 'Understanding…' : `Fill ${kind} form`}
            </button>
            {images[0] && (
              <button
                className="secondary-button"
                type="button"
                disabled={aiParsing || voiceState !== 'idle'}
                onClick={parseWithImage}
              >
                <ImagePlus size={16} /> Read first image
              </button>
            )}
            {voiceState === 'recording' ? (
              <button className="voice-button recording" type="button" onClick={stopVoice}>
                <Square size={15} fill="currentColor" /> Stop{' '}
                <span>
                  {Math.floor(recordingSeconds / 60)}:
                  {String(recordingSeconds % 60).padStart(2, '0')}
                </span>
              </button>
            ) : (
              <button
                className="voice-button"
                type="button"
                disabled={aiParsing || voiceState === 'processing'}
                onClick={startVoice}
              >
                <Mic size={17} />
                {voiceState === 'processing' ? 'Understanding voice…' : `Record ${kind}`}
              </button>
            )}
          </div>
          {voiceState === 'recording' && (
            <p className="recording-hint">
              <i /> Listening… Speak naturally, then press stop.
            </p>
          )}
          {aiNotes.length > 0 && (
            <div className="ai-review-note">
              <b>Review before adding</b>
              {aiNotes.map((note) => (
                <span key={note}>{note}</span>
              ))}
            </div>
          )}
        </section>
      )}

      {!editing && !recurring && (
        <section className="transaction-images">
          <div className="section-title compact">
            <div>
              <p className="eyebrow">Attachments</p>
              <h2>Bills and payment screenshots</h2>
            </div>
            <label className="secondary-button">
              <ImagePlus size={17} /> Add images
              <input
                type="file"
                accept="image/jpeg,image/png,image/webp"
                multiple
                onChange={(event) => {
                  chooseImages(event.target.files)
                  event.target.value = ''
                }}
              />
            </label>
          </div>
          {images.length > 0 && (
            <div className="selected-images">
              {images.map((image, index) => (
                <span key={`${image.name}-${index}`}>
                  <ImagePlus size={15} />
                  {image.name}
                  <button
                    type="button"
                    onClick={() =>
                      setImages((current) => current.filter((_, itemIndex) => itemIndex !== index))
                    }
                  >
                    ×
                  </button>
                </span>
              ))}
            </div>
          )}
        </section>
      )}

      <section className="editor-card">
        <label className="field wide-field no-actions">
          <span>{kind === 'transfer' ? 'Note' : 'Title'}</span>
          <input
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            placeholder={
              kind === 'transfer'
                ? 'Optional repayment note'
                : kind === 'income'
                  ? 'e.g. Hotel refund'
                  : 'e.g. Dinner'
            }
            required={kind !== 'transfer'}
          />
        </label>
        {kind !== 'transfer' && (
          <label className="field">
            <span>Category</span>
            <select
              value={category}
              onChange={(event) => setCategory(event.target.value as ExpenseCategory)}
            >
              {categories.map((item) => (
                <option value={item} key={item}>
                  {item}
                </option>
              ))}
            </select>
          </label>
        )}
        <label className="field amount-field">
          <span>Amount</span>
          <div>
            <b>{group.currency_code}</b>
            <input
              inputMode="decimal"
              value={amount}
              onChange={(event) => setAmount(event.target.value)}
              placeholder="0.00"
              required
            />
          </div>
        </label>
        <label className="field">
          <span>{kind === 'income' ? 'Received by' : 'Paid by'}</span>
          <select value={payer} onChange={(event) => setPayer(event.target.value)}>
            {group.members.map((member) => (
              <option value={member.user_id} key={member.user_id}>
                {member.display_name}
              </option>
            ))}
          </select>
        </label>
        {kind === 'transfer' ? (
          <label className="field">
            <span>Received by</span>
            <select value={receiver} onChange={(event) => setReceiver(event.target.value)}>
              {group.members
                .filter((member) => member.user_id !== payer)
                .map((member) => (
                  <option value={member.user_id} key={member.user_id}>
                    {member.display_name}
                  </option>
                ))}
            </select>
          </label>
        ) : (
          <label className="field">
            <span>When</span>
            <input type="date" value={date} onChange={(event) => setDate(event.target.value)} />
          </label>
        )}
        {kind === 'transfer' && (
          <label className="field">
            <span>When</span>
            <input type="date" value={date} onChange={(event) => setDate(event.target.value)} />
          </label>
        )}
      </section>

      {kind !== 'transfer' && (
        <section className="participants-editor">
          <div className="section-title compact">
            <div>
              <p className="eyebrow">Split</p>
              <h2>{kind === 'income' ? 'Who shares this income?' : 'Who is included?'}</h2>
            </div>
            <select
              className="compact-select"
              value={splitMode}
              onChange={(event) =>
                setSplitMode(
                  event.target.value as 'equal' | 'exact' | 'percentage' | 'shares',
                )
              }
            >
              <option value="equal">Equal shares</option>
              <option value="exact">Exact amounts</option>
              <option value="percentage">Percentages</option>
              <option value="shares">Shares</option>
            </select>
          </div>
          {group.members.map((member) => {
            const included = selected.includes(member.user_id)
            return (
              <article
                className={`participant-toggle${included ? ' selected' : ''}`}
                key={member.user_id}
              >
                <button
                  className="check-box"
                  type="button"
                  onClick={() => toggle(member.user_id)}
                  aria-label={`${included ? 'Exclude' : 'Include'} ${member.display_name}`}
                >
                  {included && <Check size={16} />}
                </button>
                <Avatar person={member} />
                <b>{member.display_name}</b>
                {included && splitMode !== 'equal' ? (
                  <input
                    className="split-input"
                    type="number"
                    min="0"
                    step={splitMode === 'percentage' || splitMode === 'exact' ? '.01' : '1'}
                    value={values[member.user_id] ?? ''}
                    onChange={(event) =>
                      setValues((current) => ({
                        ...current,
                        [member.user_id]: event.target.value,
                      }))
                    }
                    placeholder={
                      splitMode === 'percentage'
                        ? '%'
                        : splitMode === 'exact'
                          ? `Amount (${group.currency_code})`
                          : 'shares'
                    }
                  />
                ) : (
                  <span>{included ? 'Included' : 'Not included'}</span>
                )}
              </article>
            )
          })}
        </section>
      )}

      {!editing && kind !== 'transfer' && (
        <section className="recurring-editor">
          <label className="recurring-toggle">
            <span>
              <Repeat2 size={19} />
              <span>
                <b>Repeat this {kind}</b>
                <small>Use the same amount and split automatically.</small>
              </span>
            </span>
            <input
              type="checkbox"
              checked={recurring}
              onChange={(event) => {
                setRecurring(event.target.checked)
                if (event.target.checked) setImages([])
              }}
            />
          </label>
          {recurring && (
            <div className="recurring-fields">
              <label className="field">
                <span>Repeat</span>
                <select
                  value={frequency}
                  onChange={(event) =>
                    setFrequency(event.target.value as RecurrenceFrequency)
                  }
                >
                  <option value="daily">Daily</option>
                  <option value="weekly">Weekly</option>
                  <option value="monthly">Monthly</option>
                  <option value="yearly">Yearly</option>
                </select>
              </label>
              <label className="field">
                <span>Every</span>
                <input
                  type="number"
                  min="1"
                  max="365"
                  value={intervalCount}
                  onChange={(event) => setIntervalCount(Number(event.target.value))}
                />
              </label>
              <label className="field">
                <span>End date (optional)</span>
                <input
                  type="date"
                  min={date}
                  value={endDate}
                  onChange={(event) => setEndDate(event.target.value)}
                />
              </label>
              <p>
                The first occurrence is created on the start date. Attachments can be added to each
                generated transaction afterward.
              </p>
            </div>
          )}
        </section>
      )}

      <ErrorMessage error={error} />
      <button className="primary-button full-button" type="submit" disabled={saving}>
        {saving
          ? 'Saving…'
          : editing
            ? 'Save changes'
            : kind === 'transfer'
              ? 'Record repayment'
              : recurring
                ? `Create recurring ${kind}`
                : kind === 'income'
                  ? 'Add income'
                  : 'Add expense'}
      </button>
    </form>
  )
}
