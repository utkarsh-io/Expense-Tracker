import { type FormEvent, type ReactNode, useEffect, useMemo, useRef, useState } from 'react'
import {
  ArrowLeft, Camera, ChartNoAxesColumnIncreasing, Check, ChevronRight, CircleDollarSign,
  Copy, HandCoins, ImagePlus, Link2, LogOut, Mic, MoreHorizontal, Plus, Repeat2, Search, Settings2, Sparkles, Square, Trash2,
  UserRound, UsersRound, WalletCards,
} from 'lucide-react'
import {
  BrowserRouter, Link, NavLink, Navigate, Route, Routes, useLocation, useNavigate,
  useParams, useSearchParams,
} from 'react-router-dom'
import {
  api, type BalancesResponse, type Expense, type ExpenseCategory,
  type GroupDetail, type GroupIcon, type GroupMember, type GroupSummary, type MemberBalance,
  type AIExpenseDraft, type RecurrenceFrequency, type RecurringTransaction, type SettlementSuggestion, type SplitPayload, type User,
} from './api'
import { AuthProvider, ProtectedRoute, useAuth } from './auth'
import { useAsync } from './hooks'
import { categoryIcons, colorForId, formatDate, formatMoney, groupColors, groupIcons } from './presenters'
import './App.css'

type Person = { user_id?: string; id?: string; display_name: string; avatar_initials: string; avatar_url: string | null }

function Avatar({ person, size = 'md' }: { person: Person; size?: 'sm' | 'md' | 'lg' }) {
  const id = person.user_id ?? person.id ?? person.display_name
  return person.avatar_url
    ? <img className={`avatar avatar-${size}`} src={person.avatar_url} alt="" />
    : <span className={`avatar avatar-${size}`} style={{ '--avatar': colorForId(id) } as React.CSSProperties}>{person.avatar_initials}</span>
}

function Brand({ compact = false }: { compact?: boolean }) {
  return <Link className={`brand${compact ? ' brand-compact' : ''}`} to="/" aria-label="Splitly home"><span className="brand-mark">s</span><span>splitly</span><b>+</b></Link>
}

const navItems = [
  { to: '/', label: 'Groups', icon: UsersRound },
  { to: '/requests', label: 'Repayments', icon: HandCoins },
  { to: '/overview', label: 'Overview', icon: ChartNoAxesColumnIncreasing },
  { to: '/profile', label: 'Profile', icon: UserRound },
]

function AppNavigation() {
  return <nav className="app-nav" aria-label="Main navigation">{navItems.map(({ to, label, icon: Icon }) => <NavLink className={({ isActive }) => `nav-item${isActive ? ' active' : ''}`} to={to} key={to} end={to === '/'}><Icon size={24} strokeWidth={2.1} /><span>{label}</span></NavLink>)}</nav>
}

function AppLayout({ children, nav = true, wide = false }: { children: ReactNode; nav?: boolean; wide?: boolean }) {
  return <div className={`app-shell${nav ? ' with-nav' : ''}`}><main className={`page-content${wide ? ' page-wide' : ''}`}>{children}</main>{nav && <AppNavigation />}</div>
}

function BackHeader({ title, action, fallback = '/' }: { title?: string; action?: ReactNode; fallback?: string }) {
  const navigate = useNavigate()
  return <header className="back-header"><button className="icon-button" type="button" onClick={() => window.history.length > 1 ? navigate(-1) : navigate(fallback)} aria-label="Go back"><ArrowLeft /></button>{title && <strong>{title}</strong>}<span className="header-action">{action}</span></header>
}

function PageTitle({ eyebrow, title, description }: { eyebrow: string; title: string; description: string }) {
  return <header className="page-title"><Brand compact /><p className="eyebrow">{eyebrow}</p><h1>{title}</h1><p>{description}</p></header>
}

function StatusView({ loading, error, onRetry, empty, children }: { loading: boolean; error: string | null; onRetry: () => void; empty?: boolean; children: ReactNode }) {
  if (loading) return <div className="content-status"><span className="loading-spinner" /><p>Loadingâ€¦</p></div>
  if (error) return <div className="content-status error"><strong>Couldnâ€™t load this page</strong><p>{error}</p><button className="secondary-button" onClick={onRetry}>Try again</button></div>
  if (empty) return <div className="empty-state"><CircleDollarSign /><h3>Nothing here yet</h3><p>Create the first item to get started.</p></div>
  return children
}

function ErrorMessage({ error }: { error: string | null }) {
  return error ? <p className="form-error">{error}</p> : null
}

function MemberStack({ members }: { members: GroupMember[] }) {
  return <span className="member-stack">{members.slice(0, 4).map((member) => <Avatar person={member} size="sm" key={member.user_id} />)}</span>
}

function GroupsPage() {
  const { user } = useAuth()
  const [searching, setSearching] = useState(false)
  const [query, setQuery] = useState('')
  const [summaries, setSummaries] = useState<Record<string, GroupSummary>>({})
  const state = useAsync(() => api.listGroups(), [])
  useEffect(() => {
    let active = true
    for (const group of state.data ?? []) {
      api.summary(group.id)
        .then((summary) => { if (active) setSummaries((current) => ({ ...current, [group.id]: summary })) })
        .catch(() => { /* A group card can render without its summary. */ })
    }
    return () => { active = false }
  }, [state.data])
  const visible = (state.data ?? []).filter((group) => `${group.name} ${group.description ?? ''}`.toLowerCase().includes(query.toLowerCase()))
  return <AppLayout wide>
    <header className="home-header"><Brand /><div className="home-actions"><button className={`icon-button${searching ? ' active' : ''}`} type="button" onClick={() => setSearching((value) => !value)} aria-label="Search groups"><Search /></button>{user && <Link className="mini-profile" to="/profile"><Avatar person={user} size="sm" /></Link>}</div></header>
    {searching && <label className="search-field"><Search size={18} /><input autoFocus value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search groups" /><button type="button" onClick={() => { setQuery(''); setSearching(false) }}>Close</button></label>}
    <section className="welcome-block"><p className="eyebrow">Good to see you, {user?.display_name.split(' ')[0]}</p><h1>Money is easier<br />when itâ€™s shared.</h1><p>Keep every trip, home and weekend settled without awkward spreadsheets.</p></section>
    <section className="section-block"><div className="section-title"><div><p className="eyebrow">Shared spaces</p><h2>{query ? 'Search results' : 'Your groups'}</h2></div><span className="count-pill">{visible.length}</span></div>
      <StatusView loading={state.loading} error={state.error} onRetry={state.reload} empty={!state.loading && !state.error && visible.length === 0 && !query}>
        <div className="group-grid">{visible.map((group) => { const summary = summaries[group.id]; return <Link className="group-card" to={`/groups/${group.id}`} key={group.id}><span className="group-icon" style={{ background: groupColors[group.icon_key] }}>{groupIcons[group.icon_key]}</span><span className="group-copy"><b>{group.name}</b><small>{group.description || `${summary?.member_count ?? 1} members Â· ${group.currency_code}`}</small><span className="group-meta">{summary ? `${summary.expense_count} expenses` : 'Loading balanceâ€¦'}</span></span>{summary && <span className={`balance-pill ${summary.current_user.net_balance_minor < 0 ? 'negative' : 'positive'}`}>{summary.current_user.net_balance_minor < 0 ? 'You owe ' : 'Your balance '}{formatMoney(Math.abs(summary.current_user.net_balance_minor), group.currency_code)}</span>}<ChevronRight className="chevron" /></Link> })}</div>
      </StatusView>
      {!state.loading && !state.error && visible.length === 0 && query && <div className="empty-state"><Search /><h3>No matching groups</h3><p>Try another search.</p></div>}
    </section><Link className="floating-action" to="/groups/new"><span><Plus /></span>Add group</Link>
  </AppLayout>
}

function GroupHero({ group }: { group: GroupDetail }) {
  return <section className="group-hero"><span className="hero-icon" style={{ background: groupColors[group.icon_key] }}>{groupIcons[group.icon_key]}</span><div><p className="eyebrow">Shared by {group.members.length} people</p><h1>{group.name}</h1><p>{group.description || `${group.currency_code} group`}</p></div><MemberStack members={group.members} /></section>
}

function GroupTabs({ active, groupId }: { active: 'expenses' | 'balances'; groupId: string }) {
  return <div className="segmented tabs-2"><Link className={active === 'expenses' ? 'selected' : ''} to={`/groups/${groupId}`}>Expenses</Link><Link className={active === 'balances' ? 'selected' : ''} to={`/groups/${groupId}/balances`}>Balances</Link></div>
}

function ExpenseRow({ expense, group }: { expense: Expense; group: GroupDetail }) {
  const payer = group.members.find((member) => member.user_id === expense.paid_by_user_id)
  const income = expense.transaction_type === 'income'
  return <Link className={`transaction-row${income ? ' income' : ''}`} to={`/groups/${group.id}/expenses/${expense.id}`}><span className="transaction-icon">{categoryIcons[expense.category]}</span><span className="transaction-copy"><b>{expense.description}</b><small>{expense.category.replace('_', ' ')} Â· {income ? 'received by' : 'paid by'} {payer?.display_name ?? 'Unknown'}</small></span><b className="transaction-amount">{income ? '+' : ''}{formatMoney(expense.amount_minor, expense.currency_code)}</b><ChevronRight className="chevron" size={19} /></Link>
}

function ExpensesView({ group, summary }: { group: GroupDetail; summary: GroupSummary }) {
  const [filtersOpen, setFiltersOpen] = useState(false)
  const [query, setQuery] = useState('')
  const [category, setCategory] = useState<ExpenseCategory | ''>('')
  const state = useAsync(() => api.listExpenses(group.id, { search: query || undefined, category: category || undefined }), [group.id, query, category])
  return <>
    <div className="stat-grid"><article className="stat-card"><small>Total spent</small><strong>{formatMoney(summary.total_expenses_minor, summary.currency_code)}</strong><span>{summary.expense_count} expenses Â· {formatMoney(summary.total_income_minor, summary.currency_code)} income</span></article><article className="stat-card accent"><small>Your expense share</small><strong>{formatMoney(summary.current_user.share_minor, summary.currency_code)}</strong><span>Your income share {formatMoney(summary.current_user.income_share_minor, summary.currency_code)}</span></article></div>
    <div className="list-heading"><div><p className="eyebrow">Activity</p><h2>Recent transactions</h2></div><button className={`filter-button${filtersOpen ? ' active' : ''}`} type="button" onClick={() => setFiltersOpen((value) => !value)}><Settings2 size={17} /> Filter</button></div>
    {filtersOpen && <div className="expense-filters"><label><Search size={17} /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search expenses" /></label><div>{(['', 'food', 'groceries', 'transport', 'accommodation', 'entertainment', 'shopping', 'travel', 'other'] as const).map((item) => <button className={category === item ? 'selected' : ''} type="button" onClick={() => setCategory(item)} key={item || 'all'}>{item || 'All'}</button>)}</div></div>}
    <StatusView loading={state.loading} error={state.error} onRetry={state.reload} empty={!state.data?.length}><section className="transaction-list"><h3>{state.data?.length ?? 0} transactions</h3>{state.data?.map((expense) => <ExpenseRow expense={expense} group={group} key={expense.id} />)}</section></StatusView>
    <Link className="floating-action" to={`/groups/${group.id}/transactions/new?type=expense`}><span><Plus /></span>Add transaction</Link>
  </>
}

function BalancePerson({ balance }: { balance: MemberBalance }) { return <Avatar person={{ user_id: balance.user_id, display_name: balance.display_name, avatar_initials: balance.avatar_initials, avatar_url: balance.avatar_url }} /> }

function BalancesView({ group, summary }: { group: GroupDetail; summary: GroupSummary }) {
  const state = useAsync(() => api.balances(group.id), [group.id])
  const net = summary.current_user.net_balance_minor
  return <>
    <Link className="balance-summary-card" to={`/groups/${group.id}/settlements`}><span className="summary-illustration"><CircleDollarSign /></span><span><small>Your position</small><strong>{net >= 0 ? 'You are owed ' : 'You owe '}{formatMoney(Math.abs(net), group.currency_code)}</strong><p>View the fewest transfers needed to settle up.</p></span><ChevronRight className="chevron" /></Link>
    <div className="list-heading"><div><p className="eyebrow">Net position</p><h2>Everyoneâ€™s balance</h2></div></div>
    <StatusView loading={state.loading} error={state.error} onRetry={state.reload} empty={!state.data?.balances.length}><div className="balance-list">{state.data?.balances.map((balance) => <article className="balance-row" key={balance.user_id}><BalancePerson balance={balance} /><span><b>{balance.display_name}</b><small>Paid {formatMoney(balance.total_paid_minor, group.currency_code)}</small></span><strong className={balance.net_balance_minor >= 0 ? 'positive-text' : 'negative-text'}>{formatMoney(balance.net_balance_minor, group.currency_code, true)}</strong></article>)}</div></StatusView>
    <Link className="primary-button full-button" to={`/groups/${group.id}/settlements`}>View suggested repayments</Link>
  </>
}

function GroupPage({ view }: { view: 'expenses' | 'balances' }) {
  const { groupId = '' } = useParams()
  const state = useAsync(async () => { await api.processRecurring(groupId); const [group, summary] = await Promise.all([api.getGroup(groupId), api.summary(groupId)]); return { group, summary } }, [groupId])
  return <AppLayout nav={false}><BackHeader action={<Link className="icon-button" to={`/groups/${groupId}/settings`} aria-label="Group settings"><MoreHorizontal /></Link>} /><StatusView loading={state.loading} error={state.error} onRetry={state.reload}>{state.data && <><GroupHero group={state.data.group} /><GroupTabs active={view} groupId={groupId} />{view === 'expenses' ? <ExpensesView group={state.data.group} summary={state.data.summary} /> : <BalancesView group={state.data.group} summary={state.data.summary} />}</>}</StatusView></AppLayout>
}

function ExpenseDetailPage() {
  const { expenseId = '', groupId = '' } = useParams()
  const navigate = useNavigate()
  const [mutationError, setMutationError] = useState<string | null>(null)
  const state = useAsync(async () => { const [group, expense, attachments] = await Promise.all([api.getGroup(groupId), api.getExpense(groupId, expenseId), api.listAttachments(groupId, 'expense', expenseId)]); return { group, expense, attachments } }, [groupId, expenseId])
  const remove = async () => { if (!window.confirm('Delete this expense?')) return; try { await api.deleteExpense(groupId, expenseId); navigate(`/groups/${groupId}`) } catch (error) { setMutationError(error instanceof Error ? error.message : 'Could not delete the expense.') } }
  const type = state.data?.expense.transaction_type ?? 'expense'
  return <AppLayout nav={false}><BackHeader title={type === 'income' ? 'Income details' : 'Expense details'} action={<Link className="text-button" to={`/groups/${groupId}/transactions/new?type=${type}&edit=${expenseId}`}>Edit</Link>} /><StatusView loading={state.loading} error={state.error} onRetry={state.reload}>{state.data && <><ExpenseDetails group={state.data.group} expense={state.data.expense} /><AttachmentGallery attachments={state.data.attachments} /></>}</StatusView><ErrorMessage error={mutationError} />{state.data && <button className="danger-button full-button" type="button" onClick={remove}><Trash2 size={17} /> Delete {type}</button>}</AppLayout>
}

function AttachmentGallery({ attachments }: { attachments: { id: string; url: string; original_filename: string }[] }) {
  if (!attachments.length) return null
  return <section className="detail-section"><h2>Images</h2><div className="attachment-gallery">{attachments.map((item) => <a href={item.url} target="_blank" rel="noreferrer" key={item.id}><img src={item.url} alt={item.original_filename} /><span>{item.original_filename}</span></a>)}</div></section>
}

function ExpenseDetails({ group, expense }: { group: GroupDetail; expense: Expense }) {
  const payer = group.members.find((member) => member.user_id === expense.paid_by_user_id)
  const income = expense.transaction_type === 'income'
  return <><section className="detail-hero"><span>{categoryIcons[expense.category]}</span><p className="eyebrow">{expense.transaction_type} Â· {expense.category}</p><h1>{expense.description}</h1><p>{formatDate(expense.expense_date)}</p><strong className={income ? 'positive-text' : ''}>{income ? '+' : ''}{formatMoney(expense.amount_minor, expense.currency_code)}</strong></section><section className="detail-section"><h2>{income ? 'Received by' : 'Paid by'}</h2><article className="person-amount-card">{payer && <Avatar person={payer} size="lg" />}<span><b>{payer?.display_name ?? 'Unknown member'}</b><small>{income ? 'Received for the group' : 'Paid for the group'}</small></span><strong>{formatMoney(expense.amount_minor, expense.currency_code)}</strong></article></section><section className="detail-section"><div className="section-title compact"><h2>Split between</h2><span>{expense.splits.length} people Â· {expense.split_type}</span></div><div className="split-list">{expense.splits.map((share) => { const member = group.members.find((item) => item.user_id === share.user_id); return <article key={share.user_id}>{member && <Avatar person={member} />}<span><b>{member?.display_name ?? 'Former member'}</b><small>{income ? 'income share' : `${expense.split_type} split`}</small></span><strong>{formatMoney(share.amount_minor, expense.currency_code)}</strong></article> })}</div></section></>
}

type TransactionKind = 'expense' | 'income' | 'transfer'

function buildSplit(type: string, selected: string[], values: Record<string, string>, amountMinor: number): SplitPayload {
  if (type === 'exact') return { type: 'exact', shares: selected.map((user_id, index) => ({ user_id, amount_minor: Number(values[user_id] || (index === selected.length - 1 ? amountMinor - Math.floor(amountMinor / selected.length) * (selected.length - 1) : Math.floor(amountMinor / selected.length))) })) }
  if (type === 'percentage') return { type: 'percentage', percentages: selected.map((user_id, index) => ({ user_id, percentage: Number(values[user_id] || (index === selected.length - 1 ? 100 - Math.floor(10000 / selected.length) * (selected.length - 1) / 100 : Math.floor(10000 / selected.length) / 100)) })) }
  if (type === 'shares') return { type: 'shares', shares: selected.map((user_id) => ({ user_id, shares: Number(values[user_id] || 1) })) }
  return { type: 'equal', user_ids: selected }
}

function TransactionEditorPage() {
  const { groupId = '' } = useParams()
  const navigate = useNavigate()
  const [params, setParams] = useSearchParams()
  const requestedType = params.get('type')
  const kind = (requestedType === 'transfer' || requestedType === 'income' ? requestedType : 'expense') as TransactionKind
  const editingId = params.get('edit')
  const state = useAsync(async () => { const [group, categories, editing] = await Promise.all([api.getGroup(groupId), api.categories(), editingId ? api.getExpense(groupId, editingId) : Promise.resolve(null)]); return { group, categories, editing } }, [groupId, editingId])
  const title = editingId ? `Edit ${kind}` : kind === 'transfer' ? 'Record repayment' : kind === 'income' ? 'Add income' : 'Add expense'
  return <AppLayout nav={false}><BackHeader title={title} /><StatusView loading={state.loading} error={state.error} onRetry={state.reload}>{state.data && <TransactionForm kind={kind} setKind={(next) => setParams({ type: next })} group={state.data.group} categories={state.data.categories.map((item) => item.key)} editing={state.data.editing} onSaved={(path) => navigate(path)} />}</StatusView></AppLayout>
}

function TransactionForm({ kind, setKind, group, categories, editing, onSaved }: { kind: TransactionKind; setKind: (kind: TransactionKind) => void; group: GroupDetail; categories: ExpenseCategory[]; editing: Expense | null; onSaved: (path: string) => void }) {
  const [description, setDescription] = useState(editing?.description ?? '')
  const [amount, setAmount] = useState(editing ? (editing.amount_minor / 100).toFixed(2) : '')
  const [category, setCategory] = useState<ExpenseCategory>(editing?.category ?? 'other')
  const [payer, setPayer] = useState(editing?.paid_by_user_id ?? group.members[0]?.user_id ?? '')
  const [receiver, setReceiver] = useState(group.members.find((member) => member.user_id !== payer)?.user_id ?? '')
  const [date, setDate] = useState(editing?.expense_date ?? new Date().toISOString().slice(0, 10))
  const [selected, setSelected] = useState(editing?.splits.map((item) => item.user_id) ?? group.members.map((member) => member.user_id))
  const [splitMode, setSplitMode] = useState<'equal' | 'exact' | 'percentage' | 'shares'>(editing?.split_type ?? 'equal')
  const [values, setValues] = useState<Record<string, string>>(() => Object.fromEntries(editing?.splits.map((item) => [item.user_id, editing.split_type === 'exact' ? String(item.amount_minor) : String(item.split_value)]) ?? []))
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
  const toggle = (id: string) => setSelected((current) => current.includes(id) ? current.filter((item) => item !== id) : [...current, id])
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
    setCategory(draft.category); setPayer(draft.paid_by_user_id); setDate(draft.expense_date)
    if (draft.received_by_user_id) setReceiver(draft.received_by_user_id)
    if (draft.split) {
      setSplitMode(draft.split.type)
      if (draft.split.type === 'equal') {
        setSelected(draft.split.user_ids); setValues({})
      } else if (draft.split.type === 'exact') {
        setSelected(draft.split.shares.map((item) => item.user_id)); setValues(Object.fromEntries(draft.split.shares.map((item) => [item.user_id, String(item.amount_minor)])))
      } else if (draft.split.type === 'percentage') {
        setSelected(draft.split.percentages.map((item) => item.user_id)); setValues(Object.fromEntries(draft.split.percentages.map((item) => [item.user_id, String(item.percentage)])))
      } else {
        setSelected(draft.split.shares.map((item) => item.user_id)); setValues(Object.fromEntries(draft.split.shares.map((item) => [item.user_id, String(item.shares)])))
      }
    }
    if (draft.transcript) setAiText(draft.transcript)
    setAiNotes([...draft.assumptions, ...draft.missing_fields.map((field) => `Please complete the ${field} field.`)])
  }
  const parseWithAI = async () => {
    if (aiText.trim().length < 3) { setError('Describe the expense in a few words.'); return }
    setAiParsing(true); setError(null); setAiNotes([])
    try {
      const draft = await api.parseExpense(group.id, aiText.trim(), kind)
      applyAIDraft(draft)
    } catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not interpret the expense.') }
    finally { setAiParsing(false) }
  }
  const startVoice = async () => {
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === 'undefined') {
      setError('Voice recording is not supported by this browser.'); return
    }
    setError(null); setAiNotes([])
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      const candidates = ['audio/webm;codecs=opus', 'audio/mp4', 'audio/ogg;codecs=opus', 'audio/webm']
      const mimeType = candidates.find((type) => MediaRecorder.isTypeSupported(type))
      const recorder = mimeType ? new MediaRecorder(stream, { mimeType }) : new MediaRecorder(stream)
      streamRef.current = stream; recorderRef.current = recorder; chunksRef.current = []
      recorder.ondataavailable = (event) => { if (event.data.size) chunksRef.current.push(event.data) }
      recorder.onerror = () => { stopVoiceResources(); setVoiceState('idle'); setError('The recording could not be captured.') }
      recorder.onstop = async () => {
        const audio = new Blob(chunksRef.current, { type: recorder.mimeType || 'audio/webm' })
        stopVoiceResources()
        if (!audio.size) { setVoiceState('idle'); setError('No audio was recorded.'); return }
        setVoiceState('processing')
        try { applyAIDraft(await api.parseVoiceExpense(group.id, audio, kind)) }
        catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not interpret the recording.') }
        finally { setVoiceState('idle') }
      }
      recorder.start(250); setRecordingSeconds(0); setVoiceState('recording')
      timerRef.current = setInterval(() => setRecordingSeconds((seconds) => seconds + 1), 1000)
      limitRef.current = setTimeout(() => { if (recorder.state === 'recording') recorder.stop() }, 60_000)
    } catch (reason) {
      stopVoiceResources(); setVoiceState('idle')
      setError(reason instanceof DOMException && reason.name === 'NotAllowedError' ? 'Allow microphone access to record an expense.' : 'Could not access the microphone.')
    }
  }
  const stopVoice = () => { if (recorderRef.current?.state === 'recording') recorderRef.current.stop() }
  const chooseImages = (files: FileList | null) => {
    const next = [...(files ? Array.from(files) : [])].filter((file) => ['image/jpeg', 'image/png', 'image/webp'].includes(file.type))
    if (next.some((file) => file.size > 10 * 1024 * 1024) || images.length + next.length > 5) { setError('Choose up to 5 JPEG, PNG, or WebP images, each no larger than 10 MB.'); return }
    setImages((current) => [...current, ...next]); setError(null)
  }
  const parseWithImage = async () => {
    if (!images[0]) { setError('Choose a bill or payment screenshot first.'); return }
    if (!aiText.trim()) { setError('Add a short instruction describing who paid or received and who is included.'); return }
    setAiParsing(true); setError(null); setAiNotes([])
    try { applyAIDraft(await api.parseTransactionImage(group.id, images[0], aiText.trim(), kind)) }
    catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not read the image.') }
    finally { setAiParsing(false) }
  }
  const submit = async (event: FormEvent) => {
    event.preventDefault(); setSaving(true); setError(null)
    try {
      if (kind === 'transfer') {
        const saved = await api.createSettlement(group.id, { paid_by_user_id: payer, received_by_user_id: receiver, amount_minor: amountMinor, settlement_date: date, note: description || undefined })
        try { await Promise.all(images.map((image) => api.uploadAttachment(group.id, 'settlement', saved.id, image))) } catch { window.alert('The repayment was saved, but one or more images could not be uploaded.') }
        onSaved(`/groups/${group.id}/settlements`)
      } else {
        if (!selected.length) throw new Error('Select at least one participant.')
        const body = { transaction_type: kind, description, category, amount_minor: amountMinor, paid_by_user_id: payer, expense_date: date, split: buildSplit(splitMode, selected, values, amountMinor) }
        if (recurring && !editing) {
          await api.createRecurring(group.id, { ...body, frequency, interval_count: intervalCount, start_date: date, end_date: endDate || null })
          onSaved(`/groups/${group.id}`)
          return
        }
        const saved = editing ? await api.updateExpense(group.id, editing.id, body) : await api.createExpense(group.id, body)
        if (!editing) { try { await Promise.all(images.map((image) => api.uploadAttachment(group.id, 'expense', saved.id, image))) } catch { window.alert(`The ${kind} was saved, but one or more images could not be uploaded.`) } }
        onSaved(`/groups/${group.id}/expenses/${saved.id}`)
      }
    } catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not save the transaction.') }
    finally { setSaving(false) }
  }
  return <form className="editor" onSubmit={submit}>
    {!editing && <div className="segmented editor-tabs"><button className={kind === 'expense' ? 'selected' : ''} type="button" onClick={() => setKind('expense')}>Expense</button><button className={kind === 'income' ? 'selected' : ''} type="button" onClick={() => setKind('income')}>Income</button><button className={kind === 'transfer' ? 'selected' : ''} type="button" onClick={() => setKind('transfer')}>Repayment</button></div>}
    {!editing && <section className={`ai-expense-card${voiceState === 'recording' ? ' is-recording' : ''}`}><div className="ai-expense-heading"><span><Sparkles size={18} /></span><div><b>Add with AI</b><small>Type, speak, or attach an image with a short instruction.</small></div></div><textarea value={aiText} onChange={(event) => setAiText(event.target.value)} maxLength={1000} rows={3} placeholder={kind === 'transfer' ? 'e.g. I paid John; this screenshot is the payment confirmation' : kind === 'income' ? 'e.g. Alex received this hotel refund, shared with everyone' : 'e.g. I paid; split between me, John, Tom and Dave'} /><div className="ai-expense-actions"><button className="secondary-button" type="button" disabled={aiParsing || voiceState !== 'idle'} onClick={parseWithAI}><Sparkles size={16} />{aiParsing ? 'Understandingâ€¦' : `Fill ${kind} form`}</button>{images[0] && <button className="secondary-button" type="button" disabled={aiParsing || voiceState !== 'idle'} onClick={parseWithImage}><ImagePlus size={16} /> Read first image</button>}{voiceState === 'recording' ? <button className="voice-button recording" type="button" onClick={stopVoice}><Square size={15} fill="currentColor" /> Stop <span>{Math.floor(recordingSeconds / 60)}:{String(recordingSeconds % 60).padStart(2, '0')}</span></button> : <button className="voice-button" type="button" disabled={aiParsing || voiceState === 'processing'} onClick={startVoice}><Mic size={17} />{voiceState === 'processing' ? 'Understanding voiceâ€¦' : `Record ${kind}`}</button>}</div>{voiceState === 'recording' && <p className="recording-hint"><i /> Listeningâ€¦ Speak naturally, then press stop.</p>}{aiNotes.length > 0 && <div className="ai-review-note"><b>Review before adding</b>{aiNotes.map((note) => <span key={note}>{note}</span>)}</div>}</section>}
    {!editing && !recurring && <section className="transaction-images"><div className="section-title compact"><div><p className="eyebrow">Attachments</p><h2>Bills and payment screenshots</h2></div><label className="secondary-button"><ImagePlus size={17} /> Add images<input type="file" accept="image/jpeg,image/png,image/webp" multiple onChange={(event) => { chooseImages(event.target.files); event.target.value = '' }} /></label></div>{images.length > 0 && <div className="selected-images">{images.map((image, index) => <span key={`${image.name}-${index}`}><ImagePlus size={15} />{image.name}<button type="button" onClick={() => setImages((current) => current.filter((_, itemIndex) => itemIndex !== index))}>Ã—</button></span>)}</div>}</section>}
    <section className="editor-card"><label className="field wide-field no-actions"><span>{kind === 'transfer' ? 'Note' : 'Title'}</span><input value={description} onChange={(event) => setDescription(event.target.value)} placeholder={kind === 'transfer' ? 'Optional repayment note' : kind === 'income' ? 'e.g. Hotel refund' : 'e.g. Dinner'} required={kind !== 'transfer'} /></label>{kind !== 'transfer' && <label className="field"><span>Category</span><select value={category} onChange={(event) => setCategory(event.target.value as ExpenseCategory)}>{categories.map((item) => <option value={item} key={item}>{item}</option>)}</select></label>}<label className="field amount-field"><span>Amount</span><div><b>{group.currency_code}</b><input inputMode="decimal" value={amount} onChange={(event) => setAmount(event.target.value)} placeholder="0.00" required /></div></label><label className="field"><span>{kind === 'income' ? 'Received by' : 'Paid by'}</span><select value={payer} onChange={(event) => setPayer(event.target.value)}>{group.members.map((member) => <option value={member.user_id} key={member.user_id}>{member.display_name}</option>)}</select></label>{kind === 'transfer' ? <label className="field"><span>Received by</span><select value={receiver} onChange={(event) => setReceiver(event.target.value)}>{group.members.filter((member) => member.user_id !== payer).map((member) => <option value={member.user_id} key={member.user_id}>{member.display_name}</option>)}</select></label> : <label className="field"><span>When</span><input type="date" value={date} onChange={(event) => setDate(event.target.value)} /></label>}{kind === 'transfer' && <label className="field"><span>When</span><input type="date" value={date} onChange={(event) => setDate(event.target.value)} /></label>}</section>
    {kind !== 'transfer' && <section className="participants-editor"><div className="section-title compact"><div><p className="eyebrow">Split</p><h2>{kind === 'income' ? 'Who shares this income?' : 'Who is included?'}</h2></div><select className="compact-select" value={splitMode} onChange={(event) => setSplitMode(event.target.value as 'equal' | 'exact' | 'percentage' | 'shares')}><option value="equal">Equal shares</option><option value="exact">Exact amounts</option><option value="percentage">Percentages</option><option value="shares">Shares</option></select></div>{group.members.map((member) => { const included = selected.includes(member.user_id); return <article className={`participant-toggle${included ? ' selected' : ''}`} key={member.user_id}><button className="check-box" type="button" onClick={() => toggle(member.user_id)} aria-label={`${included ? 'Exclude' : 'Include'} ${member.display_name}`}>{included && <Check size={16} />}</button><Avatar person={member} /><b>{member.display_name}</b>{included && splitMode !== 'equal' ? <input className="split-input" type="number" min="0" step={splitMode === 'percentage' ? '.01' : '1'} value={values[member.user_id] ?? ''} onChange={(event) => setValues((current) => ({ ...current, [member.user_id]: event.target.value }))} placeholder={splitMode === 'percentage' ? '%' : splitMode === 'exact' ? 'minor units' : 'shares'} /> : <span>{included ? 'Included' : 'Not included'}</span>}</article> })}</section>}
    {!editing && kind !== 'transfer' && <section className="recurring-editor"><label className="recurring-toggle"><span><Repeat2 size={19} /><span><b>Repeat this {kind}</b><small>Use the same amount and split automatically.</small></span></span><input type="checkbox" checked={recurring} onChange={(event) => { setRecurring(event.target.checked); if (event.target.checked) setImages([]) }} /></label>{recurring && <div className="recurring-fields"><label className="field"><span>Repeat</span><select value={frequency} onChange={(event) => setFrequency(event.target.value as RecurrenceFrequency)}><option value="daily">Daily</option><option value="weekly">Weekly</option><option value="monthly">Monthly</option><option value="yearly">Yearly</option></select></label><label className="field"><span>Every</span><input type="number" min="1" max="365" value={intervalCount} onChange={(event) => setIntervalCount(Number(event.target.value))} /></label><label className="field"><span>End date (optional)</span><input type="date" min={date} value={endDate} onChange={(event) => setEndDate(event.target.value)} /></label><p>The first occurrence is created on the start date. Attachments can be added to each generated transaction afterward.</p></div>}</section>}
    <ErrorMessage error={error} /><button className="primary-button full-button" type="submit" disabled={saving}>{saving ? 'Savingâ€¦' : editing ? 'Save changes' : kind === 'transfer' ? 'Record repayment' : recurring ? `Create recurring ${kind}` : kind === 'income' ? 'Add income' : 'Add expense'}</button>
  </form>
}

function SettlementsPage() {
  const { groupId = '' } = useParams()
  const [mutationError, setMutationError] = useState<string | null>(null)
  const state = useAsync(async () => { const [group, balances, suggestions, rawHistory] = await Promise.all([api.getGroup(groupId), api.balances(groupId), api.suggestions(groupId), api.listSettlements(groupId)]); const history = await Promise.all(rawHistory.map(async (item) => ({ ...item, attachments: await api.listAttachments(groupId, 'settlement', item.id) }))); return { group, balances, suggestions, history } }, [groupId])
  const record = async (suggestion: SettlementSuggestion) => { setMutationError(null); try { await api.createSettlement(groupId, { paid_by_user_id: suggestion.from_user_id, received_by_user_id: suggestion.to_user_id, amount_minor: suggestion.amount_minor, settlement_date: new Date().toISOString().slice(0,10), note: 'Recorded from suggested repayment' }); state.reload() } catch (error) { setMutationError(error instanceof Error ? error.message : 'Could not record repayment.') } }
  return <AppLayout nav={false}><BackHeader title="Repayments" /><StatusView loading={state.loading} error={state.error} onRetry={state.reload}>{state.data && <SettlementContent data={state.data} onRecord={record} />}</StatusView><ErrorMessage error={mutationError} /></AppLayout>
}

function SettlementContent({ data, onRecord }: { data: { group: GroupDetail; balances: BalancesResponse; suggestions: { settlements: SettlementSuggestion[] }; history: { id: string; paid_by_user_id: string; received_by_user_id: string; amount_minor: number; settlement_date: string; attachments: { id: string; url: string; original_filename: string }[] }[] }; onRecord: (suggestion: SettlementSuggestion) => void }) {
  const member = (id: string) => data.group.members.find((item) => item.user_id === id)
  return <><section className="settlement-hero"><p className="eyebrow">Suggested plan</p><h1>{data.suggestions.settlements.length ? 'Settle with fewer transfers' : 'This group is settled'}</h1><strong>{data.suggestions.settlements.length} transfers</strong><p>Suggestions update automatically after a repayment is recorded.</p></section><div className="settlement-list">{data.suggestions.settlements.map((item) => { const from = member(item.from_user_id); const to = member(item.to_user_id); return <article className="settlement-card" key={`${item.from_user_id}-${item.to_user_id}`}><div className="settlement-route">{from && <Avatar person={from} />}<span><b>{from?.display_name ?? 'Member'}</b><small>pays</small></span><ChevronRight />{to && <Avatar person={to} />}<span><b>{to?.display_name ?? 'Member'}</b><small>receives</small></span></div><strong>{formatMoney(item.amount_minor, data.group.currency_code)}</strong><div className="card-actions single-action"><Link className="secondary-button" to={`/groups/${data.group.id}/transactions/new?type=transfer`}>Edit transfer</Link><button className="primary-button" type="button" onClick={() => onRecord(item)}>Mark as paid</button></div></article> })}</div>{data.history.length > 0 && <><div className="list-heading"><div><p className="eyebrow">History</p><h2>Recorded repayments</h2></div></div><div className="balance-list">{data.history.map((item) => <article className="balance-row settlement-history-row" key={item.id}><CircleDollarSign /><span><b>{member(item.paid_by_user_id)?.display_name} â†’ {member(item.received_by_user_id)?.display_name}</b><small>{formatDate(item.settlement_date)}</small></span><strong>{formatMoney(item.amount_minor, data.group.currency_code)}</strong>{item.attachments.length > 0 && <div className="settlement-attachments">{item.attachments.map((attachment) => <a href={attachment.url} target="_blank" rel="noreferrer" key={attachment.id}><img src={attachment.url} alt={attachment.original_filename} /></a>)}</div>}</article>)}</div></>}</>
}

function RequestsPage() {
  const state = useAsync(async () => {
    const groups = await api.listGroups()
    return (await Promise.all(groups.map(async (group) => { const [detail, suggestions] = await Promise.all([api.getGroup(group.id), api.suggestions(group.id)]); return suggestions.settlements.map((suggestion) => ({ group: detail, suggestion })) }))).flat()
  }, [])
  return <AppLayout><PageTitle eyebrow="Money in motion" title="Repayments" description="Every suggested transfer across your active groups." /><StatusView loading={state.loading} error={state.error} onRetry={state.reload} empty={!state.data?.length}><div className="request-list">{state.data?.map(({ group, suggestion }) => { const from = group.members.find((item) => item.user_id === suggestion.from_user_id); const to = group.members.find((item) => item.user_id === suggestion.to_user_id); return <Link className="request-card" to={`/groups/${group.id}/settlements`} key={`${group.id}-${suggestion.from_user_id}-${suggestion.to_user_id}`}>{from && <Avatar person={from} size="lg" />}<span><b>{from?.display_name} pays {to?.display_name}</b><small>{group.name} Â· suggested repayment</small></span><strong>{formatMoney(suggestion.amount_minor, group.currency_code)}</strong><ChevronRight /></Link> })}</div></StatusView></AppLayout>
}

function OverviewPage() {
  const state = useAsync(async () => { const groups = await api.listGroups(); return Promise.all(groups.map(async (group) => ({ group, summary: await api.summary(group.id) }))) }, [])
  const total = state.data?.reduce((sum, item) => sum + item.summary.total_expenses_minor, 0) ?? 0
  const net = state.data?.reduce((sum, item) => sum + item.summary.current_user.net_balance_minor, 0) ?? 0
  const categories = useMemo(() => { const totals = new Map<string, number>(); state.data?.forEach(({ summary }) => summary.category_totals.forEach((item) => totals.set(item.category, (totals.get(item.category) ?? 0) + item.amount_minor))); return [...totals.entries()].sort((a,b) => b[1]-a[1]) }, [state.data])
  return <AppLayout><PageTitle eyebrow="All groups" title="Overview" description="A clear view of spending and open balances." /><StatusView loading={state.loading} error={state.error} onRetry={state.reload} empty={!state.data?.length}><><div className="overview-grid"><article className="overview-main"><small>Total group spending</small><strong>{formatMoney(total)}</strong><p>Across {state.data?.length ?? 0} groups</p><div className="spark-bars">{state.data?.map(({ summary }) => <i style={{ height: `${Math.max(12, total ? summary.total_expenses_minor / total * 100 : 12)}%` }} key={summary.group_id} />)}</div></article><article className="overview-side"><WalletCards /><small>Your open balance</small><strong className={net >= 0 ? 'positive-text' : 'negative-text'}>{formatMoney(net, 'GBP', true)}</strong><p>{net >= 0 ? 'You are owed more than you owe.' : 'You currently owe money.'}</p></article></div><div className="list-heading"><div><p className="eyebrow">Breakdown</p><h2>By category</h2></div></div><div className="category-list">{categories.map(([category, amount], index) => <article key={category}><span className="category-dot" style={{ background: ['#6e7bff','#52c7a5','#f2a65a','#ec6f86'][index % 4] }} /><span><b>{category}</b><i><em style={{ width: `${total ? amount / total * 100 : 0}%`, background: ['#6e7bff','#52c7a5','#f2a65a','#ec6f86'][index % 4] }} /></i></span><strong>{formatMoney(amount)}</strong></article>)}</div></></StatusView></AppLayout>
}

function ProfilePage() {
  const { user, setUser, logout } = useAuth()
  const navigate = useNavigate()
  const [name, setName] = useState(user?.display_name ?? '')
  const [saving, setSaving] = useState(false)
  const [saved, setSaved] = useState(false)
  const [error, setError] = useState<string | null>(null)
  if (!user) return null
  const save = async () => { setSaving(true); setError(null); try { const updated = await api.updateMe(name); setUser(updated); setSaved(true) } catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not save profile.') } finally { setSaving(false) } }
  const avatar = async (file?: File) => { if (!file) return; setError(null); try { const updated = await api.uploadAvatar(file); setUser(updated) } catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not upload avatar.') } }
  const removeAvatar = async () => { setError(null); try { await api.deleteAvatar(); setUser({ ...user, avatar_url: null }) } catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not remove avatar.') } }
  const signOut = async () => { await logout(); navigate('/login') }
  return <AppLayout><PageTitle eyebrow="Your account" title="Profile" description="How you appear to people in shared groups." /><section className="profile-card"><div className="profile-avatar">{user.avatar_url ? <img src={user.avatar_url} alt="Your avatar" /> : user.avatar_initials}<label title="Choose profile picture"><Camera size={18} /><input type="file" accept="image/jpeg,image/png,image/webp" onChange={(event) => avatar(event.target.files?.[0])} /></label></div><div><h2>{user.display_name}</h2><p>{user.email}</p><span className="verified"><Check size={14} /> Active account</span></div></section><section className="settings-card"><label className="settings-row"><span><b>Display name</b><small>Used in groups and expenses</small></span><input value={name} onChange={(event) => { setName(event.target.value); setSaved(false) }} /></label><div className="settings-row"><span><b>Email address</b><small>Account email cannot be changed yet</small></span><strong>{user.email}</strong></div>{user.avatar_url && <button className="settings-row danger-row" type="button" onClick={removeAvatar}><span><b>Remove profile picture</b><small>Return to your initials avatar</small></span><Trash2 /><ChevronRight /></button>}<button className="settings-row danger-row" type="button" onClick={signOut}><span><b>Sign out</b><small>End this session on this device</small></span><LogOut /><ChevronRight /></button></section>{saved && <p className="success-message"><Check size={18} /> Profile updated.</p>}<ErrorMessage error={error} /><button className="primary-button full-button" type="button" disabled={saving} onClick={save}>{saving ? 'Savingâ€¦' : 'Save profile'}</button></AppLayout>
}

const groupIconOptions: { key: GroupIcon; emoji: string }[] = Object.entries(groupIcons).map(([key, emoji]) => ({ key: key as GroupIcon, emoji }))

function NewGroupPage() {
  const navigate = useNavigate()
  const [icon, setIcon] = useState<GroupIcon>('beach')
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [currency, setCurrency] = useState('GBP')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const submit = async (event: FormEvent) => { event.preventDefault(); setSaving(true); setError(null); try { const group = await api.createGroup({ name, description: description || null, icon_key: icon, currency_code: currency }); navigate(`/groups/${group.id}`) } catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not create group.') } finally { setSaving(false) } }
  return <AppLayout nav={false}><BackHeader title="Create a group" /><form className="new-group-form" onSubmit={submit}><section className="new-group-hero"><span style={{ background: groupColors[icon] }}>{groupIcons[icon]}</span><p>Pick a personality for this group.</p></section><div className="icon-picker">{groupIconOptions.map((option) => <button className={option.key === icon ? 'selected' : ''} type="button" onClick={() => setIcon(option.key)} key={option.key}>{option.emoji}</button>)}</div><section className="editor-card single-column"><label className="field"><span>Group name</span><input value={name} onChange={(event) => setName(event.target.value)} placeholder="e.g. Sikkim Trip" required /></label><label className="field"><span>Description</span><textarea value={description} onChange={(event) => setDescription(event.target.value)} placeholder="What are you sharing expenses for?" rows={4} /></label><label className="field"><span>Default currency</span><select value={currency} onChange={(event) => setCurrency(event.target.value)}><option value="GBP">GBP â€” British pound</option><option value="INR">INR â€” Indian rupee</option><option value="EUR">EUR â€” Euro</option><option value="USD">USD â€” US dollar</option></select></label></section><ErrorMessage error={error} /><button className="primary-button full-button" disabled={saving}>{saving ? 'Creatingâ€¦' : 'Create group'}</button></form></AppLayout>
}

function GroupSettingsPage() {
  const { groupId = '' } = useParams()
  const { user } = useAuth()
  const navigate = useNavigate()
  const state = useAsync(async () => { const [group, recurring] = await Promise.all([api.getGroup(groupId), api.listRecurring(groupId)]); return { group, recurring } }, [groupId])
  return <AppLayout nav={false}><BackHeader title="Group settings" /><StatusView loading={state.loading} error={state.error} onRetry={state.reload}>{state.data && user && <GroupSettingsForm group={state.data.group} recurring={state.data.recurring} currentUser={user} reload={state.reload} onLeft={() => navigate('/')} />}</StatusView></AppLayout>
}

function GroupSettingsForm({ group, recurring, currentUser, reload, onLeft }: { group: GroupDetail; recurring: RecurringTransaction[]; currentUser: User; reload: () => void; onLeft: () => void }) {
  const [name, setName] = useState(group.name)
  const [description, setDescription] = useState(group.description ?? '')
  const [icon, setIcon] = useState(group.icon_key)
  const [invite, setInvite] = useState<string | null>(null)
  const [copied, setCopied] = useState(false)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const inviteUrl = invite ? `${window.location.origin}/invite/${invite}` : null
  const createInvite = async () => { setError(null); try { const created = await api.createInvite(group.id); setInvite(created.token) } catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not create invite.') } }
  const copyInvite = async () => { if (!inviteUrl) return; await navigator.clipboard.writeText(inviteUrl); setCopied(true) }
  const save = async () => { setSaving(true); setError(null); try { await api.updateGroup(group.id, { name, description: description || null, icon_key: icon }); reload() } catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not update group.') } finally { setSaving(false) } }
  const remove = async (userId: string) => { setError(null); try { await api.removeMember(group.id, userId); reload() } catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not remove member.') } }
  const transfer = async (userId: string) => { if (!window.confirm('Transfer group ownership to this member?')) return; setError(null); try { await api.transferOwnership(group.id, userId); reload() } catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not transfer ownership.') } }
  const leave = async () => { if (!window.confirm('Leave this group?')) return; setError(null); try { await api.leaveGroup(group.id); onLeft() } catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not leave group.') } }
  const changeRecurring = async (rule: RecurringTransaction) => { setError(null); try { await api.updateRecurringStatus(group.id, rule.id, rule.status === 'active' ? 'paused' : 'active'); reload() } catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not update the schedule.') } }
  const archiveRecurring = async (rule: RecurringTransaction) => { if (!window.confirm(`Stop repeating "${rule.description}"? Existing transactions will remain.`)) return; setError(null); try { await api.archiveRecurring(group.id, rule.id); reload() } catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not remove the schedule.') } }
  const isOwner = group.current_user_role === 'owner'
  return <><section className="settings-hero"><span style={{ background: groupColors[icon] }}>{groupIcons[icon]}</span><div><h1>{name}</h1><p>{group.members.length} members Â· {group.currency_code}</p></div></section>{isOwner && <><div className="icon-picker compact-icons">{groupIconOptions.map((option) => <button className={option.key === icon ? 'selected' : ''} type="button" onClick={() => setIcon(option.key)} key={option.key}>{option.emoji}</button>)}</div><section className="editor-card single-column"><label className="field"><span>Group name</span><input value={name} onChange={(event) => setName(event.target.value)} /></label><label className="field"><span>Description</span><textarea rows={3} value={description} onChange={(event) => setDescription(event.target.value)} /></label></section></>}
    {isOwner && <section className="settings-section"><div className="section-title compact"><div><p className="eyebrow">Invitation</p><h2>Invite people</h2></div></div><div className="invite-box"><Link2 /><span><b>{inviteUrl ? 'Invite link ready' : 'Create a seven-day invite link'}</b><small>{inviteUrl ?? 'Only people with this link can join.'}</small></span>{inviteUrl ? <button className="secondary-button" type="button" onClick={copyInvite}>{copied ? <><Check size={15} /> Copied</> : <><Copy size={15} /> Copy</>}</button> : <button className="secondary-button" type="button" onClick={createInvite}>Create link</button>}</div></section>}
    <section className="settings-section"><div className="section-title compact"><div><p className="eyebrow">Automation</p><h2>Recurring transactions</h2></div><span>{recurring.length}</span></div>{recurring.length === 0 ? <div className="empty-inline"><Repeat2 /><span><b>No recurring transactions</b><small>Create one from the add expense or income screen.</small></span></div> : <div className="recurring-list">{recurring.map((rule) => { const canManage = isOwner || rule.created_by_user_id === currentUser.id; return <article key={rule.id}><Repeat2 /><span><b>{rule.description}</b><small>{formatMoney(rule.amount_minor, rule.currency_code)} · every {rule.interval_count > 1 ? `${rule.interval_count} ` : ''}{rule.frequency}{rule.interval_count > 1 ? 's' : ''} · next {formatDate(rule.next_due_date)}</small></span><em className={rule.status}>{rule.status}</em>{canManage && <span className="recurring-actions"><button type="button" onClick={() => changeRecurring(rule)}>{rule.status === 'active' ? 'Pause' : 'Resume'}</button><button type="button" aria-label={`Remove ${rule.description}`} onClick={() => archiveRecurring(rule)}><Trash2 size={16} /></button></span>}</article> })}</div>}</section>
    <section className="settings-section"><div className="section-title compact"><div><p className="eyebrow">Access</p><h2>Members</h2></div><span>{group.members.length}</span></div><div className="member-admin-list">{group.members.map((member) => <article key={member.user_id}><Avatar person={member} /><span><b>{member.display_name}</b><small>{member.role}</small></span>{isOwner && member.user_id !== currentUser.id && <span className="member-actions"><button type="button" onClick={() => transfer(member.user_id)}>Make owner</button><button type="button" onClick={() => remove(member.user_id)}><Trash2 size={17} /> Remove</button></span>}</article>)}</div></section>
    <ErrorMessage error={error} />{isOwner && <button className="primary-button full-button" type="button" disabled={saving} onClick={save}>{saving ? 'Savingâ€¦' : 'Save settings'}</button>}{!isOwner && <button className="danger-button full-button" type="button" onClick={leave}>Leave group</button>}</>
}

function AuthPage({ mode }: { mode: 'login' | 'register' }) {
  const { user, login, register } = useAuth()
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const [showPassword, setShowPassword] = useState(false)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  if (user) return <Navigate to={params.get('next') || '/'} replace />
  const submit = async (event: FormEvent<HTMLFormElement>) => { event.preventDefault(); setSaving(true); setError(null); const form = new FormData(event.currentTarget); try { const email = String(form.get('email')); const password = String(form.get('password')); if (mode === 'register') await register(String(form.get('display_name')), email, password); else await login(email, password); navigate(params.get('next') || '/') } catch (reason) { setError(reason instanceof Error ? reason.message : 'Authentication failed.') } finally { setSaving(false) } }
  return <AppLayout nav={false}><div className="auth-layout"><section className="auth-intro"><Brand /><p className="eyebrow">Shared expenses, clearly settled</p><h1>{mode === 'login' ? 'Welcome back.' : 'Make sharing money feel simple.'}</h1><p>Keep trips, homes and everyday plans organized with people you trust.</p></section><form className="auth-card" onSubmit={submit}><h2>{mode === 'login' ? 'Sign in' : 'Create your account'}</h2>{mode === 'register' && <label className="field"><span>Full name</span><input name="display_name" autoComplete="name" required placeholder="Alex Morgan" /></label>}<label className="field"><span>Email</span><input name="email" type="email" autoComplete="email" required placeholder="alex@example.com" /></label><label className="field"><span>Password</span><div className="password-field"><input name="password" type={showPassword ? 'text' : 'password'} autoComplete={mode === 'login' ? 'current-password' : 'new-password'} minLength={8} required placeholder="At least 8 characters" /><button type="button" onClick={() => setShowPassword((value) => !value)}>{showPassword ? 'Hide' : 'Show'}</button></div></label><ErrorMessage error={error} /><button className="primary-button full-button" type="submit" disabled={saving}>{saving ? 'Please waitâ€¦' : mode === 'login' ? 'Sign in' : 'Create account'}</button><p className="auth-switch">{mode === 'login' ? 'New to Splitly?' : 'Already have an account?'} <Link to={mode === 'login' ? '/register' : '/login'}>{mode === 'login' ? 'Create an account' : 'Sign in'}</Link></p></form></div></AppLayout>
}

function InvitePage() {
  const { token = '' } = useParams()
  const { user } = useAuth()
  const navigate = useNavigate()
  const state = useAsync(() => api.previewInvite(token), [token])
  const [joining, setJoining] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const join = async () => { if (!user) { navigate(`/login?next=${encodeURIComponent(`/invite/${token}`)}`); return } setJoining(true); setError(null); try { const result = await api.joinInvite(token); navigate(`/groups/${result.group_id}`) } catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not join group.') } finally { setJoining(false) } }
  return <AppLayout nav={false}><div className="invite-page"><Brand /><StatusView loading={state.loading} error={state.error} onRetry={state.reload}>{state.data && <><span className="invite-icon">ðŸ‘¥</span><p className="eyebrow">Youâ€™re invited</p><h1>Join {state.data.group_name}</h1><p>This group uses {state.data.currency_code}. Sign in or continue with your current account to join.</p><ErrorMessage error={error} /><button className="primary-button full-button" type="button" disabled={joining} onClick={join}>{joining ? 'Joiningâ€¦' : user ? 'Join group' : 'Sign in to join'}</button></>}</StatusView></div></AppLayout>
}

const protectedPage = (page: ReactNode) => <ProtectedRoute>{page}</ProtectedRoute>

function AppRoutes() {
  const location = useLocation()
  return <div className="route-stage" key={location.pathname + location.search}><Routes>
    <Route path="/login" element={<AuthPage mode="login" />} /><Route path="/register" element={<AuthPage mode="register" />} /><Route path="/invite/:token" element={<InvitePage />} />
    <Route path="/" element={protectedPage(<GroupsPage />)} /><Route path="/groups/new" element={protectedPage(<NewGroupPage />)} /><Route path="/groups/:groupId" element={protectedPage(<GroupPage view="expenses" />)} /><Route path="/groups/:groupId/balances" element={protectedPage(<GroupPage view="balances" />)} /><Route path="/groups/:groupId/settings" element={protectedPage(<GroupSettingsPage />)} /><Route path="/groups/:groupId/expenses/:expenseId" element={protectedPage(<ExpenseDetailPage />)} /><Route path="/groups/:groupId/transactions/new" element={protectedPage(<TransactionEditorPage />)} /><Route path="/groups/:groupId/settlements" element={protectedPage(<SettlementsPage />)} /><Route path="/requests" element={protectedPage(<RequestsPage />)} /><Route path="/overview" element={protectedPage(<OverviewPage />)} /><Route path="/profile" element={protectedPage(<ProfilePage />)} />
    <Route path="*" element={<Navigate to="/" replace />} />
  </Routes></div>
}

function App() { return <BrowserRouter><AuthProvider><AppRoutes /></AuthProvider></BrowserRouter> }

export default App

