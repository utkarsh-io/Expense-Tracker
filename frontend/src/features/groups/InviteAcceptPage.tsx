import { useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { Users } from 'lucide-react'
import { api } from '../../api'
import { useAuth } from '../../auth'
import { useAsync } from '../../hooks'
import { AppLayout } from '../../components/layout/AppLayout'
import { Brand } from '../../components/ui/Brand'
import { StatusView } from '../../components/ui/StatusView'
import { ErrorMessage } from '../../components/ui/ErrorMessage'

export function InviteAcceptPage() {
  const { token = '' } = useParams()
  const { user } = useAuth()
  const navigate = useNavigate()
  const state = useAsync(() => api.previewInvite(token), [token])
  const [joining, setJoining] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const join = async () => {
    if (!user) {
      navigate(`/login?next=${encodeURIComponent(`/invite/${token}`)}`)
      return
    }
    setJoining(true)
    setError(null)
    try {
      const result = await api.joinInvite(token)
      navigate(`/groups/${result.group_id}`)
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not join group.')
    } finally {
      setJoining(false)
    }
  }

  return (
    <AppLayout nav={false}>
      <div className="invite-page">
        <Brand />
        <StatusView loading={state.loading} error={state.error} onRetry={state.reload}>
          {state.data && (
            <>
              <span className="invite-icon">
                <Users size={32} />
              </span>
              <p className="eyebrow">You’re invited</p>
              <h1>Join {state.data.group_name}</h1>
              <p>
                This group uses {state.data.currency_code}. Sign in or continue with your current
                account to join.
              </p>
              <ErrorMessage error={error} />
              <button
                className="primary-button full-button"
                type="button"
                disabled={joining}
                onClick={join}
              >
                {joining ? 'Joining…' : user ? 'Join group' : 'Sign in to join'}
              </button>
            </>
          )}
        </StatusView>
      </div>
    </AppLayout>
  )
}
