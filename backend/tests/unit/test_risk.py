"""Tests for the risk management module."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from swingscan.constants import Bias, ScannerCategory, Timeframe
from swingscan.domain.signals import Level, Levels, Signal
from swingscan.risk import (
    atr_stop,
    chandelier_stop,
    reward_risk_ratios,
    size_position,
    structure_stop,
    trailing_stop,
)


def _signal(entry: float, stop: float, targets: list[float], bias: Bias = Bias.LONG) -> Signal:
    risk = abs(entry - stop)
    target_levels = tuple(
        Level("target", p, seq=i, rr=(abs(p - entry) / risk if risk else None))
        for i, p in enumerate(targets, start=1)
    )
    return Signal(
        symbol="T",
        scanner_id="s",
        category=ScannerCategory.PATTERN,
        bias=bias,
        timeframe=Timeframe.D1,
        detected_at=pd.Timestamp("2024-01-01", tz="UTC"),
        confidence=0.6,
        levels=Levels(Level("entry", entry), Level("stop", stop), target_levels),
    )


def test_size_position_risks_the_budget() -> None:
    sig = _signal(100.0, 95.0, [110, 120])
    plan = size_position(sig, account_equity=100_000, risk_per_trade_pct=1.0)
    # Risk 1% of 100k = 1000; risk/share = 5 → 200 shares.
    assert plan.shares == 200
    assert plan.cash_at_risk == pytest.approx(1000.0)
    assert plan.risk_pct_of_equity == pytest.approx(1.0)


def test_size_position_concentration_cap() -> None:
    # Tiny stop distance would imply a huge position; cap at max_position_pct.
    sig = _signal(100.0, 99.9, [110])
    plan = size_position(
        sig, account_equity=100_000, risk_per_trade_pct=5.0, max_position_pct=25.0
    )
    assert plan.position_value <= 25_000 + 1e-6


def test_size_position_rejects_bad_inputs() -> None:
    sig = _signal(100.0, 100.0, [110])  # zero risk
    with pytest.raises(ValueError, match="differ"):
        size_position(sig, account_equity=100_000)
    good = _signal(100.0, 95.0, [110])
    with pytest.raises(ValueError, match="account_equity"):
        size_position(good, account_equity=0)


def test_atr_and_structure_stops_sides() -> None:
    assert atr_stop(100, 2, bias=Bias.LONG, multiple=2) == pytest.approx(96)
    assert atr_stop(100, 2, bias=Bias.SHORT, multiple=2) == pytest.approx(104)
    assert structure_stop(90, 2, bias=Bias.LONG) == pytest.approx(89)
    assert structure_stop(110, 2, bias=Bias.SHORT) == pytest.approx(111)


def test_chandelier_stop() -> None:
    idx = pd.date_range("2024-01-01", periods=30, freq="B", tz="UTC")
    high = pd.Series(np.linspace(100, 130, 30), index=idx)
    low = high - 2
    stop = chandelier_stop(high, low, atr=2.0, bias=Bias.LONG, lookback=22, multiple=3.0)
    assert stop == pytest.approx(float(high.tail(22).max()) - 6.0)


def test_trailing_stop_only_ratchets() -> None:
    # Long: stop rises with price, never falls.
    s1 = trailing_stop(90.0, price=100.0, atr=2.0, bias=Bias.LONG, multiple=2.0)
    assert s1 == pytest.approx(96.0)
    s2 = trailing_stop(96.0, price=98.0, atr=2.0, bias=Bias.LONG, multiple=2.0)
    assert s2 == pytest.approx(96.0)  # would be 94 → keeps 96


def test_reward_risk_ratios() -> None:
    sig = _signal(100.0, 95.0, [110, 120, 130])
    rrs = reward_risk_ratios(sig)
    assert rrs[1] == pytest.approx(2.0)
    assert rrs[2] == pytest.approx(4.0)
    assert rrs[3] == pytest.approx(6.0)
