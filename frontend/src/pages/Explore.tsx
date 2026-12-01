import { useMemo, useState, type ReactNode } from 'react'
import { useQuery } from '@tanstack/react-query'
import { MapContainer, Marker, TileLayer, useMapEvents } from 'react-leaflet'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { motion } from 'framer-motion'
import { ArrowLeftRight, Building2, Check, Crosshair, GraduationCap, HeartPulse, MapPin, MousePointerClick, RotateCcw, TrainFront } from 'lucide-react'
import { api } from '../lib/api'
import MapSearch from '../components/MapSearch'

type Locality = { locality: string; lat: number; lon: number; listing_count?: number }
type Stats = { locality: string; avg_price_per_sqft: number; median_price: number; listing_count: number }
type Amenity = Record<string, number | boolean>
type Label = 'A' | 'B'
type Pin = { lat: number; lon: number; label: Label }
type Detail = { nearest?: Locality; stats?: Stats; amenities?: Amenity }

const BOUNDS = { minLat: 12.75, maxLat: 13.15, minLon: 77.35, maxLon: 77.85 }
const clampPoint = (lat: number, lon: number) => ({ lat: Math.min(Math.max(lat, BOUNDS.minLat), BOUNDS.maxLat), lon: Math.min(Math.max(lon, BOUNDS.minLon), BOUNDS.maxLon) })

const localityIcon = L.divIcon({ className: 'locality-pin', html: '<div style="width:9px;height:9px;border-radius:50%;background:#0f766e;border:2px solid white;box-shadow:0 1px 5px rgba(0,0,0,.35)"></div>', iconSize: [9, 9], iconAnchor: [4, 4] })
const pinIcon = (label: string, color: string) => L.divIcon({ className: 'compare-pin', html: `<div style="position:relative;width:26px;height:26px"><span style="position:absolute;inset:0;border-radius:50%;background:${color};opacity:.35;animation:pulse-ring 1.8s ease-out infinite"></span><span style="position:absolute;inset:5px;border-radius:50%;background:${color};border:3px solid white;box-shadow:0 6px 14px rgba(0,0,0,.35);display:grid;place-items:center;color:white;font:800 11px Inter">${label}</span></div>`, iconSize: [26, 26], iconAnchor: [13, 13] })

function haversineKm(lat1: number, lon1: number, lat2: number, lon2: number) {
  const rad = Math.PI / 180
  const dLat = (lat2 - lat1) * rad, dLon = (lon2 - lon1) * rad
  const a = Math.sin(dLat / 2) ** 2 + Math.cos(lat1 * rad) * Math.cos(lat2 * rad) * Math.sin(dLon / 2) ** 2
  return 6371 * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a))
}

function nearestLocality(lat: number, lon: number, options: Locality[]) {
  return options.reduce<Locality | null>((best, item) => (!best || haversineKm(lat, lon, item.lat, item.lon) < haversineKm(lat, lon, best.lat, best.lon) ? item : best), null)
}

function ClickLayer({ onPick, enabled }: { onPick: (lat: number, lon: number) => void; enabled: boolean }) {
  useMapEvents({ click: (event: { latlng: { lat: number; lng: number } }) => { if (enabled) onPick(event.latlng.lat, event.latlng.lng) } })
  return null
}

function MarkerPin({ pin, onDrag }: { pin: Pin; onDrag: (lat: number, lon: number) => void }) {
  const color = pin.label === 'A' ? '#2563eb' : '#f97316'
  return <Marker position={[pin.lat, pin.lon]} icon={pinIcon(pin.label, color)} draggable bubblingMouseEvents={false} eventHandlers={{ dragend: (event: { target: { getLatLng: () => { lat: number; lng: number } } }) => { const p = event.target.getLatLng(); onDrag(p.lat, p.lng) } }} />
}

function usePinDetail(pin: Pin | undefined, localities: Locality[], statsMap: Map<string, Stats>) {
  const nearest = useMemo(() => (pin ? nearestLocality(pin.lat, pin.lon, localities) || undefined : undefined), [pin, localities])
  const stats = nearest ? statsMap.get(nearest.locality) : undefined
  const { data: amenities } = useQuery({ queryKey: ['explore-amenities', pin?.lat, pin?.lon], queryFn: () => api<Amenity>(`/api/v1/amenities?lat=${pin?.lat}&lon=${pin?.lon}`), enabled: Boolean(pin), staleTime: 600000 })
  return { nearest, stats, amenities }
}

const rows: { key: string; label: string; icon: any; suffix?: string }[] = [
  { key: 'nearest_metro_km', label: 'Metro', icon: TrainFront, suffix: 'km' },
  { key: 'nearest_railway_km', label: 'Rail', icon: TrainFront, suffix: 'km' },
  { key: 'nearest_bus_stop_km', label: 'Bus stop', icon: TrainFront, suffix: 'km' },
  { key: 'nearest_hospital_km', label: 'Hospital', icon: HeartPulse, suffix: 'km' },
  { key: 'nearest_school_km', label: 'School', icon: GraduationCap, suffix: 'km' },
  { key: 'nearest_tech_hub_km', label: 'Tech hub', icon: Building2, suffix: 'km' },
  { key: 'schools_within_1km', label: 'Schools ≤1km', icon: GraduationCap },
  { key: 'hospitals_within_3km', label: 'Hospitals ≤3km', icon: HeartPulse },
]

function Metric({ label, value, icon }: { label: string; value: string; icon?: ReactNode }) {
  return <div className="rounded-xl border border-slate-900/5 bg-white/60 px-3 py-2.5 dark:border-white/10 dark:bg-slate-900/50"><div className="flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wide opacity-55">{icon}{label}</div><div className="mt-1 font-extrabold">{value}</div></div>
}

function DetailColumn({ title, pin, candidate, active, detail, accent, onConfirm, onEdit }: { title: Label; pin?: Pin; candidate?: { lat: number; lon: number } | null; active: boolean; detail?: Detail; accent: string; onConfirm: () => void; onEdit: () => void }) {
  const ready = Boolean(pin && detail)
  const waiting = !pin && !active
  return <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: ready ? 1 : active ? 0.95 : 0.6, y: 0 }} className="card overflow-hidden transition" style={active ? { boxShadow: `0 0 0 2px ${accent}66, 0 18px 50px rgba(28,36,52,.12)` } : undefined}>
    <div className="flex items-center justify-between border-b border-slate-900/5 p-5 dark:border-white/10">
      <div className="flex items-center gap-3"><span className="grid h-10 w-10 place-items-center rounded-xl text-white" style={{ background: accent }}>{title}</span><div><h3 className="font-black">{pin ? detail?.nearest?.locality || 'Nearest locality' : 'Point ' + title}</h3><p className="text-xs opacity-60">{pin ? `${pin.lat.toFixed(5)}, ${pin.lon.toFixed(5)}` : active ? (candidate ? `${candidate.lat.toFixed(5)}, ${candidate.lon.toFixed(5)}` : 'Click the map to place a candidate') : 'Waiting for the previous point'}</p></div></div>
      {pin && <button className="btn-ghost !px-3 !py-1.5 text-xs" onClick={onEdit}>Change</button>}
      {detail?.amenities?.approximate && pin ? <span className="chip bg-amber-500/15 text-amber-800 dark:text-amber-200">Approx POI</span> : null}
    </div>
    {pin ? <div className="grid gap-3 p-5 text-sm sm:grid-cols-2">
      <Metric label="Avg ₹/sq ft" value={detail?.stats?.avg_price_per_sqft ? `₹${Math.round(detail.stats.avg_price_per_sqft).toLocaleString('en-IN')}` : '—'} />
      <Metric label="Median price" value={detail?.stats?.median_price ? `₹${Math.round(detail.stats.median_price).toLocaleString('en-IN')} L` : '—'} />
      <Metric label="Listings" value={detail?.stats?.listing_count?.toLocaleString('en-IN') || detail?.nearest?.listing_count?.toLocaleString('en-IN') || '—'} />
      {rows.map(row => <Metric key={row.label} label={row.label} value={detail?.amenities?.[row.key] != null ? `${detail.amenities[row.key]}${row.suffix ? ' ' + row.suffix : ''}` : '—'} icon={<row.icon size={14} />} />)}
    </div> : <div className="flex min-h-[220px] flex-col items-center justify-center gap-3 p-6 text-center">
      {waiting ? <><Crosshair size={22} className="opacity-30" /><p className="text-sm font-semibold opacity-60">Locked until Point A is confirmed.</p></> : active && !candidate ? <><MousePointerClick size={22} className="text-teal-600" /><p className="text-sm font-semibold opacity-70">Click the map, search an address, or tap a locality dot to drop <b>Point {title}</b>, then confirm it.</p></> : active && candidate ? <><Check size={22} className="text-teal-600" /><p className="text-sm font-semibold opacity-70">Candidate placed. Confirm it to load the values for <b>Point {title}</b>.</p><button className="btn-primary mt-1" onClick={onConfirm}><Check size={16} /> Confirm Point {title}</button></> : null}
    </div>}
  </motion.div>
}

export default function Explore() {
  const [pins, setPins] = useState<{ A?: Pin; B?: Pin }>({})
  const [candidate, setCandidate] = useState<{ lat: number; lon: number } | null>(null)
  const { data: localities = [] } = useQuery({ queryKey: ['localities'], queryFn: () => api<Locality[]>('/api/v1/localities'), staleTime: 300000 })
  const { data: stats = [] } = useQuery({ queryKey: ['locality-stats'], queryFn: () => api<Stats[]>('/api/v1/locality-stats'), staleTime: 300000 })
  const statsMap = useMemo(() => new Map(stats.map(s => [s.locality, s])), [stats])
  const stage: Label | 'done' = pins.A ? (pins.B ? 'done' : 'B') : 'A'
  const pinA = pins.A
  const pinB = pins.B
  const detailA = usePinDetail(pinA, localities, statsMap)
  const detailB = usePinDetail(pinB, localities, statsMap)

  function placeCandidate(lat: number, lon: number) {
    if (stage === 'done') return
    const point = clampPoint(lat, lon)
    setCandidate(point)
  }
  function confirm(label: Label) {
    if (!candidate || stage !== label) return
    setPins(prev => ({ ...prev, [label]: { lat: candidate.lat, lon: candidate.lon, label } }))
    setCandidate(null)
  }
  function edit(label: Label) {
    setPins(prev => {
      const next = { ...prev }
      delete next[label]
      return next
    })
    setCandidate(null)
  }
  function swap() {
    if (!pinA || !pinB) return
    setPins({ A: { lat: pinB.lat, lon: pinB.lon, label: 'A' }, B: { lat: pinA.lat, lon: pinA.lon, label: 'B' } })
    setCandidate(null)
  }
  function dragConfirmed(label: Label, lat: number, lon: number) { const point = clampPoint(lat, lon); setPins(prev => ({ ...prev, [label]: prev[label] ? { ...prev[label]!, ...point } : prev[label] })) }
  function dragCandidate(lat: number, lon: number) { setCandidate(clampPoint(lat, lon)) }
  const sorted = useMemo(() => [...localities].map(x => ({ ...x, stats: statsMap.get(x.locality) })).sort((a, b) => (b.stats?.avg_price_per_sqft || 0) - (a.stats?.avg_price_per_sqft || 0)), [localities, statsMap])

  return <div className="space-y-7">
    <div className="flex flex-wrap items-end justify-between gap-4"><div><p className="text-xs font-bold uppercase tracking-[.18em] text-teal-700 dark:text-teal-300">Live locality intelligence</p><h1 className="mt-1 text-3xl font-black tracking-tight md:text-4xl">Compare two places on the map</h1><p className="mt-2 max-w-2xl text-slate-600 dark:text-slate-300">Place <b className="text-blue-600">Point A</b>, confirm it, then place <b className="text-orange-500">Point B</b>. The cards update with real nearest-POI distances.</p></div><div className="flex gap-2">{pinA && pinB && <button className="btn-ghost !px-3 !py-2 text-xs" onClick={swap}><ArrowLeftRight size={14} /> Swap</button>}<button className="btn-ghost !px-3 !py-2 text-xs" onClick={() => { setPins({}); setCandidate(null) }}><RotateCcw size={14} /> Reset</button></div></div>

    <div className="card overflow-hidden p-2"><div className="relative h-[430px] md:h-[520px]"><MapContainer center={[12.9716, 77.5946]} zoom={11} maxBounds={[[12.75, 77.35], [13.15, 77.85]]} maxBoundsViscosity={1.0} className="h-full w-full rounded-2xl">
      <TileLayer attribution='&copy; OpenStreetMap contributors' url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
      <ClickLayer onPick={placeCandidate} enabled={stage !== 'done'} />
      {stage !== 'done' && <MapSearch onPick={placeCandidate} />}
      {sorted.map(x => <Marker key={x.locality} position={[x.lat, x.lon]} icon={localityIcon} bubblingMouseEvents={false} title={x.locality} eventHandlers={{ click: () => placeCandidate(x.lat, x.lon) }} />)}
      {stage !== 'done' && candidate && <Marker position={[candidate.lat, candidate.lon]} icon={pinIcon(stage, stage === 'A' ? '#2563eb' : '#f97316')} draggable bubblingMouseEvents={false} eventHandlers={{ dragend: (event: { target: { getLatLng: () => { lat: number; lng: number } } }) => { const p = event.target.getLatLng(); dragCandidate(p.lat, p.lng) } }} />}
      {pinA && <MarkerPin pin={pinA} onDrag={(lat, lon) => dragConfirmed('A', lat, lon)} />}
      {pinB && <MarkerPin pin={pinB} onDrag={(lat, lon) => dragConfirmed('B', lat, lon)} />}
    </MapContainer><div className="pointer-events-none absolute bottom-3 left-3 z-[500] flex items-center gap-2 rounded-xl bg-white/85 px-3 py-2 text-xs font-semibold shadow-lg backdrop-blur dark:bg-slate-900/85"><MousePointerClick size={14} className="text-teal-600" /> {stage === 'done' ? 'Comparison ready — use Change to adjust a point' : `Placing Point ${stage} — click map, search, or tap a locality`}</div></div></div>

    <div className="grid gap-5 lg:grid-cols-2">
      <DetailColumn title="A" pin={pinA} candidate={stage === 'A' ? candidate : null} active={stage === 'A'} detail={detailA} accent="#2563eb" onConfirm={() => confirm('A')} onEdit={() => edit('A')} />
      <DetailColumn title="B" pin={pinB} candidate={stage === 'B' ? candidate : null} active={stage === 'B'} detail={detailB} accent="#f97316" onConfirm={() => confirm('B')} onEdit={() => edit('B')} />
    </div>

    <div className="card overflow-hidden"><div className="border-b border-slate-900/5 p-4 dark:border-white/10"><h2 className="font-black">Locality leaderboard</h2><p className="text-xs opacity-60">Sorted by average asking price per sq ft from the cleaned training data.</p></div><div className="max-h-[420px] overflow-auto"><table className="w-full text-sm"><thead className="sticky top-0 bg-slate-50 dark:bg-slate-900"><tr><th className="p-3 text-left">#</th><th className="p-3 text-left">Locality</th><th className="p-3 text-left">Avg ₹/sq ft</th><th className="p-3 text-left">Median</th><th className="p-3 text-left">Listings</th></tr></thead><tbody>{sorted.slice(0, 80).map((x, i) => <tr key={x.locality} className="border-t border-slate-900/5 dark:border-white/10"><td className="p-3 opacity-50">{i + 1}</td><td className="p-3"><button className="font-semibold text-teal-700 hover:underline dark:text-teal-300" onClick={() => placeCandidate(x.lat, x.lon)}><MapPin size={12} className="mr-1 inline" />{x.locality}</button></td><td className="p-3 font-bold">{x.stats ? `₹${Math.round(x.stats.avg_price_per_sqft).toLocaleString('en-IN')}` : '—'}</td><td className="p-3">{x.stats ? `₹${Math.round(x.stats.median_price).toLocaleString('en-IN')} L` : '—'}</td><td className="p-3">{x.stats?.listing_count ?? x.listing_count ?? '—'}</td></tr>)}</tbody></table></div></div>
  </div>
}
