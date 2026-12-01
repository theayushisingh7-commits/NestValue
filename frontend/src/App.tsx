import { lazy, Suspense } from 'react'
import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import Layout from './components/Layout'
import Home from './pages/Home'
import './index.css'

const Estimate = lazy(() => import('./pages/Estimate'))
const Result = lazy(() => import('./pages/Result'))
const Explore = lazy(() => import('./pages/Explore'))
const About = lazy(() => import('./pages/About'))

const queryClient = new QueryClient()
export default function App() {
  return <QueryClientProvider client={queryClient}><BrowserRouter><Suspense fallback={<div className="p-8 text-center">Loading…</div>}><Routes><Route element={<Layout />}><Route path="/" element={<Home />} /><Route path="/estimate" element={<Estimate />} /><Route path="/result" element={<Result />} /><Route path="/explore" element={<Explore />} /><Route path="/about" element={<About />} /></Route></Routes></Suspense></BrowserRouter></QueryClientProvider>
}
