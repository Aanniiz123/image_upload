import { Images, LayoutGrid, Clock3, HardDrive, Aperture } from 'lucide-react'
import type { LibraryFilter } from '../types/image'

type AppSidebarProps = {
  activeFilter: LibraryFilter
  imageCount: number
  onFilterChange: (filter: LibraryFilter) => void
}

export function AppSidebar({ activeFilter, imageCount, onFilterChange }: AppSidebarProps) {
  return (
    <aside className="fixed inset-y-0 left-0 z-20 hidden w-[260px] flex-col border-r border-white/[0.07] bg-[#151513] px-5 py-6 lg:flex">
      <a aria-label="Frame home" className="flex items-center gap-3 px-2" href="/">
        <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#f4cc45] text-[#17160f]">
          <Aperture aria-hidden="true" className="h-[19px] w-[19px]" strokeWidth={2.5} />
        </span>
        <span className="text-lg font-semibold tracking-[-0.04em]">frame<span className="text-[#f4cc45]">.</span></span>
      </a>
      <p className="mb-3 mt-12 px-3 text-[10px] font-semibold uppercase tracking-[0.18em] text-[#737168]">
        Workspace
      </p>
      <nav aria-label="Library views" className="space-y-1">
        <SidebarItem
          active={activeFilter === 'all'}
          icon={<LayoutGrid aria-hidden="true" className="h-[17px] w-[17px]" />}
          label="All images"
          onClick={() => onFilterChange('all')}
          count={imageCount}
        />
        <SidebarItem
          active={activeFilter === 'recent'}
          icon={<Clock3 aria-hidden="true" className="h-[17px] w-[17px]" />}
          label="Recently added"
          onClick={() => onFilterChange('recent')}
        />
      </nav>

      <div className="mt-auto rounded-2xl border border-white/[0.07] bg-[#1b1b18] p-4">
        <div className="mb-3 flex items-center justify-between">
          <span className="flex items-center gap-2 text-xs font-medium text-[#cfccc1]">
            <HardDrive aria-hidden="true" className="h-4 w-4 text-[#f4cc45]" />
            Local library
          </span>
          <span className="h-1.5 w-1.5 rounded-full bg-[#89bd82]" />
        </div>
        <p className="text-[11px] leading-relaxed text-[#85837a]">
          Your images are stored securely with your image service.
        </p>
      </div>
      <div className="mt-5 flex items-center gap-2 px-2 text-[11px] text-[#77766d]">
        <Images aria-hidden="true" className="h-3.5 w-3.5" />
        <span>Made for the moments worth keeping</span>
      </div>
    </aside>
  )
}

function SidebarItem({
  active,
  icon,
  label,
  count,
  onClick,
}: {
  active: boolean
  icon: React.ReactNode
  label: string
  count?: number
  onClick: () => void
}) {
  return (
    <button
      aria-current={active ? 'page' : undefined}
      className={`flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-[13px] transition ${
        active
          ? 'bg-[#f4cc45]/[0.1] font-medium text-[#f4d96f]'
          : 'text-[#aaa79b] hover:bg-white/[0.04] hover:text-[#f1eee5]'
      }`}
      onClick={onClick}
      type="button"
    >
      {icon}
      <span className="flex-1">{label}</span>
      {count !== undefined && (
        <span className={`text-[11px] ${active ? 'text-[#d4bd62]' : 'text-[#77766d]'}`}>{count}</span>
      )}
    </button>
  )
}
