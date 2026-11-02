import { type FormEvent, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, type GroupIcon } from '../../api'
import { groupCoverNames, groupCovers, detectGroupCover } from '../../covers'
import { groupIcons } from '../../presenters'
import { AppLayout } from '../../components/layout/AppLayout'
import { BackHeader } from '../../components/ui/BackHeader'
import { ErrorMessage } from '../../components/ui/ErrorMessage'

const groupIconOptions = Object.keys(groupCovers) as GroupIcon[]

export function NewGroupPage() {
  const navigate = useNavigate()
  const [icon, setIcon] = useState<GroupIcon>('default')
  const [manualIcon, setManualIcon] = useState(false)
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [currency, setCurrency] = useState('INR')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleNameChange = (val: string) => {
    setName(val)
    if (!manualIcon) {
      setIcon(detectGroupCover(val))
    }
  }

  const handleSelectIcon = (key: GroupIcon) => {
    setIcon(key)
    setManualIcon(true)
  }

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    setSaving(true)
    setError(null)
    try {
      const group = await api.createGroup({
        name,
        description: description || null,
        icon_key: icon,
        currency_code: currency,
      })
      navigate(`/groups/${group.id}`)
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not create group.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <AppLayout nav={false}>
      <BackHeader title="Create a group" />
      <form className="new-group-form" onSubmit={submit}>
        <section className="new-group-hero">
          <div className="group-cover-preview">
            <img src={groupCovers[icon]} alt={groupCoverNames[icon]} />
            <span className="cover-badge">
              {groupIcons[icon]} {groupCoverNames[icon]}
            </span>
          </div>
          <p>{manualIcon ? 'Custom cover selected.' : 'Cover updates automatically based on group name.'}</p>
        </section>

        <div className="icon-picker">
          {groupIconOptions.map((key) => (
            <button
              className={key === icon ? 'selected' : ''}
              type="button"
              onClick={() => handleSelectIcon(key)}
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
            <input
              value={name}
              onChange={(event) => handleNameChange(event.target.value)}
              placeholder="e.g. Bali escape, Maple House, Sunday brunch"
              required
            />
          </label>
          <label className="field">
            <span>Description (optional)</span>
            <textarea
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              placeholder="What are you sharing expenses for?"
              rows={3}
            />
          </label>
          <label className="field">
            <span>Default currency</span>
            <select value={currency} onChange={(event) => setCurrency(event.target.value)}>
              <option value="INR">INR — Indian rupee (₹)</option>
              <option value="GBP">GBP — British pound (£)</option>
              <option value="EUR">EUR — Euro (€)</option>
              <option value="USD">USD — US dollar ($)</option>
            </select>
          </label>
        </section>

        <ErrorMessage error={error} />
        <button className="primary-button full-button" disabled={saving}>
          {saving ? 'Creating…' : 'Create group'}
        </button>
      </form>
    </AppLayout>
  )
}
