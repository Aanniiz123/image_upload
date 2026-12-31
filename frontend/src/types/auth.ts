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
