import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Aperture, AlertCircle, LoaderCircle, Mail } from 'lucide-react'
import { isGoogleConfigured, renderGoogleButton } from '../lib/google'

type AuthScreenProps = {
  error: string
  isLoading: boolean
  verificationEmail: string | null
  googleFallbackAvailable: boolean
  onEmailSignIn: (email: string, password: string) => Promise<void>
  onGoogleCredential: (idToken: string) => Promise<void>
  onGoogleFallback: () => Promise<void>
  onRegister: (email: string, password: string) => Promise<void>
  onVerifyEmail: (email: string, code: string) => Promise<void>
  onResendVerification: (email: string) => Promise<void>
  onCancelVerification: () => void
}

export function AuthScreen({
  error,
  isLoading,
  verificationEmail,
  googleFallbackAvailable,
  onEmailSignIn,
  onGoogleCredential,
  onGoogleFallback,
  onRegister,
  onVerifyEmail,
  onResendVerification,
  onCancelVerification,
}: AuthScreenProps) {
  const [isRegistering, setIsRegistering] = useState(false)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [passwordConfirmation, setPasswordConfirmation] = useState('')
  const [verificationCode, setVerificationCode] = useState('')
  const [formError, setFormError] = useState('')
  const [formNotice, setFormNotice] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)
  const googleButtonRef = useRef<HTMLDivElement>(null)
  const isBusy = isLoading || isSubmitting
  const googleAvailable = isGoogleConfigured || googleFallbackAvailable

  useEffect(() => {
    if (!isGoogleConfigured || !googleButtonRef.current || isLoading || verificationEmail) return
    const parent = googleButtonRef.current
    void renderGoogleButton(parent, (idToken) => {
      void runAction(() => onGoogleCredential(idToken))
    }).catch((cause: unknown) => {
      setFormError(cause instanceof Error ? cause.message : 'Could not load Google sign-in.')
    })
  }, [isLoading, isRegistering, onGoogleCredential, verificationEmail])

  async function runAction(action: () => Promise<void>) {
    setFormError('')
    setFormNotice('')
    setIsSubmitting(true)
    try {
      await action()
    } catch (cause) {
      setFormError(cause instanceof Error ? cause.message : 'The request could not be completed.')
    } finally {
      setIsSubmitting(false)
    }
  }

  function submitCredentials(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (isRegistering && password !== passwordConfirmation) {
      setFormError('The passwords do not match.')
      return
    }
    if (password.length < 8) {
      setFormError('Use a password with at least 8 characters.')
      return
    }
    void runAction(() =>
      isRegistering ? onRegister(email, password) : onEmailSignIn(email, password),
    )
  }

  function submitVerification(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!verificationEmail) return
    const code = verificationCode.trim()
    if (!/^\d{6}$/.test(code)) {
      setFormError('Enter the six-digit code from your email.')
      return
    }
    void runAction(() => onVerifyEmail(verificationEmail, code))
  }

  function resendVerificationCode() {
    if (!verificationEmail) return
    void runAction(async () => {
      await onResendVerification(verificationEmail)
      setFormNotice('A new verification code has been sent.')
    })
  }

  function cancelVerification() {
    setVerificationCode('')
    onCancelVerification()
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-[#11110f] px-5 py-12 text-[#f6f4ed]">
      <section className="w-full max-w-md rounded-3xl border border-white/[0.08] bg-[#171715] p-8 shadow-2xl sm:p-10">
        <div className="mb-8 flex items-center gap-3">
          <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#f4cc45] text-[#17160f]">
            <Aperture aria-hidden="true" className="h-5 w-5" strokeWidth={2.5} />
          </span>
          <span className="text-xl font-semibold tracking-[-0.04em]">
            frame<span className="text-[#f4cc45]">.</span>
          </span>
        </div>
        <p className="text-xs font-semibold uppercase tracking-[0.2em] text-[#c1bdad]">
          Your creative space
        </p>
        <h1 className="mt-3 text-3xl font-semibold tracking-[-0.045em]">
          {verificationEmail
            ? 'Verify your email.'
            : isRegistering
              ? 'Create your account.'
              : 'Welcome back.'}
        </h1>
        <p className="mt-3 text-sm leading-relaxed text-[#99978d]">
          {verificationEmail
            ? `Enter the six-digit code sent to ${verificationEmail}.`
            : 'Sign in with Google or create an email account. Your image library stays private.'}
        </p>

        {(error || formError) && (
          <div
            className="mt-6 flex items-start gap-3 rounded-xl border border-red-400/20 bg-red-400/[0.07] px-4 py-3 text-sm text-red-200"
            role="alert"
          >
            <AlertCircle aria-hidden="true" className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{formError || error}</span>
          </div>
        )}
        {formNotice && (
          <p className="mt-4 text-sm text-[#a4cf9b]" role="status">
            {formNotice}
          </p>
        )}
        {!googleAvailable && (
          <p className="mt-6 rounded-xl border border-[#f4cc45]/20 bg-[#f4cc45]/[0.06] px-4 py-3 text-sm text-[#f5df8d]">
            Google sign-in needs <code className="mx-1">VITE_GOOGLE_CLIENT_ID</code> in
            <code className="mx-1">frontend/.env</code>.             Email signup requires backend SMTP settings so we can send the verification code.
          </p>
        )}

        {isLoading ? (
          <div className="mt-8 flex items-center justify-center gap-2 text-sm text-[#aaa79b]">
            <LoaderCircle aria-hidden="true" className="h-4 w-4 animate-spin text-[#f4cc45]" />
            Verifying your account…
          </div>
        ) : verificationEmail ? (
          <div className="mt-7 space-y-4">
            <form className="space-y-4" onSubmit={submitVerification}>
              <label
                className="block space-y-2 text-xs font-medium text-[#cfccc1]"
                htmlFor="verification-code"
              >
                Verification code
                <input
                  autoComplete="one-time-code"
                  className="h-11 w-full rounded-xl border border-white/[0.08] bg-[#11110f] px-3 text-center text-lg tracking-[0.35em] text-white outline-none focus:border-[#f4cc45]/50"
                  id="verification-code"
                  inputMode="numeric"
                  maxLength={6}
                  onChange={(event) => setVerificationCode(event.target.value.replace(/\D/g, ''))}
                  pattern="[0-9]{6}"
                  required
                  value={verificationCode}
                />
              </label>
              <button
                className="flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-[#f4cc45] px-4 text-sm font-semibold text-[#17160f] transition hover:bg-[#ffda5c] disabled:cursor-not-allowed disabled:opacity-50"
                disabled={isBusy}
                type="submit"
              >
                {isSubmitting && <LoaderCircle aria-hidden="true" className="h-4 w-4 animate-spin" />}
                Verify email
              </button>
            </form>
            <button
              className="w-full py-2 text-sm text-[#d7d4c9] transition hover:text-white disabled:opacity-50"
              disabled={isBusy}
              onClick={resendVerificationCode}
              type="button"
            >
              Resend code
            </button>
            <button
              className="w-full py-2 text-xs text-[#85837a] transition hover:text-white"
              onClick={cancelVerification}
              type="button"
            >
              Back to registration
            </button>
          </div>
        ) : (
          <>
            <div className="mt-7 grid grid-cols-2 rounded-xl border border-white/[0.08] bg-[#11110f] p-1">
              <button
                className={`rounded-lg py-2 text-sm transition ${
                  !isRegistering ? 'bg-[#26251f] font-medium text-white' : 'text-[#99978d] hover:text-white'
                }`}
                onClick={() => {
                  setIsRegistering(false)
                  setFormError('')
                }}
                type="button"
              >
                Sign in
              </button>
              <button
                className={`rounded-lg py-2 text-sm transition ${
                  isRegistering ? 'bg-[#26251f] font-medium text-white' : 'text-[#99978d] hover:text-white'
                }`}
                onClick={() => {
                  setIsRegistering(true)
                  setFormError('')
                }}
                type="button"
              >
                Register
              </button>
            </div>

            <form className="mt-5 space-y-4" onSubmit={submitCredentials}>
              <label className="block space-y-2 text-xs font-medium text-[#cfccc1]" htmlFor="email">
                Email address
                <input
                  autoComplete="email"
                  className="h-11 w-full rounded-xl border border-white/[0.08] bg-[#11110f] px-3 text-sm text-white outline-none focus:border-[#f4cc45]/50"
                  id="email"
                  onChange={(event) => setEmail(event.target.value)}
                  required
                  type="email"
                  value={email}
                />
              </label>
              <label className="block space-y-2 text-xs font-medium text-[#cfccc1]" htmlFor="password">
                Password
                <input
                  autoComplete={isRegistering ? 'new-password' : 'current-password'}
                  className="h-11 w-full rounded-xl border border-white/[0.08] bg-[#11110f] px-3 text-sm text-white outline-none focus:border-[#f4cc45]/50"
                  id="password"
                  minLength={8}
                  onChange={(event) => setPassword(event.target.value)}
                  required
                  type="password"
                  value={password}
                />
              </label>
              {isRegistering && (
                <label
                  className="block space-y-2 text-xs font-medium text-[#cfccc1]"
                  htmlFor="password-confirmation"
                >
                  Confirm password
                  <input
                    autoComplete="new-password"
                    className="h-11 w-full rounded-xl border border-white/[0.08] bg-[#11110f] px-3 text-sm text-white outline-none focus:border-[#f4cc45]/50"
                    id="password-confirmation"
                    minLength={8}
                    onChange={(event) => setPasswordConfirmation(event.target.value)}
                    required
                    type="password"
                    value={passwordConfirmation}
                  />
                </label>
              )}
              <button
                className="flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-[#f4cc45] px-4 text-sm font-semibold text-[#17160f] transition hover:bg-[#ffda5c] disabled:cursor-not-allowed disabled:opacity-50"
                disabled={isBusy}
                type="submit"
              >
                {isSubmitting && <LoaderCircle aria-hidden="true" className="h-4 w-4 animate-spin" />}
                {isRegistering ? 'Create account' : 'Sign in with email'}
              </button>
            </form>

            <div className="my-5 flex items-center gap-3 text-[10px] uppercase tracking-[0.15em] text-[#77766d]">
              <span className="h-px flex-1 bg-white/[0.08]" />
              or continue with
              <span className="h-px flex-1 bg-white/[0.08]" />
            </div>
            {isGoogleConfigured ? (
              <div className="flex min-h-11 justify-center overflow-hidden rounded-xl" ref={googleButtonRef} />
            ) : (
              <button
                className="flex h-11 w-full items-center justify-center gap-3 rounded-xl border border-white/[0.1] text-sm font-medium text-[#e5e2d8] transition hover:bg-white/[0.04] disabled:cursor-not-allowed disabled:opacity-50"
                disabled={!googleFallbackAvailable || isBusy}
                onClick={() => void runAction(onGoogleFallback)}
                type="button"
              >
                <span aria-hidden="true" className="text-base font-bold">G</span>
                Continue with Google
              </button>
            )}
          </>
        )}

        <p className="mt-7 flex items-center justify-center gap-1.5 text-center text-[11px] leading-relaxed text-[#77766d]">
          <Mail aria-hidden="true" className="h-3.5 w-3.5" />
          Your session stays on this device until you sign out.
        </p>
      </section>
    </main>
  )
}
