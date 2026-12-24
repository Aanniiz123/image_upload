import { useCallback, useEffect, useMemo, useState } from 'react'
import { AlertCircle, ImagePlus, LoaderCircle } from 'lucide-react'
import { AppSidebar } from './components/AppSidebar'
import { ImageGallery } from './components/ImageGallery'
import { ImagePreview } from './components/ImagePreview'
import { Topbar } from './components/Topbar'
import { UploadDropzone } from './components/UploadDropzone'
import { deleteImage, fetchImages, fetchServiceStatus, uploadImage } from './lib/api'
import type { ImageRecord, LibraryFilter } from './types/image'

function App() {
  const [images, setImages] = useState<ImageRecord[]>([])
  const [filter, setFilter] = useState<LibraryFilter>('all')
  const [search, setSearch] = useState('')
  const [selectedImage, setSelectedImage] = useState<ImageRecord | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [isUploading, setIsUploading] = useState(false)
  const [isOnline, setIsOnline] = useState<boolean | null>(null)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  const refreshImages = useCallback(async () => {
    setIsLoading(true)
    setError('')
    try {
      setImages(await fetchImages())
      setIsOnline(true)
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Could not load your images.')
      setIsOnline(false)
    } finally {
      setIsLoading(false)
    }
  }, [])

  useEffect(() => {
    let active = true
    void fetchImages()
      .then((items) => {
        if (active) {
          setImages(items)
          setIsOnline(true)
        }
      })
      .catch((cause: unknown) => {
        if (active) {
          setError(cause instanceof Error ? cause.message : 'Could not load your images.')
          setIsOnline(false)
        }
      })
      .finally(() => {
        if (active) setIsLoading(false)
      })
    void fetchServiceStatus()
      .then(() => {
        if (active) setIsOnline(true)
      })
      .catch(() => {
        if (active) setIsOnline(false)
      })
    return () => {
      active = false
    }
  }, [])

  const visibleImages = useMemo(() => {
    const query = search.trim().toLowerCase()
    const filtered = images.filter((image) => image.filename.toLowerCase().includes(query))
    return filter === 'recent' ? filtered.slice(0, 8) : filtered
  }, [filter, images, search])

  const totalSize = images.reduce((total, image) => total + image.size, 0)

  async function handleUpload(file: File) {
    setIsUploading(true)
    setError('')
    setNotice('')
    try {
      const uploaded = await uploadImage(file)
      setImages((current) =>
        [uploaded, ...current.filter((image) => image.id !== uploaded.id)].sort(
          (left, right) =>
            new Date(right.created_at).getTime() - new Date(left.created_at).getTime(),
        ),
      )
      setFilter('all')
      setNotice(`${file.name} is now in your library.`)
      setIsOnline(true)
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'The image could not be uploaded.')
    } finally {
      setIsUploading(false)
    }
  }

  async function handleDelete(image: ImageRecord) {
    try {
      await deleteImage(image.id)
      setImages((current) => current.filter((item) => item.id !== image.id))
      setSelectedImage(null)
      setNotice(`${image.filename} was deleted.`)
      setError('')
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'The image could not be deleted.')
    }
  }

  return (
    <div className="min-h-screen bg-[#11110f] text-[#f6f4ed]">
      <AppSidebar
        activeFilter={filter}
        imageCount={images.length}
        onFilterChange={setFilter}
      />
      <div className="min-h-screen lg:pl-[260px]">
        <Topbar
          imageCount={images.length}
          isOnline={isOnline}
          onSearch={setSearch}
          search={search}
        />

        <main className="mx-auto max-w-[1440px] px-5 pb-16 pt-9 sm:px-8 lg:px-12">
          <section className="mb-9 flex flex-col justify-between gap-6 sm:flex-row sm:items-end">
            <div>
              <div className="mb-3 flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.2em] text-[#c1bdad]">
                <span className="h-1.5 w-1.5 rounded-full bg-[#f4cc45]" />
                Your creative space
              </div>
              <h1 className="text-3xl font-semibold tracking-[-0.045em] sm:text-[40px]">
                {filter === 'recent' ? 'Recently added' : 'Your library'}
                <span className="ml-3 align-middle text-sm font-medium tracking-normal text-[#79786f]">
                  {images.length.toString().padStart(2, '0')}
                </span>
              </h1>
              <p className="mt-2 text-sm text-[#99978d]">
                A little space for the images you want to keep.
              </p>
            </div>
            <div className="flex gap-3">
              <StatCard label="Images saved" value={images.length.toLocaleString()} />
              <StatCard label="Space used" value={formatBytes(totalSize)} />
            </div>
          </section>

          <UploadDropzone disabled={isUploading} onUpload={handleUpload} />

          {(error || notice) && (
            <div
              className={`mt-5 flex items-start gap-3 rounded-xl border px-4 py-3 text-sm ${
                error
                  ? 'border-red-400/20 bg-red-400/[0.07] text-red-200'
                  : 'border-[#f4cc45]/20 bg-[#f4cc45]/[0.06] text-[#f5df8d]'
              }`}
              role={error ? 'alert' : 'status'}
            >
              {error && <AlertCircle aria-hidden="true" className="mt-0.5 h-4 w-4 shrink-0" />}
              <span>{error || notice}</span>
              <button
                className="ml-auto text-xs text-current/70 hover:text-current"
                onClick={() => {
                  setError('')
                  setNotice('')
                }}
                type="button"
              >
                Dismiss
              </button>
            </div>
          )}

          <section className="mt-11">
            <div className="mb-5 flex items-end justify-between">
              <div>
                <h2 className="text-lg font-semibold tracking-tight">
                  {search ? 'Search results' : filter === 'recent' ? 'Latest additions' : 'All images'}
                </h2>
                <p className="mt-1 text-xs text-[#85837a]">
                  {search
                    ? `${visibleImages.length} ${visibleImages.length === 1 ? 'match' : 'matches'}`
                    : 'Your images, all together.'}
                </p>
              </div>
              <div className="hidden items-center gap-2 text-xs text-[#85837a] sm:flex">
                <ImagePlus aria-hidden="true" className="h-4 w-4 text-[#f4cc45]" />
                {formatBytes(totalSize)} stored
              </div>
            </div>

            {isLoading ? (
              <div className="flex min-h-56 items-center justify-center gap-3 text-sm text-[#aaa79b]">
                <LoaderCircle aria-hidden="true" className="h-5 w-5 animate-spin text-[#f4cc45]" />
                Loading your library…
              </div>
            ) : error && images.length === 0 ? (
              <div className="flex min-h-56 flex-col items-center justify-center rounded-2xl border border-white/[0.07] bg-white/[0.015] px-6 text-center">
                <AlertCircle aria-hidden="true" className="mb-3 h-6 w-6 text-[#f4cc45]" />
                <p className="font-medium">Your library isn’t available right now.</p>
                <button
                  className="mt-4 rounded-lg border border-white/10 px-4 py-2 text-sm text-[#d7d4c9] transition hover:border-[#f4cc45]/50"
                  onClick={() => void refreshImages()}
                  type="button"
                >
                  Try again
                </button>
              </div>
            ) : (
              <ImageGallery
                images={visibleImages}
                emptyTitle={search ? 'No images found' : 'Nothing here just yet'}
                emptyMessage={search ? 'No images match your search.' : 'Add your first image and it will find a home here.'}
                onDelete={(image) => void handleDelete(image)}
                onPreview={setSelectedImage}
              />
            )}
          </section>
        </main>
      </div>

      {selectedImage && (
        <ImagePreview
          image={selectedImage}
          onClose={() => setSelectedImage(null)}
          onDelete={() => void handleDelete(selectedImage)}
        />
      )}
    </div>
  )
}

function StatCard({ label, value }: { label: string; value: string }) {
  return (
    <div className="min-w-[112px] rounded-xl border border-white/[0.07] bg-[#191916] px-4 py-3">
      <p className="text-[10px] font-medium uppercase tracking-[0.13em] text-[#85837a]">{label}</p>
      <p className="mt-1 text-lg font-semibold tracking-tight text-[#f4f1e8]">{value}</p>
    </div>
  )
}

function formatBytes(bytes: number) {
  if (bytes === 0) return '0 B'
  const units = ['B', 'KB', 'MB', 'GB']
  const index = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), units.length - 1)
  return `${(bytes / 1024 ** index).toFixed(index === 0 ? 0 : 1)} ${units[index]}`
}

export default App
