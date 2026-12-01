import { useEffect, useState } from 'react'
import { Moon, Sun } from 'lucide-react'

export default function ThemeToggle() {
  const [dark, setDark] = useState(() => localStorage.getItem('theme') === 'dark')
  useEffect(() => { document.documentElement.classList.toggle('dark', dark); localStorage.setItem('theme', dark ? 'dark' : 'light') }, [dark])
  return <button aria-label="Toggle theme" onClick={() => setDark(!dark)} className="rounded-full border p-2">{dark ? <Sun size={18} /> : <Moon size={18} />}</button>
}
