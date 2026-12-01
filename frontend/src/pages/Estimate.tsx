import { useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useMutation, useQuery } from '@tanstack/react-query'
import { motion } from 'framer-motion'
import { api } from '../lib/api'
import type { PropertyInput } from '../lib/api'
import LocationMap from '../components/LocationMap'

type Locality = { locality: string; lat: number; lon: number; listing_count?: number }
type AmenityResult = Record<string, number | boolean>

const fields: { name: string; label: string; type: string; options?: string[] }[] = [
  { name: 'area_type', label: 'Area type', type: 'select', options: ['Super built-up Area', 'Built-up Area', 'Plot Area'] },
  { name: 'total_sqft', label: 'Carpet / built-up area (sq ft)', type: 'number' },
  { name: 'bhk', label: 'Configuration (BHK)', type: 'number' },
  { name: 'bath', label: 'Bathrooms', type: 'number' },
  { name: 'balcony', label: 'Balconies', type: 'number' },
  { name: 'listing_price_lakh', label: 'Listing price (lakh, optional)', type: 'number' },
]

function haversineKm(lat1: number, lon1: number, lat2: number, lon2: number) {
  const rad = Math.PI / 180
  const dLat = (lat2 - lat1) * rad, dLon = (lon2 - lon1) * rad
  const a = Math.sin(dLat / 2) ** 2 + Math.cos(lat1 * rad) * Math.cos(lat2 * rad) * Math.sin(dLon / 2) ** 2
  return 6371 * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a))
}

function nearestLocality(lat: number, lon: number, options: Locality[]) {
  return options.reduce<Locality | null>((best, item) => {
    const d = haversineKm(lat, lon, item.lat, item.lon)
    return !best || d < haversineKm(lat, lon, best.lat, best.lon) ? item : best
  }, null)
}

const amenityLabels: [string, string][] = [
  ['nearest_metro_km', 'Metro'], ['nearest_railway_km', 'Rail'], ['nearest_bus_stop_km', 'Bus'],
  ['nearest_hospital_km', 'Hospital'], ['nearest_school_km', 'School'], ['nearest_tech_hub_km', 'Tech hub'],
  ['schools_within_1km', 'Schools ≤1km'], ['hospitals_within_3km', 'Hospitals ≤3km'], ['restaurants_within_1km', 'Food ≤1km'],
]

const BOUNDS = { minLat: 12.75, maxLat: 13.15, minLon: 77.35, maxLon: 77.85 }
const clampPoint = (lat: number, lon: number) => ({ lat: Math.min(Math.max(lat, BOUNDS.minLat), BOUNDS.maxLat), lon: Math.min(Math.max(lon, BOUNDS.minLon), BOUNDS.maxLon) })

export default function Estimate() {
  const [step, setStep] = useState(1)
  const [form, setForm] = useState<PropertyInput>({ area_type: 'Super built-up Area', total_sqft: 1200, bhk: 2, bath: 2, balcony: 1, lat: 12.9716, lon: 77.5946, locality: 'other' })
  const [error, setError] = useState('')
  const [amenities, setAmenities] = useState<AmenityResult | null>(null)
  const [amenitiesApproximate, setAmenitiesApproximate] = useState(false)
  const navigate = useNavigate()
  const { data: localityOptions = [] } = useQuery({ queryKey: ['localities'], queryFn: () => api<Locality[]>('/api/v1/localities'), staleTime: 300000 })
  const buildPayload = (): PropertyInput => {
    const raw = form as unknown as Record<string, unknown>
    return {
      ...raw,
      area_type: String(raw.area_type ?? 'Super built-up Area'),
      total_sqft: Number(raw.total_sqft),
      bhk: Number(raw.bhk),
      bath: Number(raw.bath),
      balcony: raw.balcony === '' || raw.balcony == null ? 0 : Number(raw.balcony),
      listing_price_lakh: raw.listing_price_lakh === '' || raw.listing_price_lakh == null ? undefined : Number(raw.listing_price_lakh),
      locality: String(raw.locality ?? 'other'),
      lat: raw.lat as number | undefined,
      lon: raw.lon as number | undefined,
    } as PropertyInput
  }
  const mutation = useMutation({ mutationFn: () => api('/api/v1/predict', { method: 'POST', body: JSON.stringify(buildPayload()) }), onSuccess: (data) => navigate('/result', { state: { estimate: data, input: buildPayload() } }) })
  const update = (name: string, value: string) => {
    if (name === 'area_type') { setForm({ ...form, area_type: value }); return }
    setForm({ ...form, [name]: value === '' ? ('' as unknown as number) : Number(value) })
  }
  const detectedLocality = useMemo(() => (form.lat && form.lon && localityOptions.length ? nearestLocality(form.lat, form.lon, localityOptions)?.locality || 'other' : 'other'), [form.lat, form.lon, localityOptions])
  const pickLocation = (lat: number, lon: number) => {
    const point = clampPoint(lat, lon)
    const name = localityOptions.length ? nearestLocality(point.lat, point.lon, localityOptions)?.locality || 'other' : form.locality || 'other'
    setForm({ ...form, lat: point.lat, lon: point.lon, locality: name })
  }

  useEffect(() => {
    if (step !== 2 || form.lat == null || form.lon == null) return
    const timer = setTimeout(async () => {
      try {
        const result = await api<AmenityResult>(`/api/v1/amenities?lat=${form.lat}&lon=${form.lon}`)
        setAmenities(result); setAmenitiesApproximate(Boolean(result.approximate))
      } catch { setAmenities(null); setAmenitiesApproximate(false) }
    }, 350)
    return () => clearTimeout(timer)
  }, [step, form.lat, form.lon])

  const rawForm = form as unknown as Record<string, unknown>
  const finite = (value: unknown) => typeof value === 'number' && Number.isFinite(value)
  const valid = finite(rawForm.total_sqft) && Number(rawForm.total_sqft) >= 100 && Number(rawForm.total_sqft) <= 20000 && finite(rawForm.bhk) && Number(rawForm.bhk) >= 1 && Number(rawForm.bhk) <= 10 && finite(rawForm.bath) && Number(rawForm.bath) >= 1 && Number(rawForm.bath) <= 10 && Number(rawForm.bath) <= Number(rawForm.bhk) + 2 && (rawForm.balcony === '' || (finite(rawForm.balcony) && Number(rawForm.balcony) >= 0 && Number(rawForm.balcony) <= 10)) && (rawForm.listing_price_lakh === '' || finite(rawForm.listing_price_lakh))
  const stepClass = 'card space-y-5 p-6 md:p-8'

  return <div className="mx-auto max-w-4xl space-y-7">
    <div className="flex flex-wrap items-end justify-between gap-4">
      <div><p className="text-xs font-bold uppercase tracking-[.18em] text-amber-700 dark:text-amber-300">Step {step} of 3</p><h1 className="mt-1 text-3xl font-black tracking-tight md:text-4xl">Estimate your property</h1></div>
      <div className="h-2.5 w-44 overflow-hidden rounded-full bg-slate-900/10 dark:bg-white/10"><motion.div className="h-full rounded-full bg-gradient-to-r from-amber-500 via-orange-500 to-teal-500" animate={{ width: `${step * 33.333}%` }} transition={{ type: 'spring', stiffness: 120, damping: 20 }} /></div>
    </div>

    {step === 1 && <motion.section initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }} className={stepClass}>
      <div><h2 className="text-xl font-bold">Tell us about the home</h2><p className="text-sm text-slate-600 dark:text-slate-300">A few details are enough — the map will identify the locality for you.</p></div>
      <div className="grid gap-4 sm:grid-cols-2">{fields.map((field, i) => <motion.label key={field.name} initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * .05 }} className="space-y-1.5 text-sm font-semibold">{field.label}{field.type === 'select' ? <select className="input" value={String(form[field.name as keyof PropertyInput] ?? '')} onChange={e => update(field.name, e.target.value)}>{field.options?.map(x => <option key={x}>{x}</option>)}</select> : <input className="input" type={field.type} inputMode={field.type === 'number' ? 'decimal' : undefined} min={field.type === 'number' ? (field.name === 'total_sqft' ? 100 : field.name === 'balcony' ? 0 : 1) : undefined} max={field.name === 'total_sqft' ? 20000 : field.name === 'listing_price_lakh' ? 10000 : 10} step={field.name === 'total_sqft' || field.name === 'listing_price_lakh' ? 'any' : '1'} value={form[field.name as keyof PropertyInput] ?? ''} onChange={e => update(field.name, e.target.value)} />}</motion.label>)}</div>
    </motion.section>}

    {step === 2 && <motion.section initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }} className={stepClass}>
      <div className="flex flex-wrap items-start justify-between gap-3"><div><h2 className="text-xl font-bold">Pin the exact spot</h2><p className="text-sm text-slate-600 dark:text-slate-300">Search an address, click the map, or drag the marker. Locality is detected automatically.</p></div><span className="chip bg-teal-500/10 text-teal-700 dark:text-teal-300">Detected: <b>{detectedLocality}</b></span></div>
      <LocationMap lat={form.lat ?? 12.9716} lon={form.lon ?? 77.5946} onChange={pickLocation} />
      <div className="flex flex-wrap items-center gap-2">
        {amenitiesApproximate && <span className="chip bg-amber-500/15 text-amber-800 dark:text-amber-200">Approximate location features</span>}
        {amenityLabels.map(([key, label]) => amenities?.[key] != null && <span className="chip bg-slate-900/5 text-slate-700 dark:bg-white/10 dark:text-slate-200" key={key}>{label}: <b>{String(amenities[key])}</b></span>)}
      </div>
      <button className="btn-ghost !px-4 !py-2 text-sm" onClick={() => pickLocation(12.9716, 77.5946)}>Reset to Bengaluru centre</button>
    </motion.section>}

    {step === 3 && <motion.section initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }} className={stepClass}>
      <h2 className="text-xl font-bold">Review & estimate</h2>
      <dl className="grid gap-2 text-sm sm:grid-cols-2">{Object.entries(form).filter(([k]) => !['lat','lon'].includes(k)).map(([k, v]) => <div key={k} className="flex items-center justify-between rounded-xl border border-slate-900/5 bg-white/60 px-3 py-2 dark:border-white/10 dark:bg-slate-900/50"><dt className="capitalize opacity-60">{k.replaceAll('_', ' ')}</dt><dd className="font-bold">{v === '' ? '—' : String(v)}</dd></div>)}</dl>
      <div className="flex flex-wrap items-center gap-3"><button disabled={!valid || mutation.isPending} onClick={() => mutation.mutate()} className="btn-primary">{mutation.isPending ? 'Estimating…' : 'Get estimate'}</button>{mutation.isError && <p className="text-sm font-semibold text-red-600">{mutation.error.message}</p>}</div>
    </motion.section>}

    <div className="flex items-center justify-between gap-3"><button disabled={step === 1} onClick={() => setStep(step - 1)} className="btn-ghost disabled:opacity-40">← Back</button><button disabled={step === 3 || (step === 1 && !valid)} onClick={() => { if (step === 1 && !valid) setError('Check area, BHK and bathroom values.'); else setStep(step + 1) }} className="btn-primary">Next →</button></div>
    {error && <p className="text-sm font-semibold text-red-600">{error}</p>}
  </div>
}
