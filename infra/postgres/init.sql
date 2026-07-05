-- Database initialization for SwingScan.
-- Runs once on first container start (via docker-entrypoint-initdb.d).
-- Enables the extensions the schema in docs/02-database-schema.md relies on.

-- TimescaleDB for OHLCV hypertables and continuous aggregates.
CREATE EXTENSION IF NOT EXISTS timescaledb;

-- Case-insensitive text for emails and tickers.
CREATE EXTENSION IF NOT EXISTS citext;

-- UUID generation and trigram search for symbol lookup.
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- btree_gin helps composite indexes mixing scalar and array/jsonb columns.
CREATE EXTENSION IF NOT EXISTS btree_gin;
