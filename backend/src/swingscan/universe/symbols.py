"""Curated symbol universe for cross-market scanning.

The platform's scanners and analysis views operate on one ticker at a time —
fetched live from whichever provider the caller names. Features that need to
sweep *many* symbols at once (pattern scanning across a market, sector
rotation ranking, the stock-picker dropdown) need a starting list of what to
sweep. This module is that list: a hand-curated set of liquid NSE large-caps
(plus a few US mega-caps for variety) grouped by sector.

It is deliberately static rather than fetched from an external symbol-master
API — no such API is wired up, and a small curated list is enough to power a
meaningful demo universe. Extend ``UNIVERSE`` as needed; nothing else in the
codebase assumes a fixed size.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class UniverseSymbol:
    symbol: str
    name: str
    sector: str


UNIVERSE: tuple[UniverseSymbol, ...] = (
    # Information Technology
    UniverseSymbol("TCS.NS", "Tata Consultancy Services", "Information Technology"),
    UniverseSymbol("INFY.NS", "Infosys", "Information Technology"),
    UniverseSymbol("HCLTECH.NS", "HCL Technologies", "Information Technology"),
    UniverseSymbol("WIPRO.NS", "Wipro", "Information Technology"),
    UniverseSymbol("TECHM.NS", "Tech Mahindra", "Information Technology"),
    UniverseSymbol("LTIM.NS", "LTIMindtree", "Information Technology"),
    # Banking & Financials
    UniverseSymbol("HDFCBANK.NS", "HDFC Bank", "Banking & Financials"),
    UniverseSymbol("ICICIBANK.NS", "ICICI Bank", "Banking & Financials"),
    UniverseSymbol("KOTAKBANK.NS", "Kotak Mahindra Bank", "Banking & Financials"),
    UniverseSymbol("AXISBANK.NS", "Axis Bank", "Banking & Financials"),
    UniverseSymbol("SBIN.NS", "State Bank of India", "Banking & Financials"),
    UniverseSymbol("INDUSINDBK.NS", "IndusInd Bank", "Banking & Financials"),
    UniverseSymbol("BAJFINANCE.NS", "Bajaj Finance", "Banking & Financials"),
    UniverseSymbol("BAJAJFINSV.NS", "Bajaj Finserv", "Banking & Financials"),
    UniverseSymbol("HDFCLIFE.NS", "HDFC Life Insurance", "Banking & Financials"),
    UniverseSymbol("SBILIFE.NS", "SBI Life Insurance", "Banking & Financials"),
    # Automobiles
    UniverseSymbol("MARUTI.NS", "Maruti Suzuki", "Automobiles"),
    UniverseSymbol("TATAMOTORS.NS", "Tata Motors", "Automobiles"),
    UniverseSymbol("M&M.NS", "Mahindra & Mahindra", "Automobiles"),
    UniverseSymbol("BAJAJ-AUTO.NS", "Bajaj Auto", "Automobiles"),
    UniverseSymbol("HEROMOTOCO.NS", "Hero MotoCorp", "Automobiles"),
    UniverseSymbol("EICHERMOT.NS", "Eicher Motors", "Automobiles"),
    UniverseSymbol("TVSMOTOR.NS", "TVS Motor", "Automobiles"),
    # Pharma & Healthcare
    UniverseSymbol("SUNPHARMA.NS", "Sun Pharmaceutical", "Pharma & Healthcare"),
    UniverseSymbol("DRREDDY.NS", "Dr. Reddy's Laboratories", "Pharma & Healthcare"),
    UniverseSymbol("CIPLA.NS", "Cipla", "Pharma & Healthcare"),
    UniverseSymbol("DIVISLAB.NS", "Divi's Laboratories", "Pharma & Healthcare"),
    UniverseSymbol("APOLLOHOSP.NS", "Apollo Hospitals", "Pharma & Healthcare"),
    UniverseSymbol("LUPIN.NS", "Lupin", "Pharma & Healthcare"),
    # FMCG
    UniverseSymbol("HINDUNILVR.NS", "Hindustan Unilever", "FMCG"),
    UniverseSymbol("ITC.NS", "ITC", "FMCG"),
    UniverseSymbol("NESTLEIND.NS", "Nestle India", "FMCG"),
    UniverseSymbol("BRITANNIA.NS", "Britannia Industries", "FMCG"),
    UniverseSymbol("TATACONSUM.NS", "Tata Consumer Products", "FMCG"),
    UniverseSymbol("DABUR.NS", "Dabur India", "FMCG"),
    # Energy & Oil/Gas
    UniverseSymbol("RELIANCE.NS", "Reliance Industries", "Energy & Oil/Gas"),
    UniverseSymbol("ONGC.NS", "Oil & Natural Gas Corp", "Energy & Oil/Gas"),
    UniverseSymbol("BPCL.NS", "Bharat Petroleum", "Energy & Oil/Gas"),
    UniverseSymbol("IOC.NS", "Indian Oil Corp", "Energy & Oil/Gas"),
    UniverseSymbol("NTPC.NS", "NTPC", "Energy & Oil/Gas"),
    UniverseSymbol("POWERGRID.NS", "Power Grid Corp", "Energy & Oil/Gas"),
    UniverseSymbol("ADANIGREEN.NS", "Adani Green Energy", "Energy & Oil/Gas"),
    # Metals & Mining
    UniverseSymbol("TATASTEEL.NS", "Tata Steel", "Metals & Mining"),
    UniverseSymbol("JSWSTEEL.NS", "JSW Steel", "Metals & Mining"),
    UniverseSymbol("HINDALCO.NS", "Hindalco Industries", "Metals & Mining"),
    UniverseSymbol("VEDL.NS", "Vedanta", "Metals & Mining"),
    UniverseSymbol("COALINDIA.NS", "Coal India", "Metals & Mining"),
    # Infrastructure & Capital Goods
    UniverseSymbol("LT.NS", "Larsen & Toubro", "Infrastructure & Capital Goods"),
    UniverseSymbol("ADANIPORTS.NS", "Adani Ports & SEZ", "Infrastructure & Capital Goods"),
    UniverseSymbol("ULTRACEMCO.NS", "UltraTech Cement", "Infrastructure & Capital Goods"),
    UniverseSymbol("GRASIM.NS", "Grasim Industries", "Infrastructure & Capital Goods"),
    UniverseSymbol("SIEMENS.NS", "Siemens India", "Infrastructure & Capital Goods"),
    UniverseSymbol("ABB.NS", "ABB India", "Infrastructure & Capital Goods"),
    # Telecom
    UniverseSymbol("BHARTIARTL.NS", "Bharti Airtel", "Telecom"),
    UniverseSymbol("IDEA.NS", "Vodafone Idea", "Telecom"),
    # Consumer Durables & Realty
    UniverseSymbol("TITAN.NS", "Titan Company", "Consumer Durables & Realty"),
    UniverseSymbol("ASIANPAINT.NS", "Asian Paints", "Consumer Durables & Realty"),
    UniverseSymbol("DLF.NS", "DLF", "Consumer Durables & Realty"),
    UniverseSymbol("HAVELLS.NS", "Havells India", "Consumer Durables & Realty"),
    # Diversified / Other
    UniverseSymbol("ADANIENT.NS", "Adani Enterprises", "Diversified"),
    UniverseSymbol("BEL.NS", "Bharat Electronics", "Diversified"),
    # A handful of US mega-caps for variety
    UniverseSymbol("AAPL", "Apple Inc.", "US Technology"),
    UniverseSymbol("MSFT", "Microsoft Corp.", "US Technology"),
    UniverseSymbol("NVDA", "NVIDIA Corp.", "US Technology"),
    UniverseSymbol("GOOGL", "Alphabet Inc.", "US Technology"),
    UniverseSymbol("AMZN", "Amazon.com Inc.", "US Technology"),
    UniverseSymbol("TSLA", "Tesla Inc.", "US Technology"),
)

_BY_SYMBOL: dict[str, UniverseSymbol] = {u.symbol: u for u in UNIVERSE}


def get_universe_symbol(symbol: str) -> UniverseSymbol | None:
    return _BY_SYMBOL.get(symbol.upper())


def search_universe(query: str, limit: int = 20) -> list[UniverseSymbol]:
    """Case-insensitive substring match against symbol or company name."""
    q = query.strip().lower()
    if not q:
        return list(UNIVERSE[:limit])
    matches = [u for u in UNIVERSE if q in u.symbol.lower() or q in u.name.lower()]
    return matches[:limit]


def sectors() -> list[str]:
    seen: list[str] = []
    for u in UNIVERSE:
        if u.sector not in seen:
            seen.append(u.sector)
    return seen


def symbols_in_sector(sector: str) -> list[UniverseSymbol]:
    return [u for u in UNIVERSE if u.sector == sector]


__all__ = [
    "UNIVERSE",
    "UniverseSymbol",
    "get_universe_symbol",
    "search_universe",
    "sectors",
    "symbols_in_sector",
]
