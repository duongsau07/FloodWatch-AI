import axios from 'axios'
import type {
  AnalyticsSummary,
  FloodEventItem,
  GridLayerResponse,
  ModelRegistryResponse,
  PredictionResult,
  RainfallResponse,
} from '../types'

const baseURL = import.meta.env.VITE_API_BASE_URL || ''

export const api = axios.create({
  baseURL,
  timeout: 15000,
})

export async function fetchAnalyticsSummary(observationDate?: string): Promise<AnalyticsSummary> {
  const { data } = await api.get<AnalyticsSummary>('/api/analytics/summary', {
    params: observationDate ? { observation_date: observationDate } : undefined,
  })
  return data
}

export async function fetchGrids(params: {
  district_code?: string
  observation_date?: string
  include_geometry?: boolean
}): Promise<GridLayerResponse> {
  const { data } = await api.get<GridLayerResponse>('/api/grids', { params })
  return data
}

export async function fetchRivers(): Promise<GeoJSON.FeatureCollection> {
  const { data } = await api.get<GeoJSON.FeatureCollection>('/api/rivers')
  return data
}

export async function fetchFloodEvents(): Promise<{ count: number; events: FloodEventItem[] }> {
  const { data } = await api.get<{ count: number; events: FloodEventItem[] }>('/api/flood/events')
  return data
}

export async function fetchRainfall(params: {
  district_code: string
  start_date: string
  end_date: string
  granularity: 'daily' | 'monthly'
}): Promise<RainfallResponse> {
  const { data } = await api.get<RainfallResponse>('/api/rainfall', { params })
  return data
}

export async function runPredict(payload: {
  grid_id?: string
  observation_date?: string
  features?: Record<string, number>
  persist?: boolean
}): Promise<PredictionResult> {
  const { data } = await api.post<PredictionResult>('/api/predict', payload)
  return data
}

export async function fetchPredictions(params?: {
  district_code?: string
  risk_level?: string
  limit?: number
}): Promise<{ total: number; predictions: any[] }> {
  const { data } = await api.get('/api/predictions', { params })
  return data
}

export async function fetchPredictionDetail(id: number): Promise<PredictionResult> {
  const { data } = await api.get<PredictionResult>(`/api/predictions/${id}`)
  return data
}

export async function fetchModels(): Promise<ModelRegistryResponse> {
  const { data } = await api.get<ModelRegistryResponse>('/api/models')
  return data
}

export async function fetchAdminSources(): Promise<{ sources: any[]; pipeline_logs: any[] }> {
  const { data } = await api.get('/api/admin/sources')
  return data
}
