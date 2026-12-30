import 'leaflet/dist/leaflet.css'
import { useEffect, useState } from 'react'
import { GeoJSON, MapContainer, TileLayer } from 'react-leaflet'
import { Globe, Layers, Loader2, Sparkles, X } from 'lucide-react'
import { fetchGrids, fetchRivers, runPredict } from '../api/client'
import { RiskBadge } from '../components/RiskBadge'
import { ShapWaterfallChart } from '../components/ShapWaterfallChart'
import type { GridLayerResponse, GridProperties, PredictionResult } from '../types'

interface Props {
  selectedDate: string
}

type BasemapMode = 'street' | 'dark' | 'satellite'

const BASEMAPS: Record<
  BasemapMode,
  { label: string; url: string; attribution: string; className?: string }
> = {
  street: {
    label: 'Street Map',
    url: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
  },
  dark: {
    label: 'Dark GIS',
    url: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    className: 'dark-osm-tiles',
  },
  satellite: {
    label: 'Satellite',
    url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
    attribution: 'Tiles &copy; Esri &mdash; Source: Esri, Maxar, Earthstar Geographics',
  },
}

const DISTRICTS = [
  { code: 'ALL', name: 'All 5 Districts' },
  { code: 'HM', name: 'Hoàng Mai' },
  { code: 'TX', name: 'Thanh Xuân' },
  { code: 'HBT', name: 'Hai Bà Trưng' },
  { code: 'CG', name: 'Cầu Giấy' },
  { code: 'HK', name: 'Hoàn Kiếm' },
]

export function FloodMapPage({ selectedDate }: Props) {
  const [districtFilter, setDistrictFilter] = useState('ALL')
  const [basemap, setBasemap] = useState<BasemapMode>('street')
  const [showRivers, setShowRivers] = useState(true)
  const [layer, setLayer] = useState<GridLayerResponse | null>(null)
  const [rivers, setRivers] = useState<GeoJSON.FeatureCollection | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const [selectedCell, setSelectedCell] = useState<GridProperties | null>(null)
  const [cellPrediction, setCellPrediction] = useState<PredictionResult | null>(null)
  const [explaining, setExplaining] = useState(false)

  useEffect(() => {
    fetchRivers()
      .then(setRivers)
      .catch(() => {})
  }, [])

  useEffect(() => {
    setLoading(true)
    setError(null)
    fetchGrids({
      district_code: districtFilter === 'ALL' ? undefined : districtFilter,
      observation_date: selectedDate,
      include_geometry: true,
    })
      .then((res) => {
        setLayer(res)
        setSelectedCell(null)
        setCellPrediction(null)
      })
      .catch((err) => setError(err?.message || 'Failed to load geospatial grid layer'))
      .finally(() => setLoading(false))
  }, [districtFilter, selectedDate])

  async function handleSelectCell(props: GridProperties) {
    setSelectedCell(props)
    setExplaining(true)
    try {
      const pred = await runPredict({
        grid_id: props.grid_id,
        observation_date: props.observation_date,
        persist: true,
      })
      setCellPrediction(pred)
    } catch {
      setCellPrediction(null)
    } finally {
      setExplaining(false)
    }
  }

  const activeBasemap = BASEMAPS[basemap]

  return (
    <div className="space-y-4">
      {/* Map Controls */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-800 bg-slate-900/80 px-4 py-3">
        <div className="flex flex-wrap items-center gap-2">
          {DISTRICTS.map((d) => (
            <button
              key={d.code}
              onClick={() => setDistrictFilter(d.code)}
              className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                districtFilter === d.code
                  ? 'bg-sky-500 text-slate-950'
                  : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
              }`}
            >
              {d.name}
            </button>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-3 text-xs text-slate-300">
          {/* Basemap Switcher */}
          <div className="flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-950 p-0.5">
            <Globe className="ml-1.5 h-3.5 w-3.5 text-sky-400" />
            {(Object.keys(BASEMAPS) as BasemapMode[]).map((mode) => (
              <button
                key={mode}
                onClick={() => setBasemap(mode)}
                className={`rounded-md px-2.5 py-1 text-[11px] font-medium transition ${
                  basemap === mode ? 'bg-sky-500 text-slate-950 font-semibold' : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                {BASEMAPS[mode].label}
              </button>
            ))}
          </div>

          <label className="flex cursor-pointer items-center gap-2">
            <input
              type="checkbox"
              checked={showRivers}
              onChange={(e) => setShowRivers(e.target.checked)}
              className="rounded border-slate-600 bg-slate-800 text-sky-500"
            />
            <Layers className="h-3.5 w-3.5 text-sky-400" />
            <span>Rivers</span>
          </label>
          {layer && (
            <span className="font-mono text-slate-400">
              {layer.count} grids · {layer.observation_date}
            </span>
          )}
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-4 text-xs text-red-200">{error}</div>
      )}

      {/* Map + Inspector */}
      <div className="grid gap-4 lg:grid-cols-3">
        <div
          className={`relative overflow-hidden rounded-2xl border border-slate-800 bg-slate-900 lg:col-span-2 ${
            activeBasemap.className || ''
          }`}
        >
          {loading && (
            <div className="absolute inset-0 z-[500] flex items-center justify-center bg-slate-950/60 backdrop-blur-sm">
              <div className="flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-900 px-4 py-2 text-xs text-sky-300">
                <Loader2 className="h-4 w-4 animate-spin" /> Loading Hanoi GIS grid cells...
              </div>
            </div>
          )}

          <div className="h-[580px] w-full">
            <MapContainer
              center={[21.003, 105.838]}
              zoom={13}
              style={{ height: '100%', width: '100%' }}
              scrollWheelZoom
            >
              <TileLayer
                key={basemap}
                attribution={activeBasemap.attribution}
                url={activeBasemap.url}
                maxZoom={19}
              />

              {layer && layer.features.length > 0 && (
                <GeoJSON
                  key={`${districtFilter}-${selectedDate}-${layer.count}`}
                  data={layer as any}
                  style={(feature: any) => {
                    const p: GridProperties = feature.properties
                    const isSelected = selectedCell?.grid_id === p.grid_id
                    return {
                      fillColor: p.risk_color,
                      fillOpacity: isSelected ? 0.82 : 0.52,
                      color: isSelected ? '#ffffff' : '#0f172a',
                      weight: isSelected ? 2.5 : 0.9,
                    }
                  }}
                  onEachFeature={(feature: any, leafletLayer) => {
                    const p: GridProperties = feature.properties
                    leafletLayer.bindTooltip(
                      `<div style="font-size:11px"><strong>${p.grid_id}</strong> (${p.district_name})<br/>Susceptibility: <b>${(
                        p.flood_probability * 100
                      ).toFixed(1)}%</b> (${p.risk_level})<br/>Elev: ${p.elevation}m · 3d Rain: ${p.rainfall_3d}mm</div>`,
                      { sticky: true }
                    )
                    leafletLayer.on('click', () => handleSelectCell(p))
                  }}
                />
              )}

              {showRivers && rivers && (
                <GeoJSON
                  key="rivers-overlay"
                  data={rivers as any}
                  style={() => ({
                    color: '#0284c7',
                    weight: 3,
                    opacity: 0.9,
                  })}
                />
              )}
            </MapContainer>
          </div>

          {/* Floating Legend */}
          <div className="absolute bottom-4 left-4 z-[400] rounded-xl border border-slate-700/80 bg-slate-950/90 p-3 text-[11px] shadow-lg backdrop-blur">
            <div className="mb-1.5 font-semibold text-slate-200">Susceptibility Probability</div>
            <div className="space-y-1 text-slate-300">
              {[
                { label: 'Very High (≥ 80%)', color: '#ef4444' },
                { label: 'High (60–80%)', color: '#f97316' },
                { label: 'Moderate (40–60%)', color: '#f59e0b' },
                { label: 'Low (20–40%)', color: '#84cc16' },
                { label: 'Very Low (< 20%)', color: '#10b981' },
              ].map((item) => (
                <div key={item.label} className="flex items-center gap-2">
                  <span className="h-2.5 w-2.5 rounded-sm" style={{ backgroundColor: item.color }} />
                  <span>{item.label}</span>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Cell Inspector + Real-time SHAP Panel */}
        <div className="flex flex-col rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
          {!selectedCell ? (
            <div className="flex flex-1 flex-col items-center justify-center text-center">
              <Sparkles className="h-8 w-8 text-sky-400/70" />
              <h3 className="mt-3 text-sm font-semibold text-white">Inspect Any Grid Cell</h3>
              <p className="mt-1 max-w-xs text-xs text-slate-400">
                Click any 600 m cell on the Hanoi map to run live XGBoost inference and generate its local SHAP
                feature explanation.
              </p>
            </div>
          ) : (
            <div className="space-y-4">
              <div className="flex items-start justify-between">
                <div>
                  <div className="font-mono text-sm font-bold text-sky-300">{selectedCell.grid_id}</div>
                  <div className="text-xs text-slate-400">
                    {selectedCell.district_name} · ({selectedCell.latitude.toFixed(4)}°N,{' '}
                    {selectedCell.longitude.toFixed(4)}°E)
                  </div>
                </div>
                <button
                  onClick={() => {
                    setSelectedCell(null)
                    setCellPrediction(null)
                  }}
                  className="rounded-lg p-1 text-slate-400 hover:bg-slate-800 hover:text-white"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>

              <div className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-950/70 p-3.5">
                <div>
                  <div className="text-[11px] uppercase tracking-wider text-slate-400">Susceptibility Score</div>
                  <div className="font-mono text-2xl font-bold text-white">
                    {((cellPrediction?.flood_probability ?? selectedCell.flood_probability) * 100).toFixed(1)}%
                  </div>
                </div>
                <RiskBadge level={cellPrediction?.risk_level ?? selectedCell.risk_level} size="md" />
              </div>

              {/* Environmental Features Grid */}
              <div className="grid grid-cols-2 gap-2 text-xs">
                {[
                  ['Elevation', `${selectedCell.elevation} m`],
                  ['Slope', `${selectedCell.slope}°`],
                  ['Dist. to River', `${selectedCell.distance_to_river} m`],
                  ['Impervious', `${(selectedCell.impervious_ratio * 100).toFixed(0)}%`],
                  ['Rainfall 1d', `${selectedCell.rainfall_1d} mm`],
                  ['Rainfall 3d', `${selectedCell.rainfall_3d} mm`],
                  ['Rainfall 7d', `${selectedCell.rainfall_7d} mm`],
                  ['Sentinel-1 VV Δ', `${selectedCell.sar_vv_change} dB`],
                ].map(([k, v]) => (
                  <div key={k} className="rounded-lg border border-slate-800/80 bg-slate-950/50 px-2.5 py-2">
                    <div className="text-[10px] text-slate-400">{k}</div>
                    <div className="font-mono font-semibold text-slate-100">{v}</div>
                  </div>
                ))}
              </div>

              {/* Live SHAP Attribution */}
              <div>
                <div className="mb-1 flex items-center justify-between">
                  <h4 className="text-xs font-semibold text-white">Local SHAP Feature Attribution</h4>
                  {cellPrediction?.prediction_id && (
                    <span className="font-mono text-[10px] text-emerald-400">
                      Saved #{cellPrediction.prediction_id}
                    </span>
                  )}
                </div>
                {explaining ? (
                  <div className="flex h-52 items-center justify-center text-xs text-slate-400">
                    <Loader2 className="mr-2 h-4 w-4 animate-spin text-sky-400" /> Computing SHAP attributions...
                  </div>
                ) : cellPrediction ? (
                  <>
                    <ShapWaterfallChart contributions={cellPrediction.shap_explanation.top_contributions} height={225} />
                    <p className="mt-1 text-[10px] leading-relaxed text-slate-500">
                      Orange bars increase susceptibility log-odds; blue bars decrease it. Associative model
                      attribution, not direct physical causation.
                    </p>
                  </>
                ) : null}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
