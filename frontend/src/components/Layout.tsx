import { Link, Outlet, useLocation } from 'react-router-dom'
import { AnimatePresence, motion } from 'framer-motion'
import { Home, Map, Search, Info } from 'lucide-react'
import ThemeToggle from './ThemeToggle'

const links = [
  { to: '/', label: 'Home', icon: Home },
  { to: '/estimate', label: 'Estimate', icon: Search },
  { to: '/explore', label: 'Explore', icon: Map },
  { to: '/about', label: 'About', icon: Info },
]

export default function Layout() {
  const location = useLocation()
  return <div className="relative min-h-screen">
    <header className="glass sticky top-0 z-30 border-b border-slate-900/5 dark:border-white/10">
      <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3">
        <Link to="/" className="group flex items-center gap-3">
          <span className="icon-tile h-10 w-10 rounded-xl transition-transform duration-300 group-hover:-rotate-6 group-hover:scale-105"><Home size={19} /></span>
          <span className="leading-tight"><span className="block text-lg font-extrabold tracking-tight">NestValue</span><span className="block text-[11px] font-semibold uppercase tracking-[.18em] text-amber-700 dark:text-amber-300">Bengaluru price guide</span></span>
        </Link>
        <nav className="hidden items-center gap-1 rounded-2xl border border-slate-900/5 bg-white/50 p-1 dark:border-white/10 dark:bg-slate-900/50 md:flex">
          {links.map(({ to, label, icon: Icon }) => <Link key={to} to={to} className={`relative flex items-center gap-2 rounded-xl px-3.5 py-2 text-sm font-semibold transition ${location.pathname === to ? 'bg-gradient-to-r from-amber-500/15 to-teal-500/15 text-amber-800 dark:text-amber-200' : 'opacity-75 hover:opacity-100'}`}><Icon size={15} />{label}</Link>)}
        </nav>
        <ThemeToggle />
      </div>
      <nav className="flex gap-1 overflow-x-auto px-3 pb-2 md:hidden">{links.map(({ to, label, icon: Icon }) => <Link key={to} to={to} className={`flex shrink-0 items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold ${location.pathname === to ? 'bg-amber-500/15 text-amber-800 dark:text-amber-200' : 'opacity-75'}`}><Icon size={13} />{label}</Link>)}</nav>
    </header>
    <AnimatePresence mode="wait"><motion.main key={location.pathname} initial={{ opacity: 0, y: 14, filter: 'blur(4px)' }} animate={{ opacity: 1, y: 0, filter: 'blur(0px)' }} exit={{ opacity: 0, y: -10, filter: 'blur(4px)' }} transition={{ duration: .28, ease: 'easeOut' }} className="relative mx-auto max-w-6xl px-4 py-8"><Outlet /></motion.main></AnimatePresence>
    <footer className="relative mt-14 border-t border-slate-900/5 py-8 text-center text-sm opacity-75 dark:border-white/10"><SkylineHint />Indicative estimate, not a formal valuation.</footer>
  </div>
}

function SkylineHint() { return null }
