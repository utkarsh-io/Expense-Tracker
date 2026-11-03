import { useEffect, useRef, useState } from 'react'

type GoogleCredentialResponse = { credential: string }
type GoogleIdentityApi = {
  initialize: (options: { client_id: string; callback: (response: GoogleCredentialResponse) => void }) => void
  renderButton: (element: HTMLElement, options: { type: string; theme: string; size: string; text: string; shape: string; width: number }) => void
}

declare global {
  interface Window {
    google?: { accounts: { id: GoogleIdentityApi } }
  }
}

const clientId = import.meta.env.VITE_GOOGLE_CLIENT_ID as string | undefined
let scriptPromise: Promise<void> | null = null

function loadGoogleScript(): Promise<void> {
  if (window.google?.accounts?.id) return Promise.resolve()
  if (!scriptPromise) {
    scriptPromise = new Promise<void>((resolve, reject) => {
      const script = document.createElement('script')
      script.src = 'https://accounts.google.com/gsi/client'
      script.async = true
      script.defer = true
      script.onload = () => resolve()
      script.onerror = () => reject(new Error('Google sign-in could not load. Please try again.'))
      document.head.appendChild(script)
    }).catch((error) => { scriptPromise = null; throw error })
  }
  return scriptPromise
}

export function GoogleSignInButton({ onCredential, onError, text = 'continue_with' }: {
  onCredential: (credential: string) => void
  onError: (message: string) => void
  text?: string
}) {
  const containerRef = useRef<HTMLDivElement>(null)
  const callbackRef = useRef(onCredential)
  const [loadError, setLoadError] = useState(false)
  callbackRef.current = onCredential

  useEffect(() => {
    if (!clientId) return
    let active = true
    loadGoogleScript().then(() => {
      if (!active || !containerRef.current || !window.google) return
      window.google.accounts.id.initialize({ client_id: clientId, callback: ({ credential }) => callbackRef.current(credential) })
      containerRef.current.replaceChildren()
      window.google.accounts.id.renderButton(containerRef.current, {
        type: 'standard', theme: 'outline', size: 'large', text, shape: 'rectangular', width: Math.min(400, containerRef.current.clientWidth || 320),
      })
    }).catch((error) => {
      if (active) { setLoadError(true); onError(error instanceof Error ? error.message : 'Google sign-in could not load.') }
    })
    return () => { active = false }
  }, [text, onError])

  if (!clientId) return <p className="auth-google-status">Google sign-in is not configured yet.</p>
  if (loadError) return null
  return <div className="auth-google-button" ref={containerRef} />
}
