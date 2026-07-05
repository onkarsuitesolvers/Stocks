"""Tests for shared constants and enums."""

from __future__ import annotations

from swingscan.constants import (
    EMA_PERIODS,
    SCORE_DIMENSIONS,
    Bias,
    ScannerCategory,
    Timeframe,
)


def test_timeframe_intraday_classification() -> None:
    assert Timeframe.M15.is_intraday is True
    assert Timeframe.H4.is_intraday is True
    assert Timeframe.D1.is_intraday is False
    assert Timeframe.W1.is_intraday is False


def test_timeframe_values() -> None:
    assert Timeframe.D1.value == "1d"
    assert Timeframe.MO1.value == "1M"


def test_ema_periods_are_ascending_and_unique() -> None:
    assert list(EMA_PERIODS) == sorted(EMA_PERIODS)
    assert len(EMA_PERIODS) == len(set(EMA_PERIODS))


def test_score_dimensions_count() -> None:
    # Seven dimensions per docs/05 scoring section.
    assert len(SCORE_DIMENSIONS) == 7


def test_bias_and_category_enums() -> None:
    assert Bias.LONG.value == "long"
    assert ScannerCategory.PATTERN.value == "pattern"
