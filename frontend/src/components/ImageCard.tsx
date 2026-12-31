import { useState } from 'react'
import { Image as ImageIcon, MoreHorizontal, Trash2 } from 'lucide-react'
import type { ImageRecord } from '../types/image'
import { useAuthenticatedImage } from '../lib/useAuthenticatedImage'

type ImageCardProps = {
  image: ImageRecord
  onPreview: () => void
  onDelete: () => void
}

export function ImageCard({ image, onPreview, onDelete }: ImageCardProps) {
  const [imageFailed, setImageFailed] = useState(false)
  const [menuOpen, setMenuOpen] = useState(false)
  const { src: imageSrc, error: imageError } = useAuthenticatedImage(image)

  return (
    <article className="group min-w-0">
      <button
        aria-label={`Preview ${image.filename}`}
        className="relative block aspect-[1.18/1] w-full overflow-hidden rounded-xl border border-white/[0.07] bg-[#1b1b18] text-left"
        onClick={onPreview}
        type="button"
      >
        {!imageFailed && imageSrc ? (
          <img
            alt={image.filename}
            className="h-full w-full object-cover transition duration-500 group-hover:scale-[1.04]"
            loading="lazy"
            onError={() => setImageFailed(true)}
            src={imageSrc}
          />
        ) : (
          <span
            className="flex h-full items-center justify-center text-[#77766d]"
            title={imageError || undefined}
          >
            <ImageIcon aria-hidden="true" className="h-8 w-8" />
          </span>
        )}
        <span className="pointer-events-none absolute inset-0 bg-gradient-to-t from-black/55 via-transparent to-transparent opacity-0 transition group-hover:opacity-100" />
      </button>
      <div className="relative flex items-center justify-between gap-2 px-0.5 pt-2.5">
        <button
          className="min-w-0 flex-1 truncate text-left text-xs font-medium text-[#dcd9ce] transition hover:text-[#f4d96f]"
          onClick={onPreview}
          title={image.filename}
          type="button"
        >
          {image.filename}
        </button>
        <button
          aria-expanded={menuOpen}
          aria-label={`Actions for ${image.filename}`}
          className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg text-[#85837a] transition hover:bg-white/[0.07] hover:text-white"
          onClick={() => setMenuOpen((open) => !open)}
          type="button"
        >
          <MoreHorizontal aria-hidden="true" className="h-4 w-4" />
        </button>
        {menuOpen && (
          <div className="absolute right-0 top-10 z-10 w-36 rounded-xl border border-white/10 bg-[#23231f] p-1 shadow-xl">
            <button
              className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-left text-xs text-red-200 transition hover:bg-red-400/10"
              onClick={() => {
                setMenuOpen(false)
                onDelete()
              }}
              type="button"
            >
              <Trash2 aria-hidden="true" className="h-3.5 w-3.5" />
              Delete image
            </button>
          </div>
        )}
      </div>
      <p className="mt-1 px-0.5 text-[10px] text-[#77766d]">
        {formatDate(image.created_at)} <span className="mx-1 text-[#4d4c45]">·</span> {formatBytes(image.size)}
      </p>
    </article>
  )
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat(undefined, { month: 'short', day: 'numeric', year: 'numeric' }).format(
    new Date(value),
  )
}

function formatBytes(bytes: number) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}
