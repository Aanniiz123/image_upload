import { useEffect, useState } from 'react'
import type { ImageRecord } from '../types/image'
import { fetchImageFile } from './api'

export function useAuthenticatedImage(image: ImageRecord) {
  const [result, setResult] = useState<{ key: string; src: string | null; error: string | null }>({
    key: '',
    src: null,
    error: null,
  })

  useEffect(() => {
    const controller = new AbortController()
    let objectUrl: string | null = null
    const key = `${image.id}:${image.url}`

    void fetchImageFile(image, controller.signal)
      .then((url) => {
        objectUrl = url
        if (controller.signal.aborted) {
          URL.revokeObjectURL(url)
        } else {
          setResult({ key, src: url, error: null })
        }
      })
      .catch((cause: unknown) => {
        if (!controller.signal.aborted) {
          setResult({
            key,
            src: null,
            error: cause instanceof Error ? cause.message : 'Could not load the image.',
          })
        }
      })

    return () => {
      controller.abort()
      if (objectUrl) URL.revokeObjectURL(objectUrl)
    }
  }, [image])

  const key = `${image.id}:${image.url}`
  return result.key === key ? result : { src: null, error: null }
}
