import { BrowserRouter, Route, Routes } from 'react-router-dom'
import Navbar from './components/Navbar'
import Home from './pages/Home'
import HackathonDetail from './pages/HackathonDetail'
import Admin from './pages/Admin'
import Hod from './pages/Hod'
import { Empty } from './components/States'

export default function App() {
  return (
    <BrowserRouter>
      <Navbar />
      <main className="mx-auto max-w-7xl px-4 pb-20 pt-6 sm:px-6">
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/hackathon/:id" element={<HackathonDetail />} />
          <Route path="/admin" element={<Admin />} />
          <Route path="/hod" element={<Hod />} />
          <Route path="*" element={<Empty title="Page not found" />} />
        </Routes>
      </main>
      <footer className="border-t border-white/5 py-6 text-center text-xs text-slate-500">
        HackDrishti · Live data from Devpost, DoraHacks, Unstop, HackerEarth, MLH & Devfolio · Refreshed every 6 hours
      </footer>
    </BrowserRouter>
  )
}
