import { useState } from 'react'
import { Link, useParams, useNavigate } from 'react-router-dom'
import { Check, Copy, Link2, Repeat2, Trash2 } from 'lucide-react'
import { api, type GroupDetail, type GroupIcon, type RecurringTransaction, type User } from '../../api'
import { useAuth } from '../../auth'
import { useAsync } from '../../hooks'
import { formatMoney, formatDate, groupIcons } from '../../presenters'
import { groupCoverNames, groupCovers } from '../../covers'
import { Avatar } from '../../components/ui/Avatar'
import { AppLayout } from '../../components/layout/AppLayout'
import { BackHeader } from '../../components/ui/BackHeader'
import { StatusView } from '../../components/ui/StatusView'

const groupIconOptions = Object.keys(groupCovers) as GroupIcon[]

export function GroupSettingsPage() {
  const { groupId = '' } = useParams()
  const { user } = useAuth()
  const navigate = useNavigate()
  const state = useAsync(async () => {
    const [group, recurring] = await Promise.all([api.getGroup(groupId), api.listRecurring(groupId)])
    return { group, recurring }
  }, [groupId])

  return (
    <AppLayout nav={false}>
      <BackHeader title="Group settings" />
      <StatusView loading={state.loading} error={state.error} onRetry={state.reload}>
        {state.data && user && (
          <GroupSettingsForm
            group={state.data.group}
            recurring={state.data.recurring}
            currentUser={user}
            reload={state.reload}
            onLeft={() => navigate('/')}
          />
        )}
      </StatusView>
    </AppLayout>
  )
}

function GroupSettingsForm({
  group,
  recurring,
  currentUser,
  reload,
  onLeft,
}: {
  group: GroupDetail
  recurring: RecurringTransaction[]
  currentUser: User
  reload: () => void
  onLeft: () => void
}) {
  const [name, setName] = useState(group.name)
  const [description, setDescription] = useState(group.description ?? '')
  const [icon, setIcon] = useState(group.icon_key)
  const [invite, setInvite] = useState<string | null>(null)
  const [copied, setCopied] = useState(false)
  const [creatingInvite, setCreatingInvite] = useState(false)
  const [inviteError, setInviteError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const inviteUrl = invite ? `${window.location.origin}/invite/${invite}` : null
  const isOwner = group.current_user_role === 'owner'

  const createInvite = async () => {
    if (creatingInvite || invite) return
    setCreatingInvite(true)
    setInviteError(null)
    try {
      const created = await api.createInvite(group.id)
      setInvite(created.token)
    } catch (reason) {
      setInviteError(reason instanceof Error ? reason.message : 'Could not create invite.')
    } finally {
      setCreatingInvite(false)
    }
  }

  const copyInvite = async () => {
    if (!inviteUrl) return
    setInviteError(null)
    try {
      await navigator.clipboard.writeText(inviteUrl)
      setCopied(true)
    } catch {
      setInviteError('Could not copy the link. Please copy it from the text above.')
    }
  }

  const save = async () => {
    setSaving(true)
    setError(null)
    try {
      await api.updateGroup(group.id, { name, description: description || null, icon_key: icon })
      reload()
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not update group.')
    } finally {
      setSaving(false)
    }
  }

  const remove = async (userId: string) => {
    setError(null)
    try {
      await api.removeMember(group.id, userId)
      reload()
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not remove member.')
    }
  }

  const transfer = async (userId: string) => {
    if (!window.confirm('Transfer group ownership to this member?')) return
    setError(null)
    try {
      await api.transferOwnership(group.id, userId)
      reload()
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not transfer ownership.')
    }
  }

  const leave = async () => {
    if (!window.confirm('Leave this group?')) return
    setError(null)
    try {
      await api.leaveGroup(group.id)
      onLeft()
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not leave group.')
    }
  }

  const changeRecurring = async (rule: RecurringTransaction) => {
    setError(null)
    try {
      await api.updateRecurringStatus(group.id, rule.id, rule.status === 'active' ? 'paused' : 'active')
      reload()
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not update the schedule.')
    }
  }

  const archiveRecurring = async (rule: RecurringTransaction) => {
    if (!window.confirm(`Stop repeating "${rule.description}"? Existing transactions will remain.`)) return
    setError(null)
    try {
      await api.archiveRecurring(group.id, rule.id)
      reload()
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not remove the schedule.')
    }
  }

  return (
    <div className="group-settings-page">
      <section className="settings-hero">
        <div className="group-cover-preview">
          <img src={groupCovers[icon] || groupCovers.default} alt={groupCoverNames[icon]} />
          <span className="cover-badge">
            {groupIcons[icon]} {groupCoverNames[icon]}
          </span>
        </div>
        <div>
          <h1>{name}</h1>
          <p>{group.members.length} members <span aria-hidden="true">·</span> Currency: {group.currency_code}</p>
        </div>
      </section>

      {isOwner && (
        <>
          <div className="section-title compact settings-details-title">
            <div>
              <p className="eyebrow">Appearance</p>
              <h2>Group details</h2>
            </div>
          </div>
          <div className="icon-picker compact-icons">
            {groupIconOptions.map((key) => (
              <button
                className={key === icon ? 'selected' : ''}
                type="button"
                onClick={() => setIcon(key)}
                key={key}
                title={groupCoverNames[key]}
              >
                {groupIcons[key]}
              </button>
            ))}
          </div>

          <section className="editor-card single-column">
            <label className="field">
              <span>Group name</span>
              <input value={name} onChange={(event) => setName(event.target.value)} />
            </label>
            <label className="field">
              <span>Description</span>
              <textarea rows={3} value={description} onChange={(event) => setDescription(event.target.value)} />
            </label>
          </section>

          {error && <p className="form-error">{error}</p>}
          <button className="primary-button settings-save-button" type="button" disabled={saving} onClick={save}>
            {saving ? 'Saving changes…' : 'Save group details'}
          </button>
        </>
      )}

      {isOwner && (
        <section className="settings-section">
          <div className="section-title compact">
            <div>
              <p className="eyebrow">Invitation</p>
              <h2>Invite people</h2>
            </div>
          </div>
          <div className="invite-box">
            <Link2 />
            <span>
              <b>{inviteUrl ? 'Invite link ready' : 'Create a seven-day invite link'}</b>
              <small>{inviteUrl ?? 'Only people with this link can join.'}</small>
            </span>
            {inviteUrl ? (
              <button className="secondary-button" type="button" onClick={copyInvite}>
                {copied ? <><Check size={15} /> Copied</> : <><Copy size={15} /> Copy</>}
              </button>
            ) : (
              <button className="secondary-button" type="button" onClick={createInvite} disabled={creatingInvite} aria-busy={creatingInvite}>
                {creatingInvite ? 'Creating link' : 'Create link'}
              </button>
            )}
          </div>
          {inviteError && <p className="form-error" role="alert">{inviteError}</p>}
        </section>
      )}

      <section className="settings-section">
        <div className="section-title compact">
          <div>
            <p className="eyebrow">Automation</p>
            <h2>Recurring transactions</h2>
          </div>
          <span>{recurring.length}</span>
        </div>
        {recurring.length === 0 ? (
          <div className="empty-inline">
            <Repeat2 />
            <span>
              <b>No recurring transactions</b>
              <small>Create one from the add expense screen.</small>
            </span>
          </div>
        ) : (
          <div className="recurring-list">
            {recurring.map((rule) => {
              const canManage = isOwner || rule.created_by_user_id === currentUser.id
              return (
                <article key={rule.id}>
                  <Repeat2 />
                  <Link className="recurring-rule-link" to={`/groups/${group.id}/recurring/${rule.id}`}>
                    <b>{rule.description}</b>
                    <small>
                      {formatMoney(rule.amount_minor, rule.currency_code)} · every{' '}
                      {rule.interval_count > 1 ? `${rule.interval_count} ` : ''}
                        {rule.frequency === 'daily' ? 'day' : rule.frequency === 'weekly' ? 'week' : rule.frequency === 'monthly' ? 'month' : 'year'}
                      {rule.interval_count > 1 ? 's' : ''} · next {formatDate(rule.next_due_date)}
                    </small>
                  </Link>
                  <em className={rule.status}>{rule.status}</em>
                  {canManage && (
                    <span className="recurring-actions">
                      <button type="button" onClick={() => changeRecurring(rule)}>
                        {rule.status === 'active' ? 'Pause' : 'Resume'}
                      </button>
                      <button type="button" aria-label={`Remove ${rule.description}`} onClick={() => archiveRecurring(rule)}>
                        <Trash2 size={16} />
                      </button>
                    </span>
                  )}
                </article>
              )
            })}
          </div>
        )}
      </section>

      <section className="settings-section">
        <div className="section-title compact">
          <div>
            <p className="eyebrow">Access</p>
            <h2>Members</h2>
          </div>
          <span>{group.members.length}</span>
        </div>
        <div className="member-admin-list">
          {group.members.map((member) => (
            <article key={member.user_id}>
              <Avatar person={member} />
              <span className="member-admin-copy">
                <b>{member.display_name}</b>
                <small>{member.role}</small>
              </span>
              {isOwner && member.user_id !== currentUser.id && (
                <span className="member-actions">
                  <button type="button" onClick={() => transfer(member.user_id)}>
                    Make owner
                  </button>
                  <button type="button" onClick={() => remove(member.user_id)}>
                    <Trash2 size={17} /> Remove
                  </button>
                </span>
              )}
            </article>
          ))}
        </div>
      </section>

      <section className="settings-section" style={{ marginTop: 24 }}>
        <button className="danger-button full-button" type="button" onClick={leave}>
          Leave group
        </button>
      </section>
    </div>
  )
}
