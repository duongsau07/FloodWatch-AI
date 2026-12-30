"""FastAPI entrypoint for FloodWatch AI."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.routes import analytics, areas, predictions, rainfall
from backend.app.core.config import get_settings
from backend.app.core.database import SessionLocal, init_db
from backend.app.core.logging_config import configure_logging
from backend.app.ml.inference import inference_engine
from backend.app.services.seed_service import seed_database_if_empty


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    configure_logging(settings.log_level)
    init_db()
    inference_engine.load()
    db = SessionLocal()
    try:
        seed_database_if_empty(db)
    finally:
        db.close()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="FloodWatch AI – Geospatial Flood Susceptibility API",
        version="1.0.0",
        description=(
            "REST API for grid-level flood susceptibility assessment across selected districts in Hanoi. "
            "Combines environmental/terrain/satellite features with XGBoost inference and SHAP explainability."
        ),
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(analytics.router)
    app.include_router(areas.router)
    app.include_router(rainfall.router)
    app.include_router(predictions.router)

    @app.get("/")
    def root():
        return {
            "service": "FloodWatch AI API",
            "version": "1.0.0",
            "prediction_type": "susceptibility",
            "docs": "/docs",
            "health": "/api/health",
        }

    return app


app = create_app()
