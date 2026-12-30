-- PostgreSQL + PostGIS initialization script for FloodWatch AI
-- Executed automatically on container startup via docker-entrypoint-initdb.d

CREATE EXTENSION IF NOT EXISTS postgis;

-- PostGIS spatial helper view / index template applied once ORM tables are created.
-- Example spatial index commands for production PostGIS geometry columns:
-- ALTER TABLE study_areas ADD COLUMN IF NOT EXISTS geom geometry(Polygon, 4326);
-- ALTER TABLE grid_cells ADD COLUMN IF NOT EXISTS geom geometry(Polygon, 4326);
-- CREATE INDEX IF NOT EXISTS idx_study_areas_geom ON study_areas USING GIST (geom);
-- CREATE INDEX IF NOT EXISTS idx_grid_cells_geom ON grid_cells USING GIST (geom);
