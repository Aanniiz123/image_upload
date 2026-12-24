export type ImageRecord = {
  id: string
  filename: string
  size: number
  url: string
  created_at: string
  updated_at: string
}

export type LibraryFilter = 'all' | 'recent'
