import { type FormEvent, useState } from 'react'
import { Eye, EyeOff } from 'lucide-react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { useAuth } from '../../auth'
import { ErrorMessage } from '../../components/ui/ErrorMessage'
import { AuthLayout } from './AuthLayout'
import { GoogleSignInButton } from './GoogleSignInButton'

export function RegisterPage() {
  const { register, googleLogin } = useAuth()
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const [displayName, setDisplayName] = useState('')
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
      await register(displayName, email, password)
      navigate(next)
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not create account.')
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
      setError(reason instanceof Error ? reason.message : 'Could not continue with Google.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <AuthLayout
      title="Create account"
      subtitle="Start sharing bills with friends, flatmates, and trips."
      minimalHeader
    >
      <form className="auth-form" onSubmit={submit}>
        <label className="field">
          <span>YOUR NAME</span>
          <input
            type="text"
            value={displayName}
            onChange={(event) => setDisplayName(event.target.value)}
            placeholder="e.g. Utkarsh"
            autoComplete="name"
            required
          />
        </label>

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
          <span>PASSWORD</span>
          <div className="password-input-wrap">
            <input
              type={showPassword ? 'text' : 'password'}
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              placeholder="At least 8 characters"
              autoComplete="new-password"
              minLength={8}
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
          {submitting ? 'Creating account…' : 'Create account →'}
        </button>

        <div className="auth-divider"><span>or</span></div>
        <GoogleSignInButton onCredential={onGoogleCredential} onError={setError} text="signup_with" />

        <p className="auth-footer-text">
          Already have an account?{' '}
          <Link to={`/login?next=${encodeURIComponent(next)}`}>Sign in</Link>
        </p>
      </form>
    </AuthLayout>
  )
}
