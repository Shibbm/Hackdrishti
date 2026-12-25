import { NavLink } from 'react-router-dom'
import { Radar } from 'lucide-react'

const link = ({ isActive }: { isActive: boolean }) =>
  `relative px-2 py-1.5 text-xs font-medium transition sm:px-3 sm:text-sm ${isActive ? 'text-ink after:absolute after:inset-x-2 after:-bottom-[13px] after:h-[3px] after:bg-accent sm:after:inset-x-3' : 'text-ink-3 hover:text-ink'}`

export default function Navbar() {
  return (
    <header className="sticky top-0 z-30 border-b-2 border-ink bg-paper/95">
      <div className="mx-auto flex h-14 max-w-7xl items-center gap-3 px-4 sm:h-16 sm:px-6">
        <NavLink to="/" className="flex shrink-0 items-center gap-2.5">
          <span className="grid size-8 place-items-center rounded-[6px] bg-ink sm:size-9">
            <Radar className="size-[18px] text-paper" strokeWidth={2.25} />
          </span>
          <span className="font-display text-lg font-semibold leading-none sm:text-xl">Hack<span className="italic text-accent">Drishti</span></span>
        </NavLink>
        <nav className="ml-auto flex items-center gap-0.5 sm:gap-1">
          <NavLink to="/" end className={link}>Hackathons</NavLink>
          <span className="hidden sm:block"><NavLink to="/internships" className={link}>Internships</NavLink></span>
          <NavLink to="/admin" className={link}>Admin</NavLink>
          <NavLink to="/hod" className={link}>HOD</NavLink>
        </nav>
      </div>
    </header>
  )
}
