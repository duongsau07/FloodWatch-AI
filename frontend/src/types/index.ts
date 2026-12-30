export type RiskLevel = 'VERY_LOW' | 'LOW' | 'MODERATE' | 'HIGH' | 'VERY_HIGH'

export interface ShapContribution {
  feature: string
  feature_value: number
  shap_value: number
  direction: 'increases_susceptibility' | 'decreases_susceptibility' | string
}

export interface ShapExplanation {
  base_value_log_odds: number
  top_contributions: ShapContribution[]
  scientific_note: string
}

export interface PredictionResult {
  prediction_id?: number | null
  id?: number
  grid_id: string
  district_code?: string | null
  district_name?: string | null
  model_version: string
  model_name?: string
  flood_probability: number
  decision_threshold?: number
  above_threshold?: boolean
  risk_level: RiskLevel
  risk_color?: string
  prediction_type: string
  observation_date: string
  data_timestamp: string
  created_at?: string | null
  features: Record<string, number>
  shap_explanation: ShapExplanation
  scientific_disclaimer?: string
}

export interface GridProperties {
  grid_id: string
  district_code: string
  district_name: string
  latitude: number
  longitude: number
  cell_area_km2: number
  elevation: number
  slope: number
  relative_elevation: number
  distance_to_river: number
  impervious_ratio: number
  rainfall_1d: number
  rainfall_3d: number
  rainfall_7d: number
  rainfall_max_7d: number
  ndwi: number | null
  sar_vv_change: number
  observation_date: string
  event_id: string | null
  flood_probability: number
  risk_level: RiskLevel
  risk_color: string
  prediction_type: string
}

export interface GridFeature {
  type: 'Feature'
  id: string
  geometry: GeoJSON.Polygon
  properties: GridProperties
}

export interface GridLayerResponse {
  observation_date: string
  count: number
  model_version: string
  prediction_type: string
  type: 'FeatureCollection'
  features: GridFeature[]
  items: GridProperties[]
}

export interface DistrictBreakdown {
  district_code: string
  district_name: string
  grid_count: number
  high_or_very_high_count: number
  high_risk_share_pct: number
  mean_susceptibility: number
  mean_rainfall_3d_mm: number
}

export interface DataSourceItem {
  id: number
  name: string
  role: string
  native_resolution: string
  license: string
  status: string
  url: string
  last_updated_at: string | null
}

export interface AnalyticsSummary {
  observation_date: string
  study_areas_count: number
  total_grid_cells: number
  high_risk_cells: number
  mean_susceptibility: number
  total_events_cataloged: number
  saved_predictions_count: number
  active_model_version: string
  prediction_type: string
  data_quality_passed: boolean
  risk_distribution: { risk_level: RiskLevel; count: number }[]
  district_breakdown: DistrictBreakdown[]
  data_sources: DataSourceItem[]
  scientific_disclaimer: string
}

export interface FloodEventItem {
  event_id: string
  name: string
  event_date: string
  severity: string
  peak_rain_1d_mm: number
  peak_rain_3d_mm: number
  peak_rain_7d_mm: number
  source: string
  is_flood_event: boolean
  split_role: string
  label_stats: {
    flooded_cells: number
    non_flooded_cells: number
    uncertain_null_cells: number
  }
}

export interface RainfallResponse {
  district_code: string
  granularity: 'daily' | 'monthly'
  start_date: string
  end_date: string
  count: number
  summary: {
    total_rainfall_mm?: number
    max_1d_mm?: number
    max_3d_mm?: number
    max_7d_mm?: number
    mean_daily_mm?: number
    heavy_rain_days_gt_50mm?: number
    source?: string
    native_resolution_deg?: number
  }
  series: Record<string, string | number>[]
}

export interface ModelRegistryResponse {
  active_version: string
  threshold_config: {
    optimal_f1_threshold: number
    recall_priority_threshold: number
    selection_basis: string
    risk_tiers: { level: RiskLevel; min_prob: number; max_prob: number; color: string }[]
  }
  evaluation_metrics: {
    dataset_summary: Record<string, any>
    temporal_test: Record<string, any>
    spatial_lodo_cv: {
      strategy: string
      overall: Record<string, any>
      per_district_xgboost: Record<string, any>
    }
  }
  shap_global_importance: { feature: string; mean_abs_shap: number }[]
  models: {
    version: string
    model_name: string
    active_model: string
    is_active: boolean
    threshold: number
    pr_auc: number
    roc_auc: number
    f1_score: number
    recall: number
    precision: number
    trained_at: string
  }[]
}

export type PageTab = 'dashboard' | 'map' | 'rainfall' | 'scenario' | 'history' | 'admin'
