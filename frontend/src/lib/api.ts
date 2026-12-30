import type { ImageRecord } from '../types/image'

const API_BASE = (import.meta.env.VITE_API_URL || 'https://anish.tail696ea1.ts.net/').replace(/\/+$/, '')

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(`${API_BASE}${path}`, options)
  } catch {
    throw new Error('Cannot reach the image service. Check that the backend is running.')
  }

  if (!response.ok) {
    let detail = `Request failed (${response.status}).`
    try {
      const body = (await response.json()) as { detail?: string }
      if (body.detail) detail = body.detail
    } catch {
      // Keep the HTTP status message when the server did not return JSON.
    }
    throw new Error(detail)
  }

  if (response.status === 204) return undefined as T
  return (await response.json()) as T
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
  return request<ImageRecord>('/images/upload', { method: 'POST', body })
}

export function deleteImage(id: string) {
  return request<void>(`/images/${encodeURIComponent(id)}`, { method: 'DELETE' })
}

export function imageFileUrl(image: ImageRecord) {
  return new URL(image.url, `${API_BASE}/`).toString()
}
