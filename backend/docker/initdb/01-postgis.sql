-- Enable PostGIS on the artq database at first container init.
-- Runs automatically via /docker-entrypoint-initdb.d (postgis/postgis image).
CREATE EXTENSION IF NOT EXISTS postgis;
