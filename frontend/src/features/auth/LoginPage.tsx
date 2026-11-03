import { type FormEvent, useState } from 'react'
import { Eye, EyeOff } from 'lucide-react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { useAuth } from '../../auth'
import { ErrorMessage } from '../../components/ui/ErrorMessage'
import { AuthLayout } from './AuthLayout'
import { GoogleSignInButton } from './GoogleSignInButton'

export function LoginPage() {
  const { login, googleLogin } = useAuth()
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const next = params.get('next') ?? '/'

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    setSubmitting(true)
    setError(null)
    try {
      await login(email, password)
      navigate(next)
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not log in.')
    } finally {
      setSubmitting(false)
    }
  }

  const onGoogleCredential = async (credential: string) => {
    setSubmitting(true)
    setError(null)
    try {
      await googleLogin(credential)
      navigate(next)
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not sign in with Google.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <AuthLayout
      title="Welcome"
      subtitle="Sign in to see your balances, groups, and settlements."
      minimalHeader
    >
      <form className="auth-form" onSubmit={submit}>
        <label className="field">
          <span>EMAIL</span>
          <input
            type="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            placeholder="you@email.com"
            autoComplete="email"
            required
          />
        </label>

        <label className="field">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span>Password</span>
            <span style={{ fontSize: '11px', color: 'var(--accent)', cursor: 'pointer', fontWeight: 600 }}>
              Forgot password?
            </span>
          </div>
          <div className="password-input-wrap">
            <input
              type={showPassword ? 'text' : 'password'}
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              placeholder="••••••••"
              autoComplete="current-password"
              required
            />
            <button
              type="button"
              className="password-toggle"
              onClick={() => setShowPassword((prev) => !prev)}
              aria-label={showPassword ? 'Hide password' : 'Show password'}
            >
              {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
            </button>
          </div>
        </label>

        <ErrorMessage error={error} />

        <button className="primary-button full-button" type="submit" disabled={submitting}>
          {submitting ? 'Signing in…' : 'Continue →'}
        </button>

        <div className="auth-divider">
          <span>or</span>
        </div>

        <GoogleSignInButton onCredential={onGoogleCredential} onError={setError} />

        <p className="auth-footer-text">
          Don’t have an account?{' '}
          <Link to={`/register?next=${encodeURIComponent(next)}`}>Create one</Link>
        </p>
      </form>
    </AuthLayout>
  )
}
