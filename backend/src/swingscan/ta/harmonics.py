"""Harmonic pattern detection (ABCD, Gartley, Bat, Butterfly, Crab, Cypher).

Harmonic patterns are five-point (X-A-B-C-D) price structures whose legs must
fall within specific Fibonacci ratio bands (Scott Carney's harmonic-trading
ratio tables). This module slides a window across the zigzag pivot sequence
(:mod:`swingscan.ta.zigzag`), tests each run of alternating pivots against the
known ratio tables, and reports:

* **completed** patterns — a full X-A-B-C-D quintuple whose ratios match, and
* **forming** patterns — only X-A-B-C printed yet; the D leg's potential
  reversal zone (PRZ) is projected from the matching pattern's ratio table so
  it can be drawn on the chart ahead of completion.

ABCD is a four-point special case (no X leg) checked separately.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from swingscan.ta.zigzag import Pivot, PivotKind


class HarmonicBias(StrEnum):
    BULLISH = "bullish"
    BEARISH = "bearish"


class HarmonicStatus(StrEnum):
    COMPLETED = "completed"
    FORMING = "forming"


@dataclass(frozen=True)
class HarmonicPoint:
    label: str  # X, A, B, C, D
    index: int
    price: float


@dataclass(frozen=True)
class RatioRange:
    lo: float
    hi: float

    def contains(self, value: float, tolerance: float = 0.0) -> bool:
        return self.lo - tolerance <= value <= self.hi + tolerance


@dataclass(frozen=True)
class HarmonicDef:
    name: str
    ab_xa: RatioRange
    bc_ab: RatioRange
    cd_bc: RatioRange
    ad_xa: RatioRange


@dataclass(frozen=True)
class HarmonicPattern:
    name: str
    bias: HarmonicBias
    status: HarmonicStatus
    points: tuple[HarmonicPoint, ...]
    ratios: dict[str, float]
    prz_low: float
    prz_high: float
    description: str


# Standard XABCD ratio tables. Ranges are pre-widened around the textbook
# Fibonacci numbers (e.g. Gartley's 0.618/0.786) to tolerate real-world data
# that never hits a ratio exactly.
_STANDARD_PATTERNS: tuple[HarmonicDef, ...] = (
    HarmonicDef(
        "gartley",
        ab_xa=RatioRange(0.58, 0.66),
        bc_ab=RatioRange(0.38, 0.89),
        cd_bc=RatioRange(1.13, 1.68),
        ad_xa=RatioRange(0.75, 0.82),
    ),
    HarmonicDef(
        "bat",
        ab_xa=RatioRange(0.35, 0.52),
        bc_ab=RatioRange(0.38, 0.89),
        cd_bc=RatioRange(1.60, 2.68),
        ad_xa=RatioRange(0.85, 0.92),
    ),
    HarmonicDef(
        "butterfly",
        ab_xa=RatioRange(0.75, 0.82),
        bc_ab=RatioRange(0.38, 0.89),
        cd_bc=RatioRange(1.60, 2.30),
        ad_xa=RatioRange(1.23, 1.65),
    ),
    HarmonicDef(
        "crab",
        ab_xa=RatioRange(0.35, 0.65),
        bc_ab=RatioRange(0.38, 0.89),
        cd_bc=RatioRange(2.20, 3.68),
        ad_xa=RatioRange(1.55, 1.70),
    ),
)

# Cypher uses a different base leg for D (XC, not XA) so it is matched with a
# dedicated function rather than the shared ratio table above.
_CYPHER_AB_XA = RatioRange(0.382, 0.618)
_CYPHER_XC_XA = RatioRange(1.13, 1.414)
_CYPHER_CD_XC = RatioRange(0.75, 0.82)

# ABCD (no X leg): BC retraces AB, CD extends BC and is roughly AB-sized.
_ABCD_BC_AB = RatioRange(0.618, 0.786)
_ABCD_CD_BC = RatioRange(1.13, 1.618)


def _bias_for(x_kind: PivotKind) -> HarmonicBias:
    return HarmonicBias.BULLISH if x_kind is PivotKind.LOW else HarmonicBias.BEARISH


def _to_point(label: str, pivot: Pivot) -> HarmonicPoint:
    return HarmonicPoint(label=label, index=pivot.index, price=pivot.price)


def _alternating(window: list[Pivot]) -> bool:
    return all(window[i].kind != window[i + 1].kind for i in range(len(window) - 1))


def _project_d_price(
    a_price: float, xa_len: float, ratio: float, bullish: bool
) -> float:
    """D's price at ``ratio`` of the XA leg, measured back from A."""
    return a_price - ratio * xa_len if bullish else a_price + ratio * xa_len


def _prz_for_ad_xa(
    a_price: float, xa_len: float, band: RatioRange, bullish: bool
) -> tuple[float, float]:
    lo_price = _project_d_price(a_price, xa_len, band.lo, bullish)
    hi_price = _project_d_price(a_price, xa_len, band.hi, bullish)
    return (lo_price, hi_price) if lo_price <= hi_price else (hi_price, lo_price)


def _describe(
    name: str, bias: HarmonicBias, status: HarmonicStatus, prz_low: float, prz_high: float
) -> str:
    label = name.replace("_", " ").title()
    if status is HarmonicStatus.COMPLETED:
        return (
            f"{bias.value.title()} {label} completed — potential reversal zone "
            f"{prz_low:.2f}-{prz_high:.2f}"
        )
    return f"{bias.value.title()} {label} forming — projected D near {prz_low:.2f}-{prz_high:.2f}"


def _classify_standard(x: Pivot, a: Pivot, b: Pivot, c: Pivot, d: Pivot) -> list[HarmonicPattern]:
    xa = abs(a.price - x.price)
    ab = abs(b.price - a.price)
    bc = abs(c.price - b.price)
    cd = abs(d.price - c.price)
    ad = abs(d.price - a.price)
    if xa == 0 or ab == 0 or bc == 0:
        return []

    ab_xa = ab / xa
    bc_ab = bc / ab
    cd_bc = cd / bc
    ad_xa = ad / xa
    bias = _bias_for(x.kind)
    bullish = bias is HarmonicBias.BULLISH

    matches: list[HarmonicPattern] = []
    for pat in _STANDARD_PATTERNS:
        if not (
            pat.ab_xa.contains(ab_xa)
            and pat.bc_ab.contains(bc_ab)
            and pat.cd_bc.contains(cd_bc)
            and pat.ad_xa.contains(ad_xa)
        ):
            continue
        prz_low, prz_high = _prz_for_ad_xa(a.price, xa, pat.ad_xa, bullish)
        matches.append(
            HarmonicPattern(
                name=pat.name,
                bias=bias,
                status=HarmonicStatus.COMPLETED,
                points=(
                    _to_point("X", x),
                    _to_point("A", a),
                    _to_point("B", b),
                    _to_point("C", c),
                    _to_point("D", d),
                ),
                ratios={
                    "ab_xa": round(ab_xa, 4),
                    "bc_ab": round(bc_ab, 4),
                    "cd_bc": round(cd_bc, 4),
                    "ad_xa": round(ad_xa, 4),
                },
                prz_low=round(prz_low, 4),
                prz_high=round(prz_high, 4),
                description=_describe(pat.name, bias, HarmonicStatus.COMPLETED, prz_low, prz_high),
            )
        )
    return matches


def _classify_cypher(x: Pivot, a: Pivot, b: Pivot, c: Pivot, d: Pivot) -> HarmonicPattern | None:
    xa = abs(a.price - x.price)
    ab = abs(b.price - a.price)
    xc = abs(c.price - x.price)
    cd = abs(d.price - c.price)
    if xa == 0 or xc == 0:
        return None
    ab_xa = ab / xa
    xc_xa = xc / xa
    cd_xc = cd / xc
    matches_ratios = (
        _CYPHER_AB_XA.contains(ab_xa)
        and _CYPHER_XC_XA.contains(xc_xa)
        and _CYPHER_CD_XC.contains(cd_xc)
    )
    if not matches_ratios:
        return None

    bias = _bias_for(x.kind)
    bullish = bias is HarmonicBias.BULLISH
    prz_low = _project_d_price(c.price, xc, _CYPHER_CD_XC.lo, bullish)
    prz_high = _project_d_price(c.price, xc, _CYPHER_CD_XC.hi, bullish)
    if prz_low > prz_high:
        prz_low, prz_high = prz_high, prz_low
    return HarmonicPattern(
        name="cypher",
        bias=bias,
        status=HarmonicStatus.COMPLETED,
        points=(
            _to_point("X", x),
            _to_point("A", a),
            _to_point("B", b),
            _to_point("C", c),
            _to_point("D", d),
        ),
        ratios={"ab_xa": round(ab_xa, 4), "xc_xa": round(xc_xa, 4), "cd_xc": round(cd_xc, 4)},
        prz_low=round(prz_low, 4),
        prz_high=round(prz_high, 4),
        description=_describe("cypher", bias, HarmonicStatus.COMPLETED, prz_low, prz_high),
    )


def _classify_forming(x: Pivot, a: Pivot, b: Pivot, c: Pivot) -> list[HarmonicPattern]:
    """X-A-B-C printed, D not yet — project the PRZ for each matching ratio table."""
    xa = abs(a.price - x.price)
    ab = abs(b.price - a.price)
    bc = abs(c.price - b.price)
    if xa == 0 or ab == 0:
        return []

    ab_xa = ab / xa
    bc_ab = bc / ab
    bias = _bias_for(x.kind)
    bullish = bias is HarmonicBias.BULLISH

    matches: list[HarmonicPattern] = []
    for pat in _STANDARD_PATTERNS:
        ab_xa_ok = pat.ab_xa.contains(ab_xa, tolerance=0.05)
        bc_ab_ok = pat.bc_ab.contains(bc_ab, tolerance=0.05)
        if not (ab_xa_ok and bc_ab_ok):
            continue
        prz_low, prz_high = _prz_for_ad_xa(a.price, xa, pat.ad_xa, bullish)
        matches.append(
            HarmonicPattern(
                name=pat.name,
                bias=bias,
                status=HarmonicStatus.FORMING,
                points=(_to_point("X", x), _to_point("A", a), _to_point("B", b), _to_point("C", c)),
                ratios={"ab_xa": round(ab_xa, 4), "bc_ab": round(bc_ab, 4)},
                prz_low=round(prz_low, 4),
                prz_high=round(prz_high, 4),
                description=_describe(pat.name, bias, HarmonicStatus.FORMING, prz_low, prz_high),
            )
        )

    xc = abs(c.price - x.price)
    if xc > 0 and _CYPHER_AB_XA.contains(ab_xa, tolerance=0.05):
        xc_xa = xc / xa
        if _CYPHER_XC_XA.contains(xc_xa, tolerance=0.05):
            prz_low = _project_d_price(c.price, xc, _CYPHER_CD_XC.lo, bullish)
            prz_high = _project_d_price(c.price, xc, _CYPHER_CD_XC.hi, bullish)
            if prz_low > prz_high:
                prz_low, prz_high = prz_high, prz_low
            cypher_points = (
                _to_point("X", x),
                _to_point("A", a),
                _to_point("B", b),
                _to_point("C", c),
            )
            matches.append(
                HarmonicPattern(
                    name="cypher",
                    bias=bias,
                    status=HarmonicStatus.FORMING,
                    points=cypher_points,
                    ratios={"ab_xa": round(ab_xa, 4), "xc_xa": round(xc_xa, 4)},
                    prz_low=round(prz_low, 4),
                    prz_high=round(prz_high, 4),
                    description=_describe(
                        "cypher", bias, HarmonicStatus.FORMING, prz_low, prz_high
                    ),
                )
            )
    return matches


_ABCD_CD_AB = RatioRange(0.618, 1.618)


def _classify_abcd(a: Pivot, b: Pivot, c: Pivot, d: Pivot) -> HarmonicPattern | None:
    ab = abs(b.price - a.price)
    bc = abs(c.price - b.price)
    cd = abs(d.price - c.price)
    if ab == 0 or bc == 0:
        return None
    bc_ab = bc / ab
    cd_bc = cd / bc
    cd_ab = cd / ab
    ratios_ok = (
        _ABCD_BC_AB.contains(bc_ab) and _ABCD_CD_BC.contains(cd_bc) and _ABCD_CD_AB.contains(cd_ab)
    )
    if not ratios_ok:
        return None

    bias = _bias_for(a.kind)
    prz_low, prz_high = sorted((d.price * 0.995, d.price * 1.005))
    return HarmonicPattern(
        name="abcd",
        bias=bias,
        status=HarmonicStatus.COMPLETED,
        points=(_to_point("A", a), _to_point("B", b), _to_point("C", c), _to_point("D", d)),
        ratios={"bc_ab": round(bc_ab, 4), "cd_bc": round(cd_bc, 4)},
        prz_low=round(prz_low, 4),
        prz_high=round(prz_high, 4),
        description=_describe("abcd", bias, HarmonicStatus.COMPLETED, prz_low, prz_high),
    )


def detect_harmonics(pivots: list[Pivot]) -> list[HarmonicPattern]:
    """Scan the pivot sequence for completed and forming harmonic patterns.

    Completed XABCD/Cypher patterns are searched over every consecutive
    5-pivot window; ABCD over every consecutive 4-pivot window. A forming
    pattern (X-A-B-C only) is only reported for the most recent window so the
    chart shows at most one "awaiting D" projection per pattern family.
    """
    patterns: list[HarmonicPattern] = []

    for i in range(len(pivots) - 4):
        window = pivots[i : i + 5]
        if not _alternating(window):
            continue
        x, a, b, c, d = window
        patterns.extend(_classify_standard(x, a, b, c, d))
        cypher = _classify_cypher(x, a, b, c, d)
        if cypher is not None:
            patterns.append(cypher)

    for i in range(len(pivots) - 3):
        window = pivots[i : i + 4]
        if not _alternating(window):
            continue
        abcd = _classify_abcd(*window)
        if abcd is not None:
            patterns.append(abcd)

    if len(pivots) >= 4:
        window = pivots[-4:]
        if _alternating(window):
            patterns.extend(_classify_forming(*window))

    return patterns


__all__ = [
    "HarmonicBias",
    "HarmonicDef",
    "HarmonicPattern",
    "HarmonicPoint",
    "HarmonicStatus",
    "RatioRange",
    "detect_harmonics",
]
