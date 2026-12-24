import { ImageOff } from 'lucide-react'
import type { ImageRecord } from '../types/image'
import { ImageCard } from './ImageCard'

type ImageGalleryProps = {
  images: ImageRecord[]
  emptyTitle: string
  emptyMessage: string
  onPreview: (image: ImageRecord) => void
  onDelete: (image: ImageRecord) => void
}

export function ImageGallery({ images, emptyTitle, emptyMessage, onPreview, onDelete }: ImageGalleryProps) {
  if (images.length === 0) {
    return (
      <div className="flex min-h-64 flex-col items-center justify-center rounded-2xl border border-dashed border-white/[0.1] bg-white/[0.015] px-6 text-center">
        <span className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-white/[0.04] text-[#88867d]">
          <ImageOff aria-hidden="true" className="h-5 w-5" />
        </span>
        <h3 className="text-sm font-medium text-[#e5e2d8]">{emptyTitle}</h3>
        <p className="mt-1.5 max-w-xs text-xs leading-relaxed text-[#85837a]">
          {emptyMessage}
        </p>
      </div>
    )
  }

  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 sm:gap-4 xl:grid-cols-4">
      {images.map((image) => (
        <ImageCard
          image={image}
          key={image.id}
          onDelete={() => onDelete(image)}
          onPreview={() => onPreview(image)}
        />
      ))}
    </div>
  )
}
