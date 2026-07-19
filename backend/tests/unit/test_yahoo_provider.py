"""Tests for the Yahoo provider's exchange-suffix fallback.

Bare tickers like "RELIANCE" 404 against Yahoo's chart API — only the
suffixed form ("RELIANCE.NS") resolves. These tests exercise the fallback
that retries NSE then BSE before giving up, using a mocked transport so no
real network call is made.
"""

from __future__ import annotations

import httpx
import pytest

from swingscan.constants import Timeframe
from swingscan.providers.base import FetchRequest, ProviderUnavailable
from swingscan.providers.yahoo import YahooProvider


def _chart_payload(bars: int = 5) -> dict:
    timestamps = [1_700_000_000 + i * 86_400 for i in range(bars)]
    values = [100.0 + i for i in range(bars)]
    return {
        "chart": {
            "result": [
                {
                    "timestamp": timestamps,
                    "indicators": {
                        "quote": [
                            {
                                "open": values,
                                "high": [v + 1 for v in values],
                                "low": [v - 1 for v in values],
                                "close": values,
                                "volume": [1_000] * bars,
                            }
                        ]
                    },
                }
            ]
        }
    }


def _client_for(responder) -> httpx.AsyncClient:
    transport = httpx.MockTransport(responder)
    return httpx.AsyncClient(transport=transport)


async def test_bare_ticker_falls_back_to_ns_suffix() -> None:
    requested_symbols: list[str] = []

    def responder(request: httpx.Request) -> httpx.Response:
        symbol = request.url.path.rsplit("/", 1)[-1]
        requested_symbols.append(symbol)
        if symbol == "RELIANCE.NS":
            return httpx.Response(200, json=_chart_payload())
        return httpx.Response(404, json={"chart": {"error": "Not Found"}})

    provider = YahooProvider(client=_client_for(responder))
    frame = await provider.fetch(FetchRequest(ticker="RELIANCE", timeframe=Timeframe.D1))

    assert not frame.is_empty()
    assert requested_symbols == ["RELIANCE", "RELIANCE.NS"]


async def test_bare_ticker_falls_back_to_bo_suffix_after_ns() -> None:
    requested_symbols: list[str] = []

    def responder(request: httpx.Request) -> httpx.Response:
        symbol = request.url.path.rsplit("/", 1)[-1]
        requested_symbols.append(symbol)
        if symbol == "OBSCURE.BO":
            return httpx.Response(200, json=_chart_payload())
        return httpx.Response(404, json={"chart": {"error": "Not Found"}})

    provider = YahooProvider(client=_client_for(responder))
    frame = await provider.fetch(FetchRequest(ticker="OBSCURE", timeframe=Timeframe.D1))

    assert not frame.is_empty()
    assert requested_symbols == ["OBSCURE", "OBSCURE.NS", "OBSCURE.BO"]


async def test_already_suffixed_ticker_is_not_retried() -> None:
    requested_symbols: list[str] = []

    def responder(request: httpx.Request) -> httpx.Response:
        requested_symbols.append(request.url.path.rsplit("/", 1)[-1])
        return httpx.Response(404, json={"chart": {"error": "Not Found"}})

    provider = YahooProvider(client=_client_for(responder))
    with pytest.raises(ProviderUnavailable):
        await provider.fetch(FetchRequest(ticker="AAPL.NASDAQ", timeframe=Timeframe.D1))

    assert requested_symbols == ["AAPL.NASDAQ"]


async def test_all_candidates_404_raises_with_tried_symbols() -> None:
    def responder(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, json={"chart": {"error": "Not Found"}})

    provider = YahooProvider(client=_client_for(responder))
    with pytest.raises(ProviderUnavailable, match="NOPE.*NOPE.NS.*NOPE.BO"):
        await provider.fetch(FetchRequest(ticker="NOPE", timeframe=Timeframe.D1))


async def test_us_ticker_resolves_on_first_try() -> None:
    requested_symbols: list[str] = []

    def responder(request: httpx.Request) -> httpx.Response:
        requested_symbols.append(request.url.path.rsplit("/", 1)[-1])
        return httpx.Response(200, json=_chart_payload())

    provider = YahooProvider(client=_client_for(responder))
    frame = await provider.fetch(FetchRequest(ticker="AAPL", timeframe=Timeframe.D1))

    assert not frame.is_empty()
    assert requested_symbols == ["AAPL"]
