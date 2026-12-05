import { NavLink } from 'react-router-dom'
import { Radar } from 'lucide-react'

const link = ({ isActive }: { isActive: boolean }) =>
  `rounded-lg px-3 py-2 text-sm font-medium transition ${isActive ? 'bg-white/10 text-white' : 'text-slate-400 hover:text-white'}`

export default function Navbar() {
  return (
    <header className="sticky top-0 z-30 border-b border-white/5 bg-slate-950/70 backdrop-blur-xl">
      <div className="mx-auto flex h-16 max-w-7xl items-center gap-6 px-4 sm:px-6">
        <NavLink to="/" className="flex items-center gap-2">
          <span className="grid size-9 place-items-center rounded-xl bg-gradient-to-br from-indigo-500 to-fuchsia-500 shadow-lg shadow-indigo-500/30">
            <Radar className="size-5 text-white" />
          </span>
          <span className="text-lg font-black tracking-tight">Hack<span className="text-indigo-400">Drishti</span></span>
        </NavLink>
        <nav className="ml-auto flex items-center gap-1">
          <NavLink to="/" end className={link}>Hackathons</NavLink>
          <NavLink to="/admin" className={link}>Admin</NavLink>
          <NavLink to="/hod" className={link}>HOD</NavLink>
        </nav>
      </div>
    </header>
  )
}
