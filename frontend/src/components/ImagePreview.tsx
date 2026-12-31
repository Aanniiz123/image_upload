import { useEffect } from 'react'
import { ArrowDownToLine, CalendarDays, FileImage, HardDrive, LoaderCircle, Trash2, X } from 'lucide-react'
import type { ImageRecord } from '../types/image'
import { useAuthenticatedImage } from '../lib/useAuthenticatedImage'

type ImagePreviewProps = {
  image: ImageRecord
  onClose: () => void
  onDelete: () => void
}

export function ImagePreview({ image, onClose, onDelete }: ImagePreviewProps) {
  useEffect(() => {
    function closeOnEscape(event: KeyboardEvent) {
      if (event.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', closeOnEscape)
    return () => window.removeEventListener('keydown', closeOnEscape)
  }, [onClose])

  const { src: fileUrl, error: imageError } = useAuthenticatedImage(image)

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm sm:p-8"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose()
      }}
    >
      <section
        aria-labelledby="preview-title"
        aria-modal="true"
        className="relative grid max-h-[90vh] w-full max-w-5xl overflow-hidden rounded-2xl border border-white/10 bg-[#191916] shadow-2xl md:grid-cols-[1fr_280px]"
        role="dialog"
      >
        <div className="flex min-h-[280px] items-center justify-center bg-[#10100f] p-4 sm:p-8">
          {fileUrl ? (
            <img
              alt={image.filename}
              className="max-h-[72vh] max-w-full rounded-lg object-contain"
              src={fileUrl}
            />
          ) : imageError ? (
            <p className="text-sm text-red-200" role="alert">{imageError}</p>
          ) : (
            <LoaderCircle aria-label="Loading image" className="h-6 w-6 animate-spin text-[#f4cc45]" />
          )}
        </div>
        <div className="flex flex-col border-t border-white/[0.07] p-5 md:border-l md:border-t-0 md:p-6">
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0">
              <p className="text-[10px] font-semibold uppercase tracking-[0.15em] text-[#8d8b81]">Image details</p>
              <h2 className="mt-2 break-words text-base font-semibold text-[#f1eee5]" id="preview-title">{image.filename}</h2>
            </div>
            <button
              aria-label="Close preview"
              className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg text-[#99978d] transition hover:bg-white/[0.07] hover:text-white"
              onClick={onClose}
              type="button"
            >
              <X aria-hidden="true" className="h-4 w-4" />
            </button>
          </div>
          <dl className="mt-7 space-y-4">
            <Detail icon={<HardDrive aria-hidden="true" className="h-4 w-4" />} label="File size" value={formatBytes(image.size)} />
            <Detail icon={<CalendarDays aria-hidden="true" className="h-4 w-4" />} label="Added" value={new Date(image.created_at).toLocaleString()} />
            <Detail icon={<FileImage aria-hidden="true" className="h-4 w-4" />} label="Format" value={image.filename.split('.').pop()?.toUpperCase() || 'Image'} />
          </dl>
          <div className="mt-auto flex flex-col gap-2 pt-8">
            <a
              download={image.filename}
              href={fileUrl || undefined}
              aria-disabled={!fileUrl}
              className={`inline-flex h-10 items-center justify-center gap-2 rounded-xl bg-[#f4cc45] px-4 text-xs font-semibold text-[#17160f] transition hover:bg-[#ffda5c] ${
                fileUrl ? '' : 'pointer-events-none opacity-50'
              }`}
            >
              <ArrowDownToLine aria-hidden="true" className="h-4 w-4" />
              Download original
            </a>
            <button
              className="inline-flex h-10 items-center justify-center gap-2 rounded-xl border border-white/[0.08] text-xs font-medium text-[#d0cdc2] transition hover:border-red-300/20 hover:bg-red-300/[0.06] hover:text-red-200"
              onClick={onDelete}
              type="button"
            >
              <Trash2 aria-hidden="true" className="h-4 w-4" />
              Delete image
            </button>
          </div>
        </div>
      </section>
    </div>
  )
}

function Detail({ icon, label, value }: { icon: React.ReactNode; label: string; value: string }) {
  return (
    <div className="flex items-start gap-3 text-[#85837a]">
      <span className="mt-0.5 text-[#aaa79b]">{icon}</span>
      <div className="min-w-0">
        <dt className="text-[10px] uppercase tracking-[0.1em]">{label}</dt>
        <dd className="mt-1 break-words text-xs leading-relaxed text-[#d4d1c6]">{value}</dd>
      </div>
    </div>
  )
}

function formatBytes(bytes: number) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}
