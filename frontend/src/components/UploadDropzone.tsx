import { useRef, useState } from 'react'
import { ArrowUpFromLine, Check, ImagePlus, LoaderCircle, Sparkles } from 'lucide-react'

const ACCEPTED_TYPES = ['image/jpeg', 'image/png', 'image/gif', 'image/webp']
const MAX_SIZE = 10 * 1024 * 1024

type UploadDropzoneProps = {
  disabled: boolean
  onUpload: (file: File) => void
}

export function UploadDropzone({ disabled, onUpload }: UploadDropzoneProps) {
  const inputRef = useRef<HTMLInputElement>(null)
  const [isDragging, setIsDragging] = useState(false)
  const [localError, setLocalError] = useState('')

  function chooseFile(file?: File) {
    if (!file) return
    if (!ACCEPTED_TYPES.includes(file.type)) {
      setLocalError('Choose a JPEG, PNG, GIF, or WebP image.')
      return
    }
    if (file.size > MAX_SIZE) {
      setLocalError('Images must be smaller than 10 MB.')
      return
    }
    setLocalError('')
    onUpload(file)
    if (inputRef.current) inputRef.current.value = ''
  }

  return (
    <section
      aria-label="Upload an image"
      className={`relative overflow-hidden rounded-2xl border transition ${
        isDragging
          ? 'border-[#f4cc45]/70 bg-[#f4cc45]/[0.08]'
          : 'border-[#f4cc45]/20 bg-[#191916]'
      }`}
      onDragEnter={(event) => {
        event.preventDefault()
        setIsDragging(true)
      }}
      onDragLeave={(event) => {
        if (!event.currentTarget.contains(event.relatedTarget as Node | null)) setIsDragging(false)
      }}
      onDragOver={(event) => event.preventDefault()}
      onDrop={(event) => {
        event.preventDefault()
        setIsDragging(false)
        chooseFile(event.dataTransfer.files[0])
      }}
    >
      <div className="upload-grid pointer-events-none absolute inset-0 opacity-50" />
      <div className="pointer-events-none absolute -right-10 -top-24 h-64 w-64 rounded-full bg-[#f4cc45]/[0.06] blur-3xl" />
      <div className="relative flex flex-col items-center px-5 py-8 text-center sm:py-10">
        <span className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl border border-[#f4cc45]/25 bg-[#f4cc45]/[0.09] text-[#f4d96f] shadow-[0_0_36px_rgba(244,204,69,0.08)]">
          {disabled ? (
            <LoaderCircle aria-hidden="true" className="h-5 w-5 animate-spin" />
          ) : (
            <ArrowUpFromLine aria-hidden="true" className="h-5 w-5" />
          )}
        </span>
        <h2 className="text-base font-semibold tracking-tight">
          {disabled ? 'Adding to your library…' : 'Drop your next favorite here'}
        </h2>
        <p className="mt-1.5 max-w-md text-xs leading-relaxed text-[#99978d]">
          Drag an image into this space, or browse your device. Your memories are one click away.
        </p>
        <button
          className="mt-5 inline-flex items-center gap-2 rounded-xl bg-[#f4cc45] px-4 py-2.5 text-xs font-semibold text-[#17160f] shadow-[0_6px_22px_rgba(244,204,69,0.13)] transition hover:-translate-y-0.5 hover:bg-[#ffda5c] disabled:cursor-wait disabled:opacity-60"
          disabled={disabled}
          onClick={() => inputRef.current?.click()}
          type="button"
        >
          <ImagePlus aria-hidden="true" className="h-4 w-4" />
          Browse images
        </button>
        <input
          ref={inputRef}
          accept={ACCEPTED_TYPES.join(',')}
          className="sr-only"
          disabled={disabled}
          id="image-upload-input"
          onChange={(event) => chooseFile(event.target.files?.[0])}
          type="file"
        />
        <div className="mt-4 flex flex-wrap items-center justify-center gap-x-3 gap-y-1 text-[10px] text-[#77766d]">
          <span className="inline-flex items-center gap-1"><Check aria-hidden="true" className="h-3 w-3 text-[#a8ca83]" /> JPG, PNG, GIF, WebP</span>
          <span className="hidden text-[#4d4c45] sm:inline">·</span>
          <span>Up to 10 MB</span>
          <span className="hidden text-[#4d4c45] sm:inline">·</span>
          <span className="inline-flex items-center gap-1"><Sparkles aria-hidden="true" className="h-3 w-3 text-[#f4cc45]" /> Full quality</span>
        </div>
        {localError && <p className="mt-3 text-xs text-red-300" role="alert">{localError}</p>}
      </div>
    </section>
  )
}
