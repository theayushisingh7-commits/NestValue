import { useLocation, Link } from 'react-router-dom'
import { formatINR, api } from '../lib/api'
import type { Estimate as EstimateType, PropertyInput } from '../lib/api'
import { useState } from 'react'
import { motion } from 'framer-motion'
import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Printer, RotateCcw, TrendingDown, TrendingUp } from 'lucide-react'

type ResultState = { estimate: EstimateType; input?: PropertyInput }

export default function Result() {
  const state = useLocation().state as ResultState | null
  const estimate = state?.estimate
  const input = state?.input
  const [whatif, setWhatif] = useState<EstimateType | null>(null)
  const [scenario, setScenario] = useState({ total_sqft: input?.total_sqft ?? 1200, bhk: input?.bhk ?? 2, bath: input?.bath ?? 2 })
  const [loading, setLoading] = useState(false)
  if (!estimate) return <div className="card p-8 text-center"><p>No estimate found.</p><Link to="/estimate" className="btn-primary mt-4">Start a new estimate</Link></div>
  const shown = whatif || estimate
  const runWhatIf = async () => {
    setLoading(true)
    try {
      const base = { ...(input || {}), ...scenario }
      setWhatif(await api<EstimateType>('/api/v1/whatif', { method: 'POST', body: JSON.stringify({ ...base, overrides: scenario }) }))
    } finally { setLoading(false) }
  }
  const rangePct = shown.estimate_lakh > shown.low_lakh ? Math.min(100, Math.max(4, ((shown.estimate_lakh - shown.low_lakh) / Math.max(1, shown.high_lakh - shown.low_lakh)) * 100)) : 50
  return <div className="space-y-6">
    <motion.div initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }} className="card relative overflow-hidden p-6 md:p-8">
      <div className="pointer-events-none absolute -right-16 -top-20 h-56 w-56 rounded-full bg-amber-400/20 blur-3xl" />
      <div className="flex flex-wrap items-start justify-between gap-4"><div><p className="text-xs font-bold uppercase tracking-[.18em] text-teal-700 dark:text-teal-300">Fair price range</p><div className="mt-2 text-5xl font-black tracking-tight text-gradient md:text-6xl">{formatINR(shown.estimate_lakh)}</div></div><div className="text-right"><span className="chip bg-teal-500/10 text-teal-700 dark:text-teal-200">Confidence {shown.confidence}</span><div className="mt-2 text-sm font-semibold opacity-70">₹{shown.price_per_sqft.toLocaleString('en-IN')}/sq ft</div></div></div>
      <div className="mt-6"><div className="mb-2 flex justify-between text-sm font-semibold"><span className="text-teal-700 dark:text-teal-300">{formatINR(shown.low_lakh)}</span><span className="text-amber-700 dark:text-amber-300">{formatINR(shown.high_lakh)}</span></div><div className="relative h-4 overflow-hidden rounded-full bg-slate-900/10 dark:bg-white/10"><div className="absolute h-full w-16 rounded-full bg-gradient-to-r from-transparent via-white/70 to-transparent" style={{ left: `calc(${rangePct}% - 2rem)` }} /><div className="absolute top-1/2 h-5 w-5 -translate-x-1/2 -translate-y-1/2 rounded-full border-4 border-white bg-gradient-to-br from-amber-500 to-teal-600 shadow-lg" style={{ left: `${rangePct}%` }} /></div></div>
      {shown.verdict && <div className={`mt-5 inline-flex items-center gap-2 rounded-2xl px-4 py-2 text-sm font-black ${shown.verdict === 'Overpriced' ? 'bg-red-500/10 text-red-600' : shown.verdict === 'Underpriced' ? 'bg-emerald-500/10 text-emerald-600' : 'bg-sky-500/10 text-sky-600'}`}>{shown.verdict === 'Overpriced' ? <TrendingUp size={17} /> : <TrendingDown size={17} />}{shown.verdict} · {shown.verdict_gap_pct}% vs estimate</div>}
    </motion.div>

    <motion.div initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: .08 }} className="card p-6"><h2 className="text-xl font-black">What moved the price</h2><div className="mt-4 h-60"><ResponsiveContainer width="100%" height="100%"><BarChart data={shown.top_factors.map(f => ({ name: f.label, impact: f.impact_lakh, direction: f.direction }))} layout="vertical" margin={{ left: 8, right: 16 }}><XAxis type="number" tick={{ fontSize: 11 }} /><YAxis type="category" dataKey="name" width={120} tick={{ fontSize: 11 }} /><Tooltip /><Bar dataKey="impact" radius={[0, 8, 8, 0]}>{shown.top_factors.map(f => <Cell key={f.feature} fill={f.direction === 'up' ? '#f59e0b' : '#0d9488'} />)}</Bar></BarChart></ResponsiveContainer></div>{shown.top_factors.map(f => <div className="mt-3 flex items-start justify-between gap-4 border-b border-slate-900/5 py-2.5 text-sm last:border-0 dark:border-white/10" key={f.feature}><span className="opacity-80">{f.explanation || f.label}</span><b className={f.direction === 'up' ? 'text-amber-600' : 'text-teal-600'}>{f.direction === 'up' ? '+' : ''}{formatINR(f.impact_lakh)}</b></div>)}</motion.div>

    {estimate.comparables.length > 0 && <motion.div initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: .14 }} className="card p-6"><h2 className="text-xl font-black">Comparable listings</h2><div className="mt-4 grid gap-3 sm:grid-cols-2">{estimate.comparables.map((c: any, i: number) => <div className="hover-lift rounded-2xl border border-slate-900/5 bg-white/60 p-4 text-sm dark:border-white/10 dark:bg-slate-900/50" key={i}><b>{c.locality}</b><div className="mt-1 opacity-70">{c.bhk} BHK · {Math.round(c.total_sqft)} sq ft · {c.area_type}</div><div className="mt-2 font-extrabold">{formatINR(c.price_lakh)} <span className="text-xs font-semibold opacity-60">({formatINR(c.difference_lakh)} vs estimate)</span></div></div>)}</div></motion.div>}

    <motion.div initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: .2 }} className="card p-6"><h2 className="text-xl font-black">What-if simulator</h2><div className="mt-4 grid gap-4 sm:grid-cols-3">{(['total_sqft','bhk','bath'] as const).map(key => <label className="space-y-1.5 text-sm font-semibold" key={key}>{key === 'total_sqft' ? 'Area (sq ft)' : key.toUpperCase()}<input className="input" type="number" value={scenario[key]} onChange={e => { setScenario({ ...scenario, [key]: Number(e.target.value) }); setWhatif(null) }} /></label>)}</div><button disabled={loading} onClick={runWhatIf} className="btn-primary mt-4">{loading ? 'Updating…' : 'Run what-if'}</button>{whatif?.difference_lakh != null && <p className="mt-3 text-sm font-semibold">Change: <b className={whatif.difference_lakh >= 0 ? 'text-amber-600' : 'text-teal-600'}>{formatINR(whatif.difference_lakh)}</b></p>}</motion.div>

    <div className="flex flex-wrap justify-between gap-3"><Link to="/estimate" className="btn-ghost"><RotateCcw size={16} /> Start over</Link><button onClick={() => window.print()} className="btn-primary"><Printer size={16} /> Print report</button></div>
    <p className="text-center text-sm opacity-60">{shown.disclaimer}</p>
  </div>
}
