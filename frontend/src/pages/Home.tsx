import { Link } from 'react-router-dom'
import { motion, type Variants } from 'framer-motion'
import { ArrowRight, BarChart3, MapPin, SlidersHorizontal, ShieldCheck, Sparkles } from 'lucide-react'
import { HeroArt, SkylineBand } from '../components/SceneArt'

const fade: Variants = { hidden: { opacity: 0, y: 22 }, show: (i = 0) => ({ opacity: 1, y: 0, transition: { delay: i * .08, duration: .55, ease: 'easeOut' } }) }

export default function Home() {
  return <div className="space-y-14">
    <section className="relative overflow-hidden rounded-[2rem] border border-amber-900/10 bg-gradient-to-br from-amber-50 via-orange-50 to-teal-50 p-6 shadow-2xl shadow-amber-900/10 dark:border-white/10 dark:from-slate-900 dark:via-slate-900 dark:to-teal-950 md:p-10">
      <div className="pointer-events-none absolute -right-20 -top-24 h-72 w-72 rounded-full bg-amber-300/30 blur-3xl" />
      <div className="pointer-events-none absolute -bottom-24 left-10 h-72 w-72 rounded-full bg-teal-300/30 blur-3xl" />
      <div className="relative grid gap-8 lg:grid-cols-[1.05fr_.95fr] lg:items-center">
        <motion.div initial="hidden" animate="show" variants={{ show: { transition: { staggerChildren: .08 } } }}>
          <motion.p variants={fade} custom={0} className="chip mb-4 bg-white/70 text-amber-800 shadow-sm dark:bg-slate-900/60 dark:text-amber-200"><Sparkles size={13} /> Bengaluru residential pricing, made tangible</motion.p>
          <motion.h1 variants={fade} custom={1} className="max-w-2xl text-4xl font-black leading-[1.05] tracking-tight md:text-6xl">Find the <span className="text-gradient animate-gradient">fair price range</span> for the home you love.</motion.h1>
          <motion.p variants={fade} custom={2} className="mt-5 max-w-xl text-lg text-slate-600 dark:text-slate-300">Blend property details, a precise map pin, nearby amenities and transparent model factors into an estimate you can actually trust.</motion.p>
          <motion.div variants={fade} custom={3} className="mt-8 flex flex-wrap gap-3">
            <Link to="/estimate" className="btn-primary">Estimate my property <ArrowRight size={18} /></Link>
            <Link to="/explore" className="btn-ghost">Explore localities <MapPin size={17} /></Link>
          </motion.div>
          <motion.div variants={fade} custom={4} className="mt-8 flex flex-wrap gap-2 text-xs font-semibold text-slate-500 dark:text-slate-400">
            <span className="chip bg-white/70 dark:bg-slate-900/60"><ShieldCheck size={13} className="text-teal-600" /> Indicative, explainable</span>
            <span className="chip bg-white/70 dark:bg-slate-900/60"><BarChart3 size={13} className="text-amber-600" /> Low · Likely · High range</span>
            <span className="chip bg-white/70 dark:bg-slate-900/60"><SlidersHorizontal size={13} className="text-indigo-600" /> What-if simulator</span>
          </motion.div>
        </motion.div>
        <motion.div initial={{ opacity: 0, scale: .92, rotate: 2 }} animate={{ opacity: 1, scale: 1, rotate: 0 }} transition={{ delay: .15, duration: .7, ease: 'easeOut' }} className="animate-floaty relative">
          <div className="overflow-hidden rounded-[1.75rem] border border-white/60 shadow-2xl shadow-amber-900/20 dark:border-white/10"><HeroArt /></div>
          <motion.div initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: .55, duration: .5 }} className="card absolute -bottom-5 left-4 right-4 flex items-center justify-between p-4 md:left-8 md:right-auto md:w-80">
            <div><div className="text-xs font-semibold uppercase tracking-wide opacity-60">Most likely estimate</div><div className="text-3xl font-black text-gradient">₹90 L</div></div>
            <div className="text-right text-xs font-semibold opacity-70"><div>Low ₹82 L</div><div>High ₹99 L</div></div>
          </motion.div>
        </motion.div>
      </div>
    </section>

    <section className="space-y-5"><div><p className="text-xs font-bold uppercase tracking-[.18em] text-teal-700 dark:text-teal-300">Why it feels different</p><h2 className="mt-1 text-2xl font-black tracking-tight md:text-3xl">Three superpowers, one estimate</h2></div><div className="grid gap-4 md:grid-cols-3">{[
      { title: 'See the real range, not a single guess', text: 'Low, most-likely and high estimates with confidence and a plain-language reason for every move.', icon: BarChart3 },
      { title: 'Location context, decoded', text: 'A map pin or address search snaps to the right locality and pulls nearby transit, schools, hospitals and tech hubs.', icon: MapPin },
      { title: 'Negotiate before you commit', text: 'Move area, BHK and bathrooms in the what-if simulator to see exactly how the number changes.', icon: SlidersHorizontal },
    ].map((item, i) => <motion.div key={item.title} initial={{ opacity: 0, y: 24 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true, margin: '-60px' }} transition={{ delay: i * .08, duration: .5 }} className="card hover-lift group p-6">
      <div className="icon-tile mb-4 transition-transform duration-500 group-hover:rotate-6 group-hover:scale-110"><item.icon size={20} /></div>
      <h2 className="text-lg font-bold">{item.title}</h2><p className="mt-2 text-sm leading-relaxed text-slate-600 dark:text-slate-300">{item.text}</p>
    </motion.div>)}</div></section>

    <section className="card relative overflow-hidden p-8 md:p-10"><div className="absolute inset-x-0 top-0 text-slate-900 dark:text-white"><SkylineBand /></div><div className="relative grid gap-6 pt-10 md:grid-cols-3">{['1. Enter property details','2. Drop a precise map pin','3. Review range, factors and comparables'].map((text, i) => <motion.div key={text} initial={{ opacity: 0, y: 18 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }} transition={{ delay: i * .1 }} className="rounded-2xl border border-slate-900/5 bg-white/60 p-5 text-center text-sm font-semibold backdrop-blur dark:border-white/10 dark:bg-slate-900/50"><span className="mx-auto mb-3 grid h-9 w-9 place-items-center rounded-full bg-gradient-to-br from-amber-500 to-teal-600 text-sm font-black text-white">{i + 1}</span>{text}</motion.div>)}</div></section>
  </div>
}
