const GOOGLE_SCRIPT_SRC = 'https://accounts.google.com/gsi/client'

type GoogleCredentialResponse = {
  credential?: string
}

type GoogleAccountsId = {
  initialize(config: {
    client_id: string
    callback: (response: GoogleCredentialResponse) => void
    auto_select?: boolean
    cancel_on_tap_outside?: boolean
    ux_mode?: 'popup' | 'redirect'
  }): void
  renderButton(
    parent: HTMLElement,
    options: {
      theme?: 'outline' | 'filled_blue' | 'filled_black'
      size?: 'large' | 'medium' | 'small'
      text?: 'signin_with' | 'signup_with' | 'continue_with' | 'signin'
      shape?: 'rectangular' | 'pill' | 'circle' | 'square'
      width?: number
      logo_alignment?: 'left' | 'center'
    },
  ): void
}

declare global {
  interface Window {
    google?: {
      accounts: {
        id: GoogleAccountsId
      }
    }
  }
}

export const googleClientId = import.meta.env.VITE_GOOGLE_CLIENT_ID?.trim() || ''
export const isGoogleConfigured = Boolean(googleClientId)

let scriptPromise: Promise<GoogleAccountsId> | null = null

function loadGoogleIdentity(): Promise<GoogleAccountsId> {
  if (window.google?.accounts.id) return Promise.resolve(window.google.accounts.id)
  if (scriptPromise) return scriptPromise

  scriptPromise = new Promise((resolve, reject) => {
    const existing = document.querySelector<HTMLScriptElement>(`script[src="${GOOGLE_SCRIPT_SRC}"]`)
    const script = existing ?? document.createElement('script')
    script.src = GOOGLE_SCRIPT_SRC
    script.async = true
    script.defer = true
    script.onload = () => {
      if (window.google?.accounts.id) resolve(window.google.accounts.id)
      else reject(new Error('Google sign-in failed to initialize.'))
    }
    script.onerror = () => {
      scriptPromise = null
      reject(new Error('Could not load Google sign-in.'))
    }
    if (!existing) document.head.appendChild(script)
  })

  return scriptPromise
}

export async function renderGoogleButton(
  parent: HTMLElement,
  onCredential: (idToken: string) => void,
) {
  if (!googleClientId) return

  const accounts = await loadGoogleIdentity()
  parent.replaceChildren()
  accounts.initialize({
    client_id: googleClientId,
    auto_select: false,
    ux_mode: 'popup',
    callback: (response) => {
      if (response.credential) onCredential(response.credential)
    },
  })
  accounts.renderButton(parent, {
    theme: 'filled_black',
    size: 'large',
    text: 'continue_with',
    shape: 'rectangular',
    width: Math.max(parent.clientWidth, 320),
    logo_alignment: 'left',
  })
}
