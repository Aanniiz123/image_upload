export type AuthUser = {
  uid: string
  email: string | null
  display_name: string | null
  photo_url: string | null
  provider: string
  email_verified: boolean
  created_at: string
  last_login_at: string
}

export type AuthTokenResponse = {
  access_token: string
  token_type: string
  user: AuthUser
}

export type EmailSignupResponse = {
  email: string
  verification_required: boolean
}
