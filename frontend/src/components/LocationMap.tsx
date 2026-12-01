import { useEffect } from 'react'
import { MapContainer, Marker, TileLayer, useMap, useMapEvents } from 'react-leaflet'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import MapSearch from './MapSearch'

const icon = L.divIcon({ className: 'price-pin', html: '<div style="width:20px;height:20px;border-radius:50% 50% 50% 0;transform:rotate(-45deg);background:linear-gradient(135deg,#f59e0b,#0d9488);border:3px solid white;box-shadow:0 8px 18px rgba(0,0,0,.35)"></div>', iconSize: [20, 20], iconAnchor: [10, 20] })

function ClickHandler({ onPick }: { onPick: (lat: number, lon: number) => void }) {
  useMapEvents({ click: (event: { latlng: { lat: number; lng: number } }) => onPick(event.latlng.lat, event.latlng.lng) })
  return null
}

function FlyTo({ lat, lon }: { lat: number; lon: number }) {
  const map = useMap()
  useEffect(() => { if (Number.isFinite(lat) && Number.isFinite(lon)) map.flyTo([lat, lon], Math.max(map.getZoom(), 14), { duration: .9 }) }, [lat, lon, map])
  return null
}

export default function LocationMap({ lat, lon, onChange }: { lat: number; lon: number; onChange: (lat: number, lon: number) => void }) {
  return <div className="relative h-80 overflow-hidden rounded-2xl border border-slate-900/10 shadow-inner dark:border-white/10">
    <MapContainer center={[lat, lon]} zoom={12} maxBounds={[[12.75, 77.35], [13.15, 77.85]]} maxBoundsViscosity={1.0} className="h-full w-full">
      <TileLayer attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
      <ClickHandler onPick={onChange} />
      <FlyTo lat={lat} lon={lon} />
      <MapSearch onPick={onChange} />
      <Marker position={[lat, lon]} icon={icon} draggable bubblingMouseEvents={false} eventHandlers={{ dragend: (event: { target: { getLatLng: () => { lat: number; lng: number } } }) => { const p = event.target.getLatLng(); onChange(p.lat, p.lng) } }} />
    </MapContainer>
  </div>
}
