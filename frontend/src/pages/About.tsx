import { Fragment } from 'react'
import { useQuery } from '@tanstack/react-query'
import { motion } from 'framer-motion'
import {
  ArrowRight, BadgeCheck, BarChart3, BrainCircuit, CalendarDays, Database, FileSearch, GitBranch, Home, Info, Layers, ListChecks, MapPin, ShieldAlert, SlidersHorizontal, TrendingUp, Workflow,
} from 'lucide-react'
import { api } from '../lib/api'

type Step = { icon: any; title: string; text: string }

function Flow({ title, subtitle, steps }: { title: string; subtitle: string; steps: Step[] }) {
  return <section className="card min-w-0 p-6 md:p-8">
    <div className="flex items-start gap-4"><div className="icon-tile shrink-0" style={{ width: '3.25rem', height: '3.25rem' }}><Workflow size={22} /></div><div className="min-w-0"><h2 className="text-2xl font-black tracking-tight">{title}</h2><p className="mt-1 text-sm text-slate-600 dark:text-slate-300">{subtitle}</p></div></div>
    <div className="flow-scroll mt-7 flex gap-4 overflow-x-auto pb-4">
      {steps.map((step, i) => <Fragment key={step.title}>
        <motion.div initial={{ opacity: 0, y: 16 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }} transition={{ delay: i * .06 }} className="flex h-[13rem] w-[19rem] shrink-0 flex-col rounded-2xl border border-slate-900/5 bg-white/70 p-4 sm:w-[21rem] dark:border-white/10 dark:bg-slate-900/50">
          <div className="flex items-center gap-3"><span className="grid h-11 w-11 shrink-0 place-items-center rounded-xl bg-gradient-to-br from-amber-500 to-teal-600 text-white"><step.icon size={20} /></span><div className="min-w-0"><div className="text-[11px] font-black uppercase tracking-wide text-amber-700 dark:text-amber-300">Step {i + 1}</div><h3 className="break-words font-bold leading-tight">{step.title}</h3></div></div>
          <p className="mt-3 flex-1 text-sm leading-relaxed break-words text-slate-600 dark:text-slate-300">{step.text}</p>
        </motion.div>
        {i < steps.length - 1 && <div className="flex shrink-0 items-center text-slate-400"><ArrowRight size={16} /></div>}
      </Fragment>)}
    </div>
  </section>
}

function MetricGrid({ data }: { data: any }) {
  const metrics = data?.metrics || {}
  const baseline = data?.baseline_metrics || {}
  const rows = [
    ['MAE (₹ lakh)', metrics.mae_lakh, baseline.mae_lakh, 'Average absolute error on the held-out test set.'],
    ['RMSE (₹ lakh)', metrics.rmse_lakh, baseline.rmse_lakh, 'Larger misses are penalized more heavily.'],
    ['MAPE', metrics.mape_pct != null ? `${metrics.mape_pct}%` : '—', baseline.mape_pct != null ? `${baseline.mape_pct}%` : '—', 'Mean absolute percentage error across price bands.'],
    ['Median APE', metrics.median_ape_pct != null ? `${metrics.median_ape_pct}%` : '—', baseline.median_ape_pct != null ? `${baseline.median_ape_pct}%` : '—', 'Typical error; robust to luxury outliers.'],
    ['R²', metrics.r2, baseline.r2, 'Share of price variance explained by the model.'],
    ['Range coverage', data?.range_coverage_pct != null ? `${data.range_coverage_pct}%` : '—', '—', 'Share of test truths inside the low–high range; target ≈80%.'],
  ]
  return <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">{rows.map(([label, value, base, why]) => <div key={label} className="rounded-2xl border border-slate-900/5 bg-white/70 p-4 dark:border-white/10 dark:bg-slate-900/50"><div className="text-[11px] font-black uppercase tracking-wide text-slate-500 dark:text-slate-400">{label}</div><div className="mt-1 text-2xl font-black text-gradient">{value ?? '—'}</div><div className="mt-1 text-xs text-slate-500 dark:text-slate-400">Baseline {base ?? '—'} · {why}</div></div>)}</div>
}

const estimateSteps: Step[] = [
  { icon: Home, title: 'You describe the home', text: 'Area type, carpet/built-up area, BHK, bathrooms, balconies and an optional listing price.' },
  { icon: MapPin, title: 'The map finds the place', text: 'Search an address or drop a pin; the app snaps to the nearest known locality and pulls nearby amenities.' },
  { icon: Layers, title: 'Facts become features', text: 'Property fields, locality, tech-hub distance and amenity distances/counts are assembled into one model row.' },
  { icon: BrainCircuit, title: 'LightGBM predicts price', text: 'A median model predicts log(price), while quantile models sketch the low and high bounds.' },
  { icon: BadgeCheck, title: 'Range + explanation', text: 'Conformal offsets widen the interval, confidence is scored, and SHAP-style factors explain the move.' },
  { icon: ListChecks, title: 'You get the verdict', text: 'The UI returns the range, comparable listings, a what-if simulator and under/fair/overpriced if you supply a price.' },
]

const trainSteps: Step[] = [
  { icon: Database, title: 'Raw Kaggle CSV', text: '13,320 Bengaluru listings are downloaded and provenance is recorded.' },
  { icon: FileSearch, title: 'Rule-based cleaning', text: 'Parsing, unit conversion, outlier removal and rare-locality grouping produce 6,414 clean rows.' },
  { icon: MapPin, title: 'Geocode + amenities', text: 'Nominatim supplies locality centroids; Overpass/tech hubs supply location context.' },
  { icon: GitBranch, title: 'Model table', text: 'Features and log-price target are joined into a reproducible train/test matrix.' },
  { icon: TrendingUp, title: 'Train + calibrate', text: 'Ridge baseline and LightGBM models are fit on train; quantile offsets are calibrated separately.' },
  { icon: BarChart3, title: 'Evaluate once', text: 'The untouched test set reports MAE, RMSE, MAPE, R² and range coverage.' },
  { icon: Workflow, title: 'Artifacts', text: 'Boosters, metadata, locality stats and the evaluation report are saved for the API.' },
]

export default function About() {
  const { data } = useQuery({ queryKey: ['model-info'], queryFn: () => api<Record<string, any>>('/api/v1/model/info') })
  return <div className="space-y-8">
    <motion.div initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }} className="card relative overflow-hidden p-6 md:p-8">
      <div className="pointer-events-none absolute -right-16 -top-20 h-56 w-56 rounded-full bg-teal-400/20 blur-3xl" />
      <p className="chip bg-teal-500/10 text-teal-700 dark:text-teal-200"><Info size={13} /> Methodology</p>
      <h1 className="mt-4 text-3xl font-black tracking-tight md:text-5xl">How NestValue turns a pin into a price range</h1>
      <p className="mt-4 max-w-3xl text-lg text-slate-600 dark:text-slate-300">The app is not a black box. It cleans real listings, learns asking-price patterns, adds location context, and explains every estimate with factors, comparables and a what-if simulator.</p>
      <div className="mt-6 flex flex-wrap gap-3 text-sm font-semibold"><span className="chip bg-white/70 dark:bg-slate-900/60"><CalendarDays size={14} /> Trained {data?.training_date || '—'}</span><span className="chip bg-white/70 dark:bg-slate-900/60"><Database size={14} /> {data?.dataset || 'Bengaluru listing data'}</span><span className="chip bg-white/70 dark:bg-slate-900/60"><ShieldAlert size={14} /> Indicative, not a valuation</span></div>
    </motion.div>

    <Flow title="Live estimation flow" subtitle="What happens between your click and the final price range." steps={estimateSteps} />
    <Flow title="Offline training pipeline" subtitle="How the model is built once, evaluated honestly, then served forever." steps={trainSteps} />

    <section className="card p-6 md:p-8">
      <div className="flex items-start gap-4"><div className="icon-tile"><BrainCircuit size={20} /></div><div><h2 className="text-2xl font-black tracking-tight">Inside the model</h2><p className="mt-1 text-sm text-slate-600 dark:text-slate-300">LightGBM predicts log(price in lakhs). Quantile models plus conformal offsets create the low–high range.</p></div></div>
      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <div className="rounded-2xl border border-slate-900/5 bg-white/70 p-5 dark:border-white/10 dark:bg-slate-900/50"><h3 className="font-bold">Feature groups</h3><ul className="mt-3 space-y-2 text-sm text-slate-600 dark:text-slate-300"><li><b>Property:</b> area, BHK, bathrooms, balconies, area type.</li><li><b>Locality:</b> 191 named Bengaluru localities plus “other”.</li><li><b>Location:</b> nearest tech hub and amenity distances/counts when available.</li><li><b>Target:</b> log asking price in lakhs.</li></ul></div>
        <div className="rounded-2xl border border-slate-900/5 bg-white/70 p-5 dark:border-white/10 dark:bg-slate-900/50"><h3 className="font-bold">Why these choices</h3><ul className="mt-3 space-y-2 text-sm text-slate-600 dark:text-slate-300"><li>Log target reduces the effect of luxury-price outliers.</li><li>LightGBM handles nonlinear tabular interactions efficiently.</li><li>Quantile + conformal range is more honest than a single confidence guess.</li><li>Locality is explicit because micro-markets dominate Bengaluru pricing.</li></ul></div>
      </div>
      <div className="mt-6"><h3 className="font-bold">Held-out test metrics</h3><div className="mt-3"><MetricGrid data={data} /></div></div>
    </section>

    <section className="grid gap-5 lg:grid-cols-2">
      <div className="card p-6"><div className="flex items-center gap-3"><div className="icon-tile"><MapPin size={18} /></div><h2 className="text-xl font-black">Geospatial layer</h2></div><p className="mt-3 text-sm leading-relaxed text-slate-600 dark:text-slate-300">Nominatim geocodes addresses and localities politely with a cache. Overpass supplies amenity context when reachable; otherwise the app falls back to precomputed locality features and marks the result approximate. Nearest tech hubs are always computed from geocoded coordinates because employment proximity is a major Bengaluru price driver.</p></div>
      <div className="card p-6"><div className="flex items-center gap-3"><div className="icon-tile"><SlidersHorizontal size={18} /></div><h2 className="text-xl font-black">What the result page shows</h2></div><ul className="mt-3 space-y-2 text-sm text-slate-600 dark:text-slate-300"><li><b>Range bar:</b> low, most-likely and high with confidence.</li><li><b>Factor chart:</b> SHAP-style drivers in plain language.</li><li><b>Comparables:</b> five similar training listings.</li><li><b>What-if:</b> change area/BHK/bathrooms instantly.</li><li><b>Verdict:</b> underpriced, fair or overpriced vs your listing price.</li></ul></div>
    </section>

    <section className="card p-6"><h2 className="text-xl font-black">Limitations</h2><ul className="mt-3 grid gap-2 text-sm text-slate-600 dark:text-slate-300 sm:grid-cols-2"><li>• Indicative asking-price estimate, not a formal valuation.</li><li>• One city and one listing source; other cities need retraining.</li><li>• Age, floor, furnishing and facing are unavailable in the source data.</li><li>• Live amenity data depends on external services and may be approximate.</li><li>• SHAP-to-lakh impacts are approximate because the target is log-price.</li></ul></section>
  </div>
}
