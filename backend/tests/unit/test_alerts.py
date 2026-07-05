"""Tests for the alerts engine."""

from __future__ import annotations

import pandas as pd

from swingscan.alerts import AlertDispatcher, AlertRule, Throttle, evaluate_filter
from swingscan.alerts.channels import CollectorChannel
from swingscan.constants import Bias, ScannerCategory, Timeframe
from swingscan.domain.signals import Level, Levels, PatternMatch, Signal, SignalScore


def _signal(symbol: str, scanner: str, score: int, bias: Bias = Bias.LONG) -> Signal:
    sig = Signal(
        symbol=symbol,
        scanner_id=scanner,
        category=ScannerCategory.PATTERN,
        bias=bias,
        timeframe=Timeframe.D1,
        detected_at=pd.Timestamp("2024-01-01", tz="UTC"),
        confidence=0.7,
        levels=Levels(Level("entry", 100), Level("stop", 95), (Level("target", 110, seq=1),)),
        patterns=[PatternMatch("double_bottom", 0.8)],
        narrative_short=f"{symbol} setup",
    )
    sig.score = SignalScore(70, 70, 80, 70, 70, 70, 70, score)
    return sig


def test_filter_matches_and_rejects() -> None:
    sig = _signal("TCS", "double_bottom", 85)
    assert evaluate_filter({"min_composite_score": 80}, sig)
    assert not evaluate_filter({"min_composite_score": 90}, sig)
    assert evaluate_filter({"bias": "long"}, sig)
    assert not evaluate_filter({"bias": "short"}, sig)
    assert evaluate_filter({"scanner_id_in": ["double_bottom", "x"]}, sig)
    assert not evaluate_filter({"scanner_id_not_in": ["double_bottom"]}, sig)
    assert evaluate_filter({"patterns_in": ["double_bottom"]}, sig)
    assert not evaluate_filter({"patterns_in": ["cup_handle"]}, sig)
    assert not evaluate_filter({"symbols_not_in": ["TCS"]}, sig)


def test_throttle_suppresses_within_window() -> None:
    clock = {"t": 0.0}
    throttle = Throttle(window_seconds=60, clock=lambda: clock["t"])
    assert throttle.allow("k") is True
    assert throttle.allow("k") is False  # immediately again
    clock["t"] = 61.0
    assert throttle.allow("k") is True  # window passed


async def test_dispatcher_delivers_matches() -> None:
    collector = CollectorChannel()
    rule = AlertRule(
        id="r1",
        filter={"min_composite_score": 80, "bias": "long"},
        channels=["collector"],
    )
    dispatcher = AlertDispatcher(channels={"collector": collector}, rules=[rule])
    signals = [_signal("TCS", "double_bottom", 85), _signal("X", "y", 50)]
    records = await dispatcher.dispatch(signals)
    sent = [r for r in records if r.status == "sent"]
    assert len(sent) == 1
    assert len(collector.messages) == 1
    assert collector.messages[0].signal.symbol == "TCS"


async def test_dispatcher_throttles_repeats() -> None:
    collector = CollectorChannel()
    clock = {"t": 0.0}
    dispatcher = AlertDispatcher(
        channels={"collector": collector},
        rules=[AlertRule("r1", {"min_composite_score": 80}, ["collector"])],
        throttle=Throttle(3600, clock=lambda: clock["t"]),
    )
    sig = _signal("TCS", "double_bottom", 85)
    await dispatcher.dispatch([sig])
    records = await dispatcher.dispatch([sig])  # same signal again
    assert any(r.status == "suppressed" for r in records)
    assert len(collector.messages) == 1


async def test_dispatcher_unknown_channel_fails_gracefully() -> None:
    dispatcher = AlertDispatcher(
        channels={},
        rules=[AlertRule("r1", {"min_composite_score": 0}, ["telegram"])],
    )
    records = await dispatcher.dispatch([_signal("TCS", "x", 90)])
    assert records[0].status == "failed"
