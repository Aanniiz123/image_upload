import { Search, Wifi, WifiOff } from 'lucide-react'

type TopbarProps = {
  imageCount: number
  isOnline: boolean | null
  search: string
  onSearch: (value: string) => void
}

export function Topbar({ imageCount, isOnline, search, onSearch }: TopbarProps) {
  return (
    <header className="sticky top-0 z-10 flex h-[70px] items-center justify-between gap-4 border-b border-white/[0.07] bg-[#11110f]/90 px-5 backdrop-blur-xl sm:px-8 lg:px-12">
      <div className="flex items-center gap-2 text-xs text-[#85837a] lg:hidden">
        <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-[#f4cc45] text-[#17160f]">
          <span className="text-sm font-black">f</span>
        </span>
        <span className="font-semibold text-[#f6f4ed]">frame.</span>
      </div>
      <div className="relative ml-auto w-full max-w-[360px] lg:ml-0">
        <Search aria-hidden="true" className="absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-[#77766d]" />
        <input
          aria-label="Search images"
          className="h-10 w-full rounded-xl border border-white/[0.08] bg-[#191916] pl-10 pr-4 text-sm text-[#f6f4ed] outline-none transition placeholder:text-[#77766d] focus:border-[#f4cc45]/50 focus:ring-2 focus:ring-[#f4cc45]/10"
          onChange={(event) => onSearch(event.target.value)}
          placeholder="Find an image..."
          type="search"
          value={search}
        />
        <kbd className="pointer-events-none absolute right-3 top-1/2 hidden -translate-y-1/2 rounded border border-white/10 px-1.5 py-0.5 text-[10px] text-[#77766d] sm:block">
          {imageCount} files
        </kbd>
      </div>
      <div
        aria-label={isOnline === null ? 'Checking image service' : isOnline ? 'Image service online' : 'Image service offline'}
        className={`hidden shrink-0 items-center gap-2 rounded-full border px-3 py-1.5 text-[11px] sm:flex ${
          isOnline
            ? 'border-[#89bd82]/20 bg-[#89bd82]/[0.07] text-[#a4cf9b]'
            : isOnline === false
              ? 'border-red-300/15 bg-red-300/[0.05] text-red-200'
              : 'border-white/10 text-[#85837a]'
        }`}
      >
        {isOnline ? <Wifi aria-hidden="true" className="h-3.5 w-3.5" /> : <WifiOff aria-hidden="true" className="h-3.5 w-3.5" />}
        {isOnline === null ? 'Connecting' : isOnline ? 'Service online' : 'Service offline'}
      </div>
    </header>
  )
}
