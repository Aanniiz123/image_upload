import { useState, type FormEvent } from 'react'
import { Aperture, AlertCircle, LoaderCircle, Mail } from 'lucide-react'

type AuthScreenProps = {
  configured: boolean
  error: string
  isLoading: boolean
  needsEmailOtp: boolean
  onEmailSignIn: (email: string, password: string) => Promise<void>
  onGoogleSignIn: () => Promise<void>
  onRegister: (email: string, password: string) => Promise<void>
  onResendOtp: () => Promise<void>
  onSignOut?: () => void
  onVerifyOtp: (code: string) => Promise<void>
  userEmail?: string | null
}

export function AuthScreen({
  configured,
  error,
  isLoading,
  needsEmailOtp,
  onEmailSignIn,
  onGoogleSignIn,
  onRegister,
  onResendOtp,
  onSignOut,
  onVerifyOtp,
  userEmail,
}: AuthScreenProps) {
  const [isRegistering, setIsRegistering] = useState(false)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [passwordConfirmation, setPasswordConfirmation] = useState('')
  const [code, setCode] = useState('')
  const [formError, setFormError] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)
  const isBusy = isLoading || isSubmitting

  async function runAction(action: () => Promise<void>) {
    setFormError('')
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
    void runAction(() =>
      isRegistering ? onRegister(email, password) : onEmailSignIn(email, password),
    )
  }

  function submitOtp(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    void runAction(() => onVerifyOtp(code))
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
          {needsEmailOtp
            ? 'Check your email.'
            : isRegistering
              ? 'Create your account.'
              : 'Welcome back.'}
        </h1>
        <p className="mt-3 text-sm leading-relaxed text-[#99978d]">
          {needsEmailOtp
            ? `Enter the six-digit verification code sent to ${userEmail || 'your email address'}. It expires in 10 minutes.`
            : 'Sign in with Google or use your email to keep your image library private.'}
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
        {!configured && (
          <p className="mt-6 rounded-xl border border-[#f4cc45]/20 bg-[#f4cc45]/[0.06] px-4 py-3 text-sm text-[#f5df8d]">
            Firebase is not configured. Add the Firebase web app values to
            <code className="mx-1">frontend/.env</code> and restart the frontend.
          </p>
        )}

        {isLoading ? (
          <div className="mt-8 flex items-center justify-center gap-2 text-sm text-[#aaa79b]">
            <LoaderCircle aria-hidden="true" className="h-4 w-4 animate-spin text-[#f4cc45]" />
            Verifying your account…
          </div>
        ) : needsEmailOtp ? (
          <form className="mt-7 space-y-4" onSubmit={submitOtp}>
            <label className="block text-xs font-medium text-[#cfccc1]" htmlFor="email-otp">
              Verification code
            </label>
            <input
              autoComplete="one-time-code"
              className="h-12 w-full rounded-xl border border-white/[0.08] bg-[#11110f] px-4 text-center text-lg tracking-[0.4em] text-white outline-none focus:border-[#f4cc45]/50"
              id="email-otp"
              inputMode="numeric"
              maxLength={6}
              onChange={(event) => setCode(event.target.value.replace(/\D/g, '').slice(0, 6))}
              pattern="[0-9]{6}"
              placeholder="000000"
              required
              value={code}
            />
            <button
              className="flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-[#f4cc45] px-4 text-sm font-semibold text-[#17160f] transition hover:bg-[#ffda5c] disabled:cursor-not-allowed disabled:opacity-50"
              disabled={!configured || isBusy || code.length !== 6}
              type="submit"
            >
              {isSubmitting && <LoaderCircle aria-hidden="true" className="h-4 w-4 animate-spin" />}
              Verify email
            </button>
            <button
              className="w-full py-2 text-sm text-[#c1bdad] transition hover:text-white disabled:opacity-50"
              disabled={isBusy}
              onClick={() => void runAction(onResendOtp)}
              type="button"
            >
              Resend code
            </button>
          </form>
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
                  minLength={6}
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
                    minLength={6}
                    onChange={(event) => setPasswordConfirmation(event.target.value)}
                    required
                    type="password"
                    value={passwordConfirmation}
                  />
                </label>
              )}
              <button
                className="flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-[#f4cc45] px-4 text-sm font-semibold text-[#17160f] transition hover:bg-[#ffda5c] disabled:cursor-not-allowed disabled:opacity-50"
                disabled={!configured || isBusy}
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
            <button
              className="flex h-11 w-full items-center justify-center gap-3 rounded-xl border border-white/[0.1] text-sm font-medium text-[#e5e2d8] transition hover:bg-white/[0.04] disabled:cursor-not-allowed disabled:opacity-50"
              disabled={!configured || isBusy}
              onClick={() => void runAction(onGoogleSignIn)}
              type="button"
            >
              <span aria-hidden="true" className="text-base font-bold">G</span>
              Continue with Google
            </button>
          </>
        )}

        {userEmail && onSignOut && (
          <button
            className="mt-3 w-full py-2 text-sm text-[#99978d] transition hover:text-white"
            onClick={onSignOut}
            type="button"
          >
            Sign out of {userEmail}
          </button>
        )}
        <p className="mt-7 flex items-center justify-center gap-1.5 text-center text-[11px] leading-relaxed text-[#77766d]">
          <Mail aria-hidden="true" className="h-3.5 w-3.5" />
          Registration requires a one-time email code.
        </p>
      </section>
    </main>
  )
}
