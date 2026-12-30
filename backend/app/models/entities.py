"""SQLAlchemy ORM entities covering all 10 tables defined in Section VI."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.core.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class StudyArea(Base):
    __tablename__ = "study_areas"

    code: Mapped[str] = mapped_column(String(16), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    name_en: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    geometry_geojson: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    grids: Mapped[list["GridCell"]] = relationship(back_populates="study_area", cascade="all, delete-orphan")


class GridCell(Base):
    __tablename__ = "grid_cells"

    grid_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    area_code: Mapped[str] = mapped_column(String(16), ForeignKey("study_areas.code"), index=True, nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False, index=True)
    longitude: Mapped[float] = mapped_column(Float, nullable=False, index=True)
    cell_area_km2: Mapped[float] = mapped_column(Float, nullable=False)
    elevation: Mapped[float] = mapped_column(Float, nullable=False)
    slope: Mapped[float] = mapped_column(Float, nullable=False)
    relative_elevation: Mapped[float] = mapped_column(Float, nullable=False)
    distance_to_river: Mapped[float] = mapped_column(Float, nullable=False)
    impervious_ratio: Mapped[float] = mapped_column(Float, nullable=False)
    geometry_geojson: Mapped[str] = mapped_column(Text, nullable=False)

    study_area: Mapped["StudyArea"] = relationship(back_populates="grids")
    environmental_records: Mapped[list["EnvironmentalData"]] = relationship(back_populates="grid_cell")
    flood_labels: Mapped[list["FloodLabel"]] = relationship(back_populates="grid_cell")
    predictions: Mapped[list["Prediction"]] = relationship(back_populates="grid_cell")


class DataSource(Base):
    __tablename__ = "data_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(160), unique=True, nullable=False)
    role: Mapped[str] = mapped_column(String(240), nullable=False)
    native_resolution: Mapped[str] = mapped_column(String(80), nullable=False)
    url: Mapped[str] = mapped_column(String(300), nullable=False)
    license: Mapped[str] = mapped_column(String(120), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE")
    last_updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class EnvironmentalData(Base):
    __tablename__ = "environmental_data"
    __table_args__ = (
        UniqueConstraint("grid_id", "observation_date", name="uq_env_grid_date"),
        Index("ix_env_date_grid", "observation_date", "grid_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    grid_id: Mapped[str] = mapped_column(String(32), ForeignKey("grid_cells.grid_id"), nullable=False)
    data_source_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("data_sources.id"), nullable=True)
    observation_date: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    event_id: Mapped[str | None] = mapped_column(String(40), ForeignKey("flood_events.event_id"), nullable=True)
    rainfall_1d: Mapped[float] = mapped_column(Float, nullable=False)
    rainfall_3d: Mapped[float] = mapped_column(Float, nullable=False)
    rainfall_7d: Mapped[float] = mapped_column(Float, nullable=False)
    rainfall_mean_7d: Mapped[float] = mapped_column(Float, nullable=False)
    rainfall_max_7d: Mapped[float] = mapped_column(Float, nullable=False)
    ndwi: Mapped[float | None] = mapped_column(Float, nullable=True)
    sar_vv_change: Mapped[float] = mapped_column(Float, nullable=False)
    topographic_wetness_proxy: Mapped[float] = mapped_column(Float, nullable=False)
    rain_intensity_ratio: Mapped[float] = mapped_column(Float, nullable=False)
    drainage_stress_index: Mapped[float] = mapped_column(Float, nullable=False)

    grid_cell: Mapped["GridCell"] = relationship(back_populates="environmental_records")


class FloodEvent(Base):
    __tablename__ = "flood_events"

    event_id: Mapped[str] = mapped_column(String(40), primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    event_date: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(24), nullable=False)
    peak_rain_1d_mm: Mapped[float] = mapped_column(Float, nullable=False)
    peak_rain_3d_mm: Mapped[float] = mapped_column(Float, nullable=False)
    peak_rain_7d_mm: Mapped[float] = mapped_column(Float, nullable=False)
    source: Mapped[str] = mapped_column(String(240), nullable=False)
    is_flood_event: Mapped[bool] = mapped_column(Boolean, default=True)
    split_role: Mapped[str] = mapped_column(String(16), default="train")

    labels: Mapped[list["FloodLabel"]] = relationship(back_populates="event")


class FloodLabel(Base):
    __tablename__ = "flood_labels"
    __table_args__ = (UniqueConstraint("grid_id", "event_id", name="uq_label_grid_event"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    grid_id: Mapped[str] = mapped_column(String(32), ForeignKey("grid_cells.grid_id"), nullable=False, index=True)
    event_id: Mapped[str] = mapped_column(String(40), ForeignKey("flood_events.event_id"), nullable=False, index=True)
    flood_label: Mapped[int | None] = mapped_column(Integer, nullable=True)  # NULL preserved for uncertain cells
    label_confidence: Mapped[str] = mapped_column(String(24), nullable=False)
    label_method: Mapped[str] = mapped_column(String(120), nullable=False)

    grid_cell: Mapped["GridCell"] = relationship(back_populates="flood_labels")
    event: Mapped["FloodEvent"] = relationship(back_populates="labels")


class ModelVersion(Base):
    __tablename__ = "model_versions"

    version: Mapped[str] = mapped_column(String(32), primary_key=True)
    model_name: Mapped[str] = mapped_column(String(160), nullable=False)
    active_model: Mapped[str] = mapped_column(String(64), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    threshold: Mapped[float] = mapped_column(Float, nullable=False)
    pr_auc: Mapped[float] = mapped_column(Float, nullable=False)
    roc_auc: Mapped[float] = mapped_column(Float, nullable=False)
    f1_score: Mapped[float] = mapped_column(Float, nullable=False)
    recall: Mapped[float] = mapped_column(Float, nullable=False)
    precision: Mapped[float] = mapped_column(Float, nullable=False)
    trained_at: Mapped[str] = mapped_column(String(64), nullable=False)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")

    predictions: Mapped[list["Prediction"]] = relationship(back_populates="model_version_ref")


class Prediction(Base):
    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    grid_id: Mapped[str] = mapped_column(String(32), ForeignKey("grid_cells.grid_id"), nullable=False, index=True)
    model_version: Mapped[str] = mapped_column(String(32), ForeignKey("model_versions.version"), nullable=False)
    observation_date: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    flood_probability: Mapped[float] = mapped_column(Float, nullable=False)
    risk_level: Mapped[str] = mapped_column(String(24), nullable=False, index=True)
    prediction_type: Mapped[str] = mapped_column(String(32), default="susceptibility")
    input_features_json: Mapped[str] = mapped_column(Text, nullable=False)
    shap_explanation_json: Mapped[str] = mapped_column(Text, nullable=False)
    data_timestamp: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, index=True)

    grid_cell: Mapped["GridCell"] = relationship(back_populates="predictions")
    model_version_ref: Mapped["ModelVersion"] = relationship(back_populates="predictions")


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(160), unique=True, nullable=False)
    role: Mapped[str] = mapped_column(String(32), default="analyst")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class SystemLog(Base):
    __tablename__ = "system_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    component: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    level: Mapped[str] = mapped_column(String(16), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    details_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, index=True)
