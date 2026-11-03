export const API_URL = (import.meta.env.VITE_API_URL as string | undefined)?.replace(/\/$/, '') ?? 'http://localhost:8000'

export type User = {
  id: string
  email: string
  display_name: string
  avatar_url: string | null
  avatar_initials: string
  is_active: boolean
  email_verified_at: string | null
  created_at: string
}

export type TokenResponse = { access_token: string; token_type: string; expires_in: number; user: User }
export type GroupIcon = 'default' | 'beach' | 'city' | 'camping' | 'home' | 'party' | 'food' | 'travel' | 'road_trip' | 'wedding' | 'work' | 'sports' | 'shopping'
export type Group = { id: string; name: string; description: string | null; icon_key: GroupIcon; currency_code: string; created_by_user_id: string; current_user_role: 'owner' | 'member'; created_at: string; updated_at: string }
export type GroupMember = { id: string; user_id: string; display_name: string; avatar_initials: string; avatar_url: string | null; role: 'owner' | 'member'; status: 'active' | 'left' | 'removed'; joined_at: string }
export type GroupDetail = Group & { members: GroupMember[] }
export type ExpenseCategory = 'other' | 'food' | 'groceries' | 'transport' | 'accommodation' | 'entertainment' | 'shopping' | 'health' | 'bills' | 'education' | 'gifts' | 'sports' | 'travel'
export type Category = { key: ExpenseCategory; icon_key: string }
export type ExpenseShare = { user_id: string; amount_minor: number; split_value: number }
export type TransactionType = 'expense' | 'income'
export type Expense = { id: string; group_id: string; description: string; category: ExpenseCategory; category_icon_key: string; transaction_type: TransactionType; amount_minor: number; currency_code: string; paid_by_user_id: string; created_by_user_id: string; expense_date: string; split_type: 'equal' | 'exact' | 'percentage' | 'shares'; recurring_rule_id: string | null; recurrence_date: string | null; splits: ExpenseShare[]; created_at: string; updated_at: string }
export type ActivityPage = { items: { group_name: string; expense: Expense }[]; has_more: boolean }
export type MemberBalance = { user_id: string; display_name: string; avatar_initials: string; avatar_url: string | null; membership_status: string; total_paid_minor: number; total_owed_minor: number; total_received_income_minor: number; total_income_share_minor: number; total_settled_out_minor: number; total_settled_in_minor: number; net_balance_minor: number }
export type BalancesResponse = { group_id: string; currency_code: string; balances: MemberBalance[] }
export type GroupSummary = { group_id: string; currency_code: string; expense_count: number; total_expenses_minor: number; income_count: number; total_income_minor: number; member_count: number; current_user: { paid_minor: number; share_minor: number; received_income_minor: number; income_share_minor: number; net_balance_minor: number }; category_totals: { category: ExpenseCategory; category_icon_key: string; amount_minor: number }[] }
export type SettlementSuggestion = { from_user_id: string; to_user_id: string; amount_minor: number }
export type SuggestionsResponse = { group_id: string; currency_code: string; settlements: SettlementSuggestion[] }
export type Settlement = { id: string; group_id: string; paid_by_user_id: string; received_by_user_id: string; created_by_user_id: string; amount_minor: number; currency_code: string; settlement_date: string; note: string | null; created_at: string; updated_at: string }
export type Attachment = { id: string; original_filename: string; content_type: string; size_bytes: number; url: string; created_at: string }
export type Invite = { id: string; group_id: string; token: string; expires_at: string; created_at: string }
export type InvitePreview = { group_id: string; group_name: string; currency_code: string; expires_at: string }

export type SplitPayload =
  | { type: 'equal'; user_ids: string[] }
  | { type: 'exact'; shares: { user_id: string; amount_minor: number }[] }
  | { type: 'percentage'; percentages: { user_id: string; percentage: number }[] }
  | { type: 'shares'; shares: { user_id: string; shares: number }[] }

export type RecurrenceFrequency = 'daily' | 'weekly' | 'monthly' | 'yearly'
export type RecurringTransaction = {
  id: string; group_id: string; created_by_user_id: string; paid_by_user_id: string
  transaction_type: TransactionType; description: string; category: ExpenseCategory
  amount_minor: number; currency_code: string; split_type: SplitPayload['type']; split: SplitPayload
  preview_splits: { user_id: string; amount_minor: number }[]
  frequency: RecurrenceFrequency; interval_count: number; start_date: string
  next_due_date: string; end_date: string | null; last_generated_date: string | null
  status: 'active' | 'paused' | 'archived'; created_at: string; updated_at: string
}

export type AIExpenseDraft = {
  transaction_type: TransactionType | 'transfer'
  description: string | null
  category: ExpenseCategory
  amount_minor: number | null
  currency_code: string
  paid_by_user_id: string
  received_by_user_id: string | null
  expense_date: string
  split: SplitPayload | null
  missing_fields: ('description' | 'amount' | 'split' | 'receiver')[]
  assumptions: string[]
  transcript: string | null
  requires_confirmation: true
}

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) { super(message); this.name = 'ApiError'; this.status = status }
}

let accessToken = sessionStorage.getItem('splitly.access-token')
let refreshPromise: Promise<TokenResponse> | null = null

export const setAccessToken = (token: string | null) => {
  accessToken = token
  if (token) sessionStorage.setItem('splitly.access-token', token)
  else sessionStorage.removeItem('splitly.access-token')
}

async function parseError(response: Response) {
  try {
    const body = await response.json() as { detail?: string | { msg?: string }[] }
    if (typeof body.detail === 'string') return body.detail
    if (Array.isArray(body.detail)) return body.detail.map((item) => item.msg ?? 'Invalid value').join(' ')
  } catch { /* The response has no JSON error body. */ }
  return `Request failed with status ${response.status}.`
}

async function refreshSession() {
  if (!refreshPromise) {
    refreshPromise = fetch(`${API_URL}/auth/refresh`, { method: 'POST', credentials: 'include' })
      .then(async (response) => {
        if (!response.ok) throw new ApiError(response.status, await parseError(response))
        const result = await response.json() as TokenResponse
        setAccessToken(result.access_token)
        return result
      })
      .finally(() => { refreshPromise = null })
  }
  return refreshPromise
}

const inFlightGetRequests = new Map<string, Promise<unknown>>()
let mutationListeners: Array<() => void> = []

export function onApiMutation(listener: () => void) {
  mutationListeners.push(listener)
  return () => {
    mutationListeners = mutationListeners.filter((l) => l !== listener)
  }
}

export function notifyApiMutation() {
  mutationListeners.forEach((l) => {
    try {
      l()
    } catch (e) {
      console.error(e)
    }
  })
}

function request<T>(path: string, init: RequestInit = {}, options: { auth?: boolean; retry?: boolean } = {}): Promise<T> {
  const auth = options.auth ?? true
  const method = (init.method ?? 'GET').toUpperCase()
  const cacheKey = method === 'GET' ? `${auth}:${accessToken ?? 'anonymous'}:${path}` : null
  const existing = cacheKey ? inFlightGetRequests.get(cacheKey) : undefined
  if (existing) return existing as Promise<T>

  const execute = async (retry: boolean): Promise<T> => {
    const headers = new Headers(init.headers)
    if (!(init.body instanceof FormData) && init.body !== undefined) headers.set('Content-Type', 'application/json')
    if (auth && accessToken) headers.set('Authorization', `Bearer ${accessToken}`)
    const response = await fetch(`${API_URL}${path}`, { ...init, headers, credentials: 'include' })
    if (response.status === 401 && auth && retry) {
      try {
        await refreshSession()
        return execute(false)
      } catch {
        setAccessToken(null)
      }
    }
    if (!response.ok) throw new ApiError(response.status, await parseError(response))
    if (response.status === 204) return undefined as T
    return response.json() as Promise<T>
  }

  const pending = execute(options.retry !== false)
  if (cacheKey) {
    inFlightGetRequests.set(cacheKey, pending)
    const clear = () => inFlightGetRequests.delete(cacheKey)
    pending.then(clear, clear)
  }

  const isMutation = ['POST', 'PATCH', 'PUT', 'DELETE'].includes(method)
  const isNonMutatingOrPassive =
    path.includes('/auth/') ||
    path.includes('/preview') ||
    path.includes('/process-due') ||
    path.includes('/recurring-transactions/process-due') ||
    path.includes('/ai/parse') ||
    path.includes('/suggestions')
  if (isMutation && !isNonMutatingOrPassive) {
    pending.then(() => notifyApiMutation(), () => {})
  }

  return pending
}

const json = (value: unknown) => JSON.stringify(value)

export const api = {
  restoreSession: refreshSession,
  register: (body: { email: string; display_name: string; password: string }) => request<User>('/auth/register', { method: 'POST', body: json(body) }, { auth: false }),
  login: async (body: { email: string; password: string }) => {
    const result = await request<TokenResponse>('/auth/login', { method: 'POST', body: json(body) }, { auth: false })
    setAccessToken(result.access_token)
    return result
  },
  googleLogin: async (credential: string) => {
    const result = await request<TokenResponse>('/auth/google', { method: 'POST', body: json({ credential }) }, { auth: false })
    setAccessToken(result.access_token)
    return result
  },
  googleStatus: () => request<{ connected: boolean }>('/auth/google/status'),
  linkGoogle: (credential: string) => request<void>('/auth/google/link', { method: 'POST', body: json({ credential }) }),
  logout: async () => { await request<void>('/auth/logout', { method: 'POST' }); setAccessToken(null) },
  getMe: () => request<User>('/users/me'),
  updateMe: (display_name: string) => request<User>('/users/me', { method: 'PATCH', body: json({ display_name }) }),
  uploadAvatar: (file: File) => { const form = new FormData(); form.append('avatar', file); return request<User>('/users/me/avatar', { method: 'PUT', body: form }) },
  deleteAvatar: () => request<void>('/users/me/avatar', { method: 'DELETE' }),
  listGroups: () => request<Group[]>('/groups'),
  getGroup: (groupId: string) => request<GroupDetail>(`/groups/${groupId}`),
  createGroup: (body: { name: string; description: string | null; icon_key: GroupIcon; currency_code: string }) => request<Group>('/groups', { method: 'POST', body: json(body) }),
  updateGroup: (groupId: string, body: { name?: string; description?: string | null; icon_key?: GroupIcon }) => request<Group>(`/groups/${groupId}`, { method: 'PATCH', body: json(body) }),
  leaveGroup: (groupId: string) => request<void>(`/groups/${groupId}/leave`, { method: 'POST' }),
  removeMember: (groupId: string, userId: string) => request<void>(`/groups/${groupId}/members/${userId}`, { method: 'DELETE' }),
  transferOwnership: (groupId: string, userId: string) => request(`/groups/${groupId}/members/${userId}/role`, { method: 'PATCH', body: json({ role: 'owner' }) }),
  createInvite: (groupId: string, expires_in_days = 7) => request<Invite>(`/groups/${groupId}/invites`, { method: 'POST', body: json({ expires_in_days }) }),
  previewInvite: (token: string) => request<InvitePreview>(`/invites/${encodeURIComponent(token)}`, {}, { auth: false }),
  joinInvite: (token: string) => request<{ group_id: string; joined: boolean }>(`/invites/${encodeURIComponent(token)}/join`, { method: 'POST' }),
  categories: () => request<Category[]>('/expense-categories', {}, { auth: false }),
  listExpenses: (groupId: string, filters?: { search?: string; category?: ExpenseCategory }) => {
    const params = new URLSearchParams()
    if (filters?.search) params.set('search', filters.search)
    if (filters?.category) params.set('category', filters.category)
    return request<Expense[]>(`/groups/${groupId}/expenses${params.size ? `?${params}` : ''}`)
  },
  listActivity: (filters: { search?: string; groupId?: string; type?: TransactionType; offset?: number; limit?: number } = {}) => {
    const params = new URLSearchParams()
    if (filters.search) params.set('search', filters.search)
    if (filters.groupId) params.set('group_id', filters.groupId)
    if (filters.type) params.set('transaction_type', filters.type)
    params.set('offset', String(filters.offset ?? 0))
    params.set('limit', String(filters.limit ?? 30))
    return request<ActivityPage>(`/activity?${params}`)
  },
  getExpense: (groupId: string, expenseId: string) => request<Expense>(`/groups/${groupId}/expenses/${expenseId}`),
  createExpense: (groupId: string, body: { transaction_type: TransactionType; description: string; category: ExpenseCategory; amount_minor: number; paid_by_user_id: string; expense_date: string; split: SplitPayload }) => request<Expense>(`/groups/${groupId}/expenses`, { method: 'POST', body: json(body) }),
  updateExpense: (groupId: string, expenseId: string, body: { transaction_type: TransactionType; description: string; category: ExpenseCategory; amount_minor: number; paid_by_user_id: string; expense_date: string; split: SplitPayload }) => request<Expense>(`/groups/${groupId}/expenses/${expenseId}`, { method: 'PATCH', body: json(body) }),
  deleteExpense: (groupId: string, expenseId: string) => request<void>(`/groups/${groupId}/expenses/${expenseId}`, { method: 'DELETE' }),
  listRecurring: (groupId: string) => request<RecurringTransaction[]>(`/groups/${groupId}/recurring-transactions`),
  getRecurring: (groupId: string, ruleId: string) => request<RecurringTransaction>(`/groups/${groupId}/recurring-transactions/${ruleId}`),
  listRecurringOccurrences: (groupId: string, ruleId: string) => request<Expense[]>(`/groups/${groupId}/recurring-transactions/${ruleId}/occurrences`),
  editRecurring: (groupId: string, ruleId: string, body: { description: string; category: ExpenseCategory; amount_minor: number; paid_by_user_id: string; split: SplitPayload; frequency: RecurrenceFrequency; interval_count: number; end_date: string | null }) => request<RecurringTransaction>(`/groups/${groupId}/recurring-transactions/${ruleId}`, { method: 'PUT', body: json(body) }),
  createRecurring: (groupId: string, body: { transaction_type: TransactionType; description: string; category: ExpenseCategory; amount_minor: number; paid_by_user_id: string; split: SplitPayload; frequency: RecurrenceFrequency; interval_count: number; start_date: string; end_date: string | null }) => request<RecurringTransaction>(`/groups/${groupId}/recurring-transactions`, { method: 'POST', body: json(body) }),
  updateRecurringStatus: (groupId: string, ruleId: string, status: 'active' | 'paused') => request<RecurringTransaction>(`/groups/${groupId}/recurring-transactions/${ruleId}`, { method: 'PATCH', body: json({ status }) }),
  archiveRecurring: (groupId: string, ruleId: string) => request<void>(`/groups/${groupId}/recurring-transactions/${ruleId}`, { method: 'DELETE' }),
  processRecurring: (groupId: string) => request<{ generated_count: number }>(`/groups/${groupId}/recurring-transactions/process-due`, { method: 'POST' }),
  parseExpense: (groupId: string, text: string, transactionType: TransactionType | 'transfer' = 'expense') => request<AIExpenseDraft>(`/groups/${groupId}/expenses/ai/parse`, { method: 'POST', body: json({ text, transaction_type: transactionType }) }),
  parseVoiceExpense: (groupId: string, audio: Blob, transactionType: TransactionType | 'transfer' = 'expense') => {
    const form = new FormData()
    const extension = audio.type.includes('mp4') ? 'm4a' : audio.type.includes('ogg') ? 'ogg' : 'webm'
    form.append('audio', audio, `expense.${extension}`)
    form.append('transaction_type', transactionType)
    return request<AIExpenseDraft>(`/groups/${groupId}/expenses/ai/parse-audio`, { method: 'POST', body: form })
  },
  parseTransactionImage: (groupId: string, image: File, instruction: string, transactionType: TransactionType | 'transfer') => {
    const form = new FormData(); form.append('image', image); form.append('instruction', instruction); form.append('transaction_type', transactionType)
    return request<AIExpenseDraft>(`/groups/${groupId}/expenses/ai/parse-image`, { method: 'POST', body: form })
  },
  listAttachments: (groupId: string, kind: 'expense' | 'settlement', transactionId: string) => request<Attachment[]>(`/groups/${groupId}/${kind}s/${transactionId}/attachments`),
  uploadAttachment: (groupId: string, kind: 'expense' | 'settlement', transactionId: string, image: File) => { const form = new FormData(); form.append('image', image); return request<Attachment>(`/groups/${groupId}/${kind}s/${transactionId}/attachments`, { method: 'POST', body: form }) },
  deleteAttachment: (groupId: string, kind: 'expense' | 'settlement', transactionId: string, attachmentId: string) => request<void>(`/groups/${groupId}/${kind}s/${transactionId}/attachments/${attachmentId}`, { method: 'DELETE' }),
  summary: (groupId: string) => request<GroupSummary>(`/groups/${groupId}/summary`),
  balances: (groupId: string) => request<BalancesResponse>(`/groups/${groupId}/balances`),
  suggestions: (groupId: string) => request<SuggestionsResponse>(`/groups/${groupId}/settlement-suggestions`),
  listSettlements: (groupId: string) => request<Settlement[]>(`/groups/${groupId}/settlements`),
  getSettlement: (groupId: string, settlementId: string) => request<Settlement>(`/groups/${groupId}/settlements/${settlementId}`),
  createSettlement: (groupId: string, body: { paid_by_user_id: string; received_by_user_id: string; amount_minor: number; settlement_date: string; note?: string }) => request<Settlement>(`/groups/${groupId}/settlements`, { method: 'POST', body: json(body) }),
  deleteSettlement: (groupId: string, settlementId: string) => request<void>(`/groups/${groupId}/settlements/${settlementId}`, { method: 'DELETE' }),
}
