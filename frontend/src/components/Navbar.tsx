import { NavLink } from 'react-router-dom'
import { Radar } from 'lucide-react'

const link = ({ isActive }: { isActive: boolean }) =>
  `rounded-full px-2.5 py-1.5 text-xs font-semibold transition sm:px-4 sm:text-sm ${isActive ? 'bg-gradient-to-r from-violet-600/80 to-fuchsia-600/80 text-white shadow-lg shadow-violet-600/25' : 'text-slate-400 hover:bg-white/5 hover:text-white'}`

export default function Navbar() {
  return (
    <header className="sticky top-0 z-30 border-b border-white/5 bg-[#0b0716]/70 backdrop-blur-xl">
      <div className="mx-auto flex h-16 max-w-7xl items-center gap-3 px-4 sm:px-6">
        <NavLink to="/" className="flex shrink-0 items-center gap-2">
          <span className="grid size-8 place-items-center sm:size-9 rounded-xl bg-gradient-to-br from-violet-600 via-fuchsia-500 to-pink-500 shadow-lg shadow-fuchsia-500/40">
            <Radar className="size-5 text-white" />
          </span>
          <span className="font-display text-base font-extrabold sm:text-lg tracking-tight">Hack<span className="text-gradient">Drishti</span></span>
        </NavLink>
        <nav className="ml-auto flex items-center gap-0.5 rounded-full border border-white/10 bg-white/[0.03] p-1">
          <NavLink to="/" end className={link}>Hackathons</NavLink>
          <NavLink to="/admin" className={link}>Admin</NavLink>
          <NavLink to="/hod" className={link}>HOD</NavLink>
        </nav>
      </div>
    </header>
  )
}
