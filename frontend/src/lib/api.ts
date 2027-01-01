import axios, { type AxiosRequestConfig } from 'axios'
import type { AuthTokenResponse, AuthUser, EmailSignupResponse } from '../types/auth'
import type { ImageRecord } from '../types/image'
import { getAccessToken } from './authToken'

const API_BASE = (import.meta.env.VITE_API_URL?.trim() || 'http://127.0.0.1:8000').replace(/\/+$/, '')
const api = axios.create({ baseURL: API_BASE })

api.interceptors.request.use((config) => {
  const token = getAccessToken()
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

function getErrorMessage(cause: unknown) {
  if (axios.isAxiosError<{ detail?: string | Array<{ msg?: string }> }>(cause)) {
    const detail = cause.response?.data?.detail
    if (typeof detail === 'string' && detail.trim()) return detail
    if (Array.isArray(detail) && detail[0]?.msg) return detail[0].msg
    if (!cause.response) {
      return 'Cannot reach the backend API. Check that the backend is running.'
    }
    return `Request failed (${cause.response.status}).`
  }
  return cause instanceof Error ? cause.message : 'The request could not be completed.'
}

export function isAuthenticationError(cause: unknown) {
  return (
    cause instanceof Error &&
    axios.isAxiosError(cause.cause) &&
    cause.cause.response?.status === 401
  )
}

async function request<T>(path: string, config?: AxiosRequestConfig): Promise<T> {
  try {
    const response = await api.request<T>({ url: path, ...config })
    return response.data
  } catch (cause) {
    throw new Error(getErrorMessage(cause), { cause })
  }
}

export async function registerWithPassword(email: string, password: string) {
  try {
    const response = await api.post<EmailSignupResponse>('/auth/register', { email, password })
    return response.data
  } catch (cause) {
    throw new Error(getErrorMessage(cause), { cause })
  }
}

export async function resendRegistrationCode(email: string) {
  try {
    const response = await api.post<{ message: string }>(
      '/auth/register/resend-verification',
      { email },
    )
    return response.data
  } catch (cause) {
    throw new Error(getErrorMessage(cause), { cause })
  }
}

export async function verifyRegistrationEmail(email: string, code: string) {
  try {
    const response = await api.post<AuthTokenResponse>('/auth/register/verify-email', {
      email,
      code,
    })
    return response.data
  } catch (cause) {
    throw new Error(getErrorMessage(cause), { cause })
  }
}

export async function loginWithPassword(email: string, password: string) {
  try {
    const response = await api.post<AuthTokenResponse>('/auth/login', { email, password })
    return response.data
  } catch (cause) {
    throw new Error(getErrorMessage(cause), { cause })
  }
}

export async function loginWithGoogle(idToken: string) {
  try {
    const response = await api.post<AuthTokenResponse>('/auth/google', { id_token: idToken })
    return response.data
  } catch (cause) {
    throw new Error(getErrorMessage(cause), { cause })
  }
}

export async function syncAuthenticatedUser(idToken: string) {
  try {
    const response = await api.post<AuthTokenResponse>('/auth/session', null, {
      headers: { Authorization: `Bearer ${idToken}` },
    })
    return response.data
  } catch (cause) {
    throw new Error(getErrorMessage(cause), { cause })
  }
}

export function logout() {
  return request<void>('/auth/logout', { method: 'POST' })
}

export async function fetchCurrentUser() {
  return request<AuthUser>('/auth/me')
}

export function fetchImages() {
  return request<ImageRecord[]>('/images')
}

export async function fetchServiceStatus() {
  const result = await request<{ status: string }>('/db')
  if (result.status !== 'Database connection successful') {
    throw new Error(result.status)
  }
  return true
}

export function uploadImage(file: File) {
  const body = new FormData()
  body.append('file', file)
  return request<ImageRecord>('/images/upload', { method: 'POST', data: body })
}

export function deleteImage(id: string) {
  return request<void>(`/images/${encodeURIComponent(id)}`, { method: 'DELETE' })
}

export async function fetchImageFile(image: ImageRecord, signal?: AbortSignal) {
  const response = await request<Blob>(image.url, { responseType: 'blob', signal })
  return URL.createObjectURL(response)
}
