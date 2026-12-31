import axios, { type AxiosRequestConfig } from 'axios'
import type { AuthUser } from '../types/auth'
import type { ImageRecord } from '../types/image'
import { firebaseAuth } from './firebase'

const API_BASE = (import.meta.env.VITE_API_URL?.trim() || 'http://127.0.0.1:8000').replace(/\/+$/, '')
const api = axios.create({ baseURL: API_BASE })

api.interceptors.request.use(async (config) => {
  const user = firebaseAuth?.currentUser
  if (!user) throw new Error('Sign in to access your image library.')
  config.headers.Authorization = `Bearer ${await user.getIdToken()}`
  return config
})

function getErrorMessage(cause: unknown) {
  if (axios.isAxiosError<{ detail?: string }>(cause)) {
    if (cause.response?.data?.detail) return cause.response.data.detail
    if (!cause.response) {
      return 'Cannot reach the backend API. Check that the backend is running.'
    }
    return `Request failed (${cause.response.status}).`
  }
  return cause instanceof Error ? cause.message : 'The request could not be completed.'
}

async function request<T>(path: string, config?: AxiosRequestConfig): Promise<T> {
  try {
    const response = await api.request<T>({ url: path, ...config })
    return response.data
  } catch (cause) {
    throw new Error(getErrorMessage(cause), { cause })
  }
}

export async function syncAuthenticatedUser(idToken: string) {
  try {
    const response = await api.post<AuthUser>('/auth/session', null, {
      headers: { Authorization: `Bearer ${idToken}` },
    })
    return response.data
  } catch (cause) {
    throw new Error(getErrorMessage(cause), { cause })
  }
}

export async function sendEmailOtp(idToken: string) {
  try {
    await api.post('/auth/email/otp', null, {
      headers: { Authorization: `Bearer ${idToken}` },
    })
  } catch (cause) {
    throw new Error(getErrorMessage(cause), { cause })
  }
}

export async function verifyEmailOtp(idToken: string, code: string) {
  try {
    const response = await api.post<AuthUser>(
      '/auth/email/otp/verify',
      { code },
      { headers: { Authorization: `Bearer ${idToken}` } },
    )
    return response.data
  } catch (cause) {
    throw new Error(getErrorMessage(cause), { cause })
  }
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
