import { NavLink } from 'react-router-dom'
import { Briefcase, Trophy } from 'lucide-react'

const cls = ({ isActive }: { isActive: boolean }) =>
  `-mb-[2px] inline-flex flex-1 items-center justify-center gap-2 rounded-t-md border-2 px-5 py-2.5 font-display text-lg font-semibold transition sm:flex-none ${isActive ? 'border-ink border-b-paper bg-paper text-ink' : 'border-transparent text-ink-3 hover:text-ink'}`

export default function HomeTabs() {
  return (
    <nav aria-label="Browse" className="flex gap-1 border-b-2 border-ink">
      <NavLink to="/" end className={cls}><Trophy className="size-4" /> Hackathons</NavLink>
      <NavLink to="/internships" className={cls}><Briefcase className="size-4" /> Internships</NavLink>
    </nav>
  )
}
