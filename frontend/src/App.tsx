import { BrowserRouter, Route, Routes } from 'react-router-dom'
import Navbar from './components/Navbar'
import Home from './pages/Home'
import Internships from './pages/Internships'
import HackathonDetail from './pages/HackathonDetail'
import Admin from './pages/Admin'
import Hod from './pages/Hod'
import { Empty } from './components/States'

export default function App() {
  return (
    <BrowserRouter>
      <div className="bg-blobs" aria-hidden="true">
        <div className="blob blob-1" />
        <div className="blob blob-2" />
        <div className="blob blob-3" />
      </div>
      <Navbar />
      <main className="mx-auto max-w-7xl px-4 pb-20 pt-6 sm:px-6 fade-up">
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/internships" element={<Internships />} />
          <Route path="/hackathon/:id" element={<HackathonDetail />} />
          <Route path="/admin" element={<Admin />} />
          <Route path="/hod" element={<Hod />} />
          <Route path="*" element={<Empty title="Page not found" />} />
        </Routes>
      </main>
      <footer className="border-t-2 border-ink bg-paper py-8">
        <div className="mx-auto flex max-w-7xl px-4 sm:px-6 flex-col gap-2 text-xs text-ink-3 sm:flex-row sm:items-baseline sm:justify-between">
          <span><span className="font-display text-base font-semibold text-ink">Hack<span className="italic text-accent">Drishti</span></span> · Live data from Devpost, DoraHacks, Unstop, HackerEarth, MLH & Devfolio · Refreshed every 6 hours</span>
          <span className="font-mono">Built by Shivam Singh Chauhan</span>
        </div>
      </footer>
    </BrowserRouter>
  )
}
