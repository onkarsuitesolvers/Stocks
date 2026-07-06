"""Ingestion pipeline: provider payloads → clean, adjusted OHLCV.

Structural/sanity validation lives in the OHLCV domain type; this package adds
corporate-action adjustment and higher-level quality checks (gaps, staleness).
"""

from __future__ import annotations
