import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Camera, Check, LogOut, Pencil, Trash2, X } from 'lucide-react'
import { api } from '../../api'
import { useAuth } from '../../auth'
import { AppLayout } from '../../components/layout/AppLayout'
import { ErrorMessage } from '../../components/ui/ErrorMessage'
import { GoogleSignInButton } from '../auth/GoogleSignInButton'

export function ProfilePage() {
  const { user, setUser, logout } = useAuth()
  const navigate = useNavigate()
  const fileInputRef = useRef<HTMLInputElement>(null)

  const [editingName, setEditingName] = useState(false)
  const [name, setName] = useState(user?.display_name ?? '')
  const [saving, setSaving] = useState(false)
  const [saved, setSaved] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [removingAvatar, setRemovingAvatar] = useState(false)
  const [signingOut, setSigningOut] = useState(false)
  const [googleConnected, setGoogleConnected] = useState<boolean | null>(null)

  useEffect(() => {
    api.googleStatus().then(({ connected }) => setGoogleConnected(connected)).catch(() => setGoogleConnected(null))
  }, [])

  const connectGoogle = async (credential: string) => {
    setError(null)
    try {
      await api.linkGoogle(credential)
      setGoogleConnected(true)
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not connect Google.')
    }
  }

  if (!user) return null

  const saveName = async () => {
    const trimmed = name.trim()
    if (trimmed === user.display_name) { setEditingName(false); return }
    setSaving(true)
    setError(null)
    try {
      const updated = await api.updateMe(trimmed)
      setUser(updated)
      setSaved(true)
      setEditingName(false)
      setTimeout(() => setSaved(false), 3000)
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not save profile.')
    } finally {
      setSaving(false)
    }
  }

  const cancelEdit = () => {
    setName(user.display_name)
    setEditingName(false)
    setError(null)
  }

  const uploadAvatar = async (file?: File) => {
    if (!file) return
    setError(null)
    try {
      const updated = await api.uploadAvatar(file)
      setUser(updated)
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not upload avatar.')
    }
  }

  const removeAvatar = async () => {
    setRemovingAvatar(true)
    setError(null)
    try {
      await api.deleteAvatar()
      setUser({ ...user, avatar_url: null })
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not remove avatar.')
    } finally {
      setRemovingAvatar(false)
    }
  }

  const signOut = async () => {
    setSigningOut(true)
    await logout()
    navigate('/login')
  }

  const initials = user.display_name
    .split(' ')
    .map((w) => w[0])
    .join('')
    .toUpperCase()
    .slice(0, 2)

  return (
    <AppLayout>
      <header style={{ paddingTop: 10, marginBottom: 24 }}>
        <h1 style={{ margin: 0, fontSize: '36px', fontWeight: 800, fontFamily: 'var(--font-editorial)' }}>Profile</h1>
      </header>

      {/* ─── Identity Card ─── */}
      <section className="profile-identity-card">
        {/* Avatar with overlay badge buttons */}
        <div className="profile-avatar-wrap">
          <div className="profile-avatar-circle">
            {user.avatar_url
              ? <img src={user.avatar_url} alt="Your avatar" />
              : <span>{initials}</span>}
          </div>

          {/* Badge button: camera (always) */}
          <button
            type="button"
            className="profile-avatar-badge"
            style={{ right: user.avatar_url ? 26 : 0 }}
            title="Change profile picture"
            onClick={() => fileInputRef.current?.click()}
          >
            <Camera size={12} />
          </button>

          {/* Badge button: delete (only when photo exists) */}
          {user.avatar_url && (
            <button
              type="button"
              className="profile-avatar-badge profile-avatar-badge--danger"
              style={{ right: 0 }}
              title="Remove profile picture"
              disabled={removingAvatar}
              onClick={removeAvatar}
            >
              <Trash2 size={12} />
            </button>
          )}

          <input
            ref={fileInputRef}
            type="file"
            accept="image/jpeg,image/png,image/webp"
            style={{ display: 'none' }}
            onChange={(e) => uploadAvatar(e.target.files?.[0])}
          />
        </div>

        {/* Name / email info */}
        <div className="profile-identity-info">
          {editingName ? (
            <div className="profile-name-edit-row">
              <input
                className="profile-name-input"
                value={name}
                autoFocus
                onChange={(e) => setName(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') saveName()
                  if (e.key === 'Escape') cancelEdit()
                }}
              />
              <button
                type="button"
                className="profile-inline-btn profile-inline-btn--save"
                disabled={saving}
                onClick={saveName}
                title="Save"
              >
                {saving ? '…' : <Check size={14} />}
              </button>
              <button
                type="button"
                className="profile-inline-btn profile-inline-btn--cancel"
                onClick={cancelEdit}
                title="Cancel"
              >
                <X size={14} />
              </button>
            </div>
          ) : (
            <div className="profile-name-view-row">
              <span className="profile-display-name">{user.display_name}</span>
              <button
                type="button"
                className="profile-pencil-btn"
                title="Edit display name"
                onClick={() => { setEditingName(true); setSaved(false) }}
              >
                <Pencil size={12} />
              </button>
            </div>
          )}

          <p className="profile-meta-email">{user.email}</p>
          <span className="verified">
            <Check size={13} /> Active account
          </span>
        </div>
      </section>

      {/* ─── Settings ─── */}
      <section className="settings-card">
        <div className="settings-row" style={{ cursor: 'default' }}>
          <span className="settings-row-label">
            <b>Email address</b>
            <small>Account email cannot be changed</small>
          </span>
          <strong style={{ fontSize: 14, textAlign: 'right', wordBreak: 'break-all' }}>
            {user.email}
          </strong>
        </div>

        <button
          className="settings-row profile-signout-row"
          type="button"
          disabled={signingOut}
          onClick={signOut}
        >
          <span className="settings-row-label">
            <b>Sign out</b>
            <small>End this session on this device</small>
          </span>
          <span className="profile-signout-icon">
            <LogOut size={16} />
          </span>
        </button>
      </section>

      <section className="settings-card" style={{ marginTop: 20, padding: 20 }}>
        <strong>Google sign-in</strong>
        <p style={{ margin: '6px 0 14px', color: 'var(--muted)' }}>
          {googleConnected ? 'Connected. You can sign in with Google.' : 'Connect your Google account to use it for sign-in.'}
        </p>
        {googleConnected === false && <GoogleSignInButton onCredential={connectGoogle} onError={setError} text="signin_with" />}
      </section>

      {saved && (
        <div className="profile-success-banner">
          <Check size={14} /> Display name updated.
        </div>
      )}
      <ErrorMessage error={error} />
    </AppLayout>
  )
}
