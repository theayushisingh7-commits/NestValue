import { useEffect, useRef, useState, type FormEvent } from 'react'
import { useMap } from 'react-leaflet'
import { Loader2, MapPin, Search } from 'lucide-react'
import { api } from '../lib/api'

type Place = { display_name: string; lat: number; lon: number }

export default function MapSearch({ onPick }: { onPick: (lat: number, lon: number) => void }) {
  const map = useMap()
  const [q, setQ] = useState('')
  const [results, setResults] = useState<Place[]>([])
  const [open, setOpen] = useState(false)
  const [busy, setBusy] = useState(false)
  const [searching, setSearching] = useState(false)
  const [error, setError] = useState('')
  const boxRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const query = q.trim()
    if (query.length < 3) return
    const timer = setTimeout(async () => {
      try {
        const data = await api<{ results: Place[] }>(`/api/v1/geocode?q=${encodeURIComponent(query)}`)
        setResults(data.results || [])
        setOpen(true)
        setError('')
      } catch { setResults([]); setOpen(false); setError('Search failed. Check the backend and try again.') } finally { setSearching(false) }
    }, 350)
    return () => clearTimeout(timer)
  }, [q])

  useEffect(() => {
    function onDocClick(event: MouseEvent) {
      if (boxRef.current && !boxRef.current.contains(event.target as Node)) setOpen(false)
    }
    document.addEventListener('mousedown', onDocClick)
    return () => document.removeEventListener('mousedown', onDocClick)
  }, [])

  function pick(place: Place) {
    map.flyTo([place.lat, place.lon], 16, { duration: 1.1 })
    onPick(place.lat, place.lon)
    setQ('')
    setResults([])
    setOpen(false)
    setError('')
  }

  function onQueryChange(value: string) {
    setQ(value)
    if (value.trim().length < 3) { setResults([]); setOpen(false); setSearching(false); setError('') }
    else setSearching(true)
  }

  async function submit(event: FormEvent) {
    event.preventDefault()
    const query = q.trim()
    if (query.length < 3) return
    setBusy(true); setError('')
    try {
      const data = await api<{ results: Place[] }>(`/api/v1/geocode?q=${encodeURIComponent(query)}`)
      const first = data.results?.[0]
      if (!first) { setError('No Bengaluru match found. Try a landmark or locality.'); setOpen(true); return }
      pick(first)
    } catch { setError('Search failed. Check the backend and try again.') } finally { setBusy(false) }
  }

  return <div ref={boxRef} className="absolute left-3 right-3 top-3 z-[1100] sm:right-auto sm:w-96">
    <form onSubmit={submit} className="glass flex items-center gap-2 rounded-2xl border border-slate-900/10 p-1.5 shadow-xl dark:border-white/10">
      <MapPin size={16} className="ml-2 shrink-0 text-amber-600" />
      <input value={q} onChange={e => onQueryChange(e.target.value)} onFocus={() => { if (results.length) setOpen(true) }} placeholder="Search address, landmark or locality" autoComplete="off" className="w-full bg-transparent px-1 py-1.5 text-sm outline-none" style={{ color: 'inherit' }} />
      {searching && <Loader2 size={15} className="shrink-0 animate-spin text-slate-400" />}
      <button type="submit" disabled={busy || searching} className="btn-primary !rounded-xl !px-3 !py-2 text-xs">{busy ? <Loader2 size={15} className="animate-spin" /> : <Search size={15} />} Go</button>
    </form>
    {open && <div className="dropdown-scroll glass absolute left-0 right-0 top-full mt-2 max-h-72 overflow-auto rounded-2xl border border-slate-900/10 p-1.5 shadow-2xl dark:border-white/10">
      {results.length === 0 && !searching && <div className="px-3 py-2 text-sm opacity-70">No matches yet — keep typing.</div>}
      {results.map((place, i) => <button key={`${place.lat}-${place.lon}-${i}`} type="button" onMouseDown={e => e.preventDefault()} onClick={() => pick(place)} className="flex w-full items-start gap-2 rounded-xl px-3 py-2 text-left text-sm transition hover:bg-amber-500/10">
        <MapPin size={14} className="mt-0.5 shrink-0 text-teal-600" /><span className="line-clamp-2">{place.display_name}</span>
      </button>)}
    </div>}
    {error && <div className="mt-2 rounded-xl bg-red-500/90 px-3 py-2 text-xs font-semibold text-white shadow-lg">{error}</div>}
  </div>
}
