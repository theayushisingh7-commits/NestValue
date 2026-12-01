export type PropertyInput = {
  area_type: string
  total_sqft: number
  bhk: number
  bath: number
  balcony: number
  locality?: string
  lat?: number
  lon?: number
  listing_price_lakh?: number
}
export type Estimate = {
  estimate_lakh: number
  low_lakh: number
  high_lakh: number
  price_per_sqft: number
  confidence: string
  top_factors: { feature: string; impact_lakh: number; direction: string; label: string; explanation?: string }[]
  locality_avg_price_per_sqft: number
  verdict: string | null
  verdict_gap_pct: number | null
  comparables: Record<string, unknown>[]
  amenity_summary: Record<string, number | boolean>
  model_version: string
  disclaimer: string
  difference_lakh?: number
}
export const formatINR = (lakh?: number | null) => {
  if (lakh == null) return '—'
  return lakh >= 100 ? `₹${(lakh / 100).toFixed(2)} Cr` : `₹${lakh.toFixed(1)} L`
}
export async function api<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${import.meta.env.VITE_API_BASE_URL || ''}${path}`, { headers: { 'Content-Type': 'application/json' }, ...options })
  if (!response.ok) throw new Error((await response.json().catch(() => ({}))).error?.message || response.statusText)
  return response.json()
}
