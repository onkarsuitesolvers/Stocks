# 05 — Pattern Detection Algorithms

Every scanner is a pure function: `detect(ctx) -> list[Signal]`. It reads from `ScanContext` (OHLCV frames + shared `IndicatorBundle`) and returns zero or more `Signal`s with entry / stop / targets and a confidence in `[0, 1]`.

This document specifies each scanner's definition, inputs, algorithm, confidence formula, confirmation rules, and entry / stop / target logic. Pseudocode uses Polars-style vectorization; production code will use Polars or NumPy accordingly.

---

## 0. Shared Primitives

These live in `ta/` and are consumed by many scanners.

### 0.1 Swing Points
`swing_points(highs, lows, k=3)` returns `(swing_high_idx, swing_low_idx)`.

```
for i in range(k, n-k):
    if highs[i] == max(highs[i-k : i+k+1]):
        swing_high[i] = highs[i]
    if lows[i]  == min(lows[i-k : i+k+1]):
        swing_low[i]  = lows[i]
```
`k` defaults to `3` daily / `5` intraday. Ties broken by leftmost.

### 0.2 Trendline Fit
Given N candidate anchor points, RANSAC-fit a line minimizing perpendicular distance and rejecting outliers > 1·ATR. Return `(slope, intercept, r_squared, touches, breaks)`.

### 0.3 Horizontal Level Clustering
Kernel-density on swing highs/lows over the last L bars; peaks in the KDE become horizontal levels. Bandwidth = `0.5·ATR14`. Strength = `#touches * touch_freshness * volume_avg_at_touches`.

### 0.4 Zigzag
Given `pct_threshold` (default `3%` daily, `1%` intraday) or `atr_multiple` (default `1.5`), produce a piecewise-linear approximation of price. The sequence of alternating pivots is the input to structure-based scanners (HH/HL/LH/LL, double bottoms, H&S).

### 0.5 Volume Confirmation
`vol_confirmed(bar, lookback=20, mult=1.5)` = `bar.volume >= mult * volume.rolling(lookback).mean()`.

### 0.6 Volatility Contraction
Rolling 20-bar `ATR14` slope < 0 AND `bb_bandwidth` in the bottom quartile of the last 100 bars.

### 0.7 Structure Break
Given the zigzag pivots `p1…pk`, a **BOS** (Break Of Structure) is a close beyond the last swing high (uptrend continuation) or below the last swing low (downtrend continuation). A **CHOCH** (Change of Character) is a close beyond the last opposite-side swing point in a trending structure.

---

## 1. Trend Detection Family

### 1.1 Higher High / Higher Low (HH/HL)
**Definition:** The last two zigzag high pivots are ascending AND the last two zigzag low pivots are ascending.

**Algorithm:**
```
pivots = zigzag(close, pct_threshold)
highs = [p for p in pivots if p.kind == "H"][-2:]
lows  = [p for p in pivots if p.kind == "L"][-2:]
hh = len(highs) == 2 and highs[1].price > highs[0].price
hl = len(lows)  == 2 and lows[1].price  > lows[0].price
if hh and hl: emit Signal(bias="long", strength = ...)
```
**Confidence:** `min(1, ((h1-h0)/h0 + (l1-l0)/l0) / 0.10)` — normalized by 10% total slope. Bounded by ADX(14) proximity to 25 (higher ADX raises confidence).

**Entry:** breakout of the latest swing high with a buffer of `0.1·ATR`.
**Stop:** below the latest higher low minus `0.5·ATR`.
**Targets:** `T1 = entry + 1·(h1-l1)`, `T2 = 1.618·(h1-l1)`, `T3 = 2.618·(h1-l1)` (Fibonacci projection).

### 1.2 Lower High / Lower Low (LH/LL)
Mirror of 1.1 with reversed inequalities. Bias `short`.

### 1.3 Sideways
Regression slope over 60 bars ∈ [-0.05, +0.05] · price/day, AND ADX(14) < 18, AND BB width in bottom third of 200-bar window.

### 1.4 EMA Alignment
`ema20 > ema50 > ema100 > ema200` → bullish alignment; reverse for bearish. Distance-weighted score: `avg((emaN - emaM) / emaM)` normalized to [0,1] by a target 10% total spread.

### 1.5 ADX Trend Strength
`adx14 > 25` classified as strong, `>40` very strong, `<18` weak. Sign of `+DI - -DI` gives direction.

### 1.6 Supertrend Flip
Detect flip of Supertrend(10, 3) from bearish to bullish (or vice-versa) on the most recent bar with volume confirmation.

### 1.7 Regression Slope
Least-squares slope over 20 bars in units of `%price/bar`. Fires when slope crosses from negative to positive (or reverse) with slope magnitude > 0.001.

### 1.8 Trend Change
Composite: `EMA20 crosses EMA50` AND `ADX14 rising` AND `Supertrend flip` in the same bar or within 3 bars. Higher confidence when all three within 1 bar.

---

## 2. Swing Reversal Family

### 2.1 Stopped Making Lower Lows
Given a downtrend (LH/LL confirmed within last 100 bars), the **latest** zigzag low is `>= previous low - epsilon` where `epsilon = 0.25·ATR`. Signals exhaustion.

### 2.2 Stopped Making Lower Highs
Symmetric to 2.1 for the highs side.

### 2.3 First Higher Low
After 2.1, the next zigzag low is **strictly higher** than the previous low. This is the trigger event.

**Entry:** on the next bar close above the intervening swing high.
**Stop:** below the confirmed higher low.
**Targets:** measured move to the last LH price (T1), Fib 1.618 (T2), Fib 2.618 (T3).

### 2.4 First Higher High
After a downtrend, the next zigzag high is **strictly higher** than the previous high. Often the confirmation companion of 2.3.

### 2.5 Momentum Shift
- RSI(14) crosses above 50 for the first time in ≥20 bars, OR
- MACD histogram flips positive with rising slope AND MACD line > signal line.

### 2.6 Break of Structure (BOS)
In an uptrend (per 1.1), a close beyond the latest swing high. In a downtrend, a close below the latest swing low. Volume confirmation required; without it, downgrade confidence by 0.2.

### 2.7 Change of Character (CHOCH)
In an uptrend, a close **below** the latest higher low. In a downtrend, a close **above** the latest lower high. First warning of reversal.

### 2.8 V-Shape Reversal
Steep decline (≥15% over 20-40 bars, slope ≤ -0.005 · price/bar) followed by an equally steep advance (≥12% over 20 bars, slope ≥ +0.005). No consolidation between. Confirmation on close above the midpoint of the decline range.

### 2.9 U-Shape Reversal
Steep decline → **flat consolidation** (60-120 bars, low-slope regression, BB width contracting) → break upwards through the resistance formed by the consolidation. Similar shape to Rounding Bottom but shorter horizon.

---

## 3. Chart Patterns Family

Every pattern here shares a common workflow:

1. Extract pivots (zigzag).
2. Match a **template** on the last N pivots (shape constraints, tolerances).
3. Fit a **neckline** or **breakout line** and compute a **breakout condition**.
4. Confirm on close + volume.
5. Compute **measured-move target** from the pattern geometry.

The specifics per pattern:

### 3.1 Double Bottom (Perfect / Rounded / Failed)
**Anchors:** two swing lows `L1, L2` separated by a swing high `H`. Constraints:
- `10 ≤ bars(L1, L2) ≤ 120` (daily)
- `|L2 - L1| / L1 ≤ tolerance_pct` (default 1.5%)
- Depth `min(L1,L2) < close_20d_ago * (1 - min_prior_decline_pct)` (default 8%)
- Peak `H` above both lows by ≥ `neckline_min_pct` (default 5%)

**Rounded variant:** L1 and L2 formed by broad basing, i.e. between L1 and L2 the low envelope's polynomial-2 fit has curvature > 0.

**Neckline:** horizontal at `H.high`.
**Breakout:** close ≥ neckline * (1 + buffer_pct=0.3%).
**Volume confirmation:** breakout bar volume ≥ 1.5 × mean(vol, 20).

**Failed Double Bottom:** breakout confirmed, then a close back below neckline within 5 bars. Emit `bias="short"` with reduced confidence.

**Measured target:** `T1 = neckline + (neckline - min(L1,L2))`.
`T2 = neckline + 1.618 * height`, `T3 = neckline + 2·height`.

**Confidence:** weighted sum
`0.30 * (1 - |L2-L1|/(tolerance_pct·L1))     # symmetry`
`+ 0.20 * (1 if vol_confirmed else 0)`
`+ 0.15 * (height / max_height_in_window)     # depth quality`
`+ 0.15 * (1 - bars(L1,L2) / max_bars)        # not too spread out`
`+ 0.10 * rsi_divergence_score(L1,L2)         # positive divergence`
`+ 0.10 * neckline_touches_score              # multi-touch neckline is stronger`

### 3.2 Double Top
Mirror of Double Bottom. Neckline = min of the intervening low. Breakout is a **close below** neckline.

### 3.3 Triple Bottom / Triple Top
Same template with **three** equidistant lows/highs. Constraint `|Li - Lj| / avg(L) ≤ tolerance_pct`. Confidence multiplier ×1.15 vs. double bottom for equivalent quality.

### 3.4 Inverse Head & Shoulders
**Anchors:** five pivots `LS, LH1, H (head), LH2, RS`:
- `H < LS` and `H < RS`  (head is the deepest low)
- `|LS - RS| / mid ≤ shoulder_tolerance` (default 3%)
- Neckline through `LH1, LH2` (linear fit, small slope allowed within ±5°).
- Depth of head below neckline ≥ 5%.

**Breakout:** close above neckline with volume ≥ 1.5×avg.
**Target:** `T = neckline_price_at_break + (neckline_at_head_ts - H.low)`.

**Confidence:** shoulder symmetry, neckline slope penalty (steeper = worse), volume shape (declining through the pattern, expanding at breakout).

### 3.5 Head & Shoulders (top)
Mirror of 3.4. Breakdown; bias `short`.

### 3.6 Cup and Handle
**Cup:** rounded bottom over 30-150 bars. Detect by fitting a degree-2 polynomial to close over the window; require positive curvature and R² ≥ 0.7. Cup depth 12-35% from left rim to bottom.
**Handle:** subsequent pullback of 8-15% over 5-20 bars, with declining volume.
**Breakout:** close above cup's left rim + buffer.
**Target:** `T = rim + cup_depth`.

### 3.7 Ascending Triangle
- Horizontal resistance line: two or more highs within `0.5%` of each other.
- Rising support line: fit through two or more ascending lows with slope > 0.
- Convergence between the lines within `50 bars`.
**Breakout:** close above the horizontal with volume confirmation.
**Target:** `T = breakout + (resistance - first_low)`.

### 3.8 Descending Triangle
Mirror. Horizontal support, descending resistance. Breakdown short.

### 3.9 Symmetric Triangle
- Descending resistance and ascending support fitted through ≥2 highs/lows each.
- Slopes of similar magnitude (`|slope_top + slope_bot| / max(|slope_top|,|slope_bot|) < 0.3`).
**Breakout:** direction is **not** pre-committed. Emit the signal in the direction of the actual close breakout with confirmation.

### 3.10 Bull Flag
- **Pole:** ≥ 20% rally over ≤ 15 bars.
- **Flag:** subsequent parallel-channel pullback of 3-15%, ≤ 10 bars, low volume.
- **Breakout:** close above upper channel line.
- **Target:** `T = breakout + pole_height`.

### 3.11 Bear Flag
Mirror.

### 3.12 Rectangle Consolidation
Two horizontal lines with ≥ 4 total touches over 20-100 bars; range ≤ 6% of price. Breakout in either direction.

### 3.13 Channel Breakout
Parallel-line channel (RANSAC fit) over ≥ 30 bars; break of the channel's upper (or lower) line + close outside.

### 3.14 Rising Wedge
Both support and resistance lines have positive slope, but support slope > resistance slope (i.e. converging). Bearish breakdown expected.

### 3.15 Falling Wedge
Mirror; bullish breakout expected.

### 3.16 Pennant
Mini symmetric triangle (`10-25 bars`) preceded by a strong pole (≥ 15%). Interpretation like Bull/Bear Flag.

### 3.17 Rounding Bottom (Saucer)
Degree-2 polynomial fit on close over 60-250 bars with positive curvature and R² ≥ 0.8. Breakout above the pre-pattern high.

### 3.18 Rounding Top
Mirror.

### 3.19 Darvas Box
Detect a new 52-week (or configurable) high followed by consolidation into a box: `top` = the new high; `bottom` = the lowest low within 3 bars after the new high. Box confirmed if price stays inside for ≥ 3 bars. Breakout above top = long.

### 3.20 Gap Up Breakout
Gap: `open >= prev_close * (1 + gap_min_pct)` (default 1.5%). Combined with:
- Above 20-day resistance, OR
- Above pattern neckline/breakout line.
Volume ≥ 2× average.

### 3.21 Gap Down Reversal
Bearish gap into oversold RSI (< 30), followed by intraday reclaim of prev-day's close.

### 3.22 Inside Candle Breakout
Bar N is inside bar N-1 (`high_N < high_{N-1}` AND `low_N > low_{N-1}`). Breakout occurs on close of N+1 outside N's range.

### 3.23 NR7
Bar N has the narrowest range of the last 7 bars. Combined with volume dry-up. Signals imminent expansion; direction from break of N's range.

### 3.24 Volatility Contraction Pattern (VCP)
Multiple successive contractions:
- ≥ 3 pullbacks with monotonically decreasing amplitude (e.g. 20% → 12% → 6% → 3%).
- Volume decreasing across contractions.
- Duration 30-90 bars.
Breakout above the last contraction high with volume ≥ 1.5×avg.

### 3.25 Bollinger Squeeze
BB(20, 2) bandwidth (`(upper - lower) / mid`) at bottom decile of the last 200 bars AND Keltner Channel width contracting. Breakout direction from close outside BB.

### 3.26 Moving Average Compression
`stdev(EMA20, EMA50, EMA100, EMA200) / price` in bottom quartile of last 200 bars. Warns of imminent trend event.

---

## 4. Candlestick Family

Each detector is a single-bar or short-window rule. Confidence starts at 0.4 for the pattern shape and adds up to +0.6 for context (trend alignment, S/R proximity, volume, follow-through).

### 4.1 Hammer
`body = |close - open|; upper = high - max(o,c); lower = min(o,c) - low`
Rules: `lower >= 2·body`, `upper <= 0.3·body`, `body / range >= 0.1`. Bullish only if occurring in a downtrend.

### 4.2 Shooting Star
Mirror of hammer; bearish, in an uptrend.

### 4.3 Doji
`body <= 0.1·range` AND `range >= 0.5·ATR14`. Weight higher at S/R.

### 4.4 Morning Star
Three-bar: bearish bar → small-body bar (star) → bullish bar closing ≥ 50% into bar 1's body. Volume ideally rising on bar 3.

### 4.5 Evening Star
Mirror.

### 4.6 Bullish Engulfing
Bar 2 body engulfs bar 1 body; bar 1 bearish, bar 2 bullish; bar 2 close > bar 1 open.

### 4.7 Bearish Engulfing
Mirror.

### 4.8 Piercing
Bar 1 bearish, bar 2 opens below bar 1 low then closes ≥ 50% into bar 1 body.

### 4.9 Dark Cloud Cover
Mirror.

### 4.10 Harami
Small body inside the previous large-body bar; direction inferred from the outer bar's opposite.

### 4.11 Marubozu
Very small wicks (`upper + lower <= 0.1·body`). Direction from the body color.

### 4.12 Spinning Top
`body <= 0.3·range` with both wicks similar in size. Indecision.

### 4.13 Three White Soldiers / Three Black Crows
Three consecutive strong closes in same direction with each open inside the prior body and each close near the prior high (or low).

Every candlestick signal in production requires **context confirmation**: aligned with a higher-timeframe trend or occurring at a defined S/R zone. A hammer in the middle of nowhere gets a low score and often filtered out by the composite scorer.

---

## 5. RSI Family

RSI period defaults to 14.

### 5.1 Oversold
`rsi <= 30` and previous bar `rsi > 30`. First-touch oversold is the trigger, not a persistent condition.

### 5.2 Overbought
`rsi >= 70` first touch.

### 5.3 Bullish Divergence
Price makes lower low, RSI makes higher low, over the last two pivots on the zigzag. Distance between the two pivots ≥ 10 bars.

### 5.4 Bearish Divergence
Mirror.

### 5.5 Failure Swing (bullish)
RSI < 30 → RSI rises above 30 → pulls back but stays above 30 → then breaks the intervening RSI high. Classic Wilder pattern.

### 5.6 Centerline Cross
RSI crosses 50 with slope > 0 and MACD histogram > 0 in same bar.

---

## 6. MACD Family

MACD(12, 26, 9).

### 6.1 Bullish Cross
MACD line crosses **above** signal line while both are below zero (early cross = higher weight).

### 6.2 Bearish Cross
Mirror.

### 6.3 Histogram Expansion
Absolute value of histogram rising for 3 consecutive bars; magnitude in top decile of last 60 bars.

### 6.4 Zero Line Cross
MACD crosses above/below zero. Bullish zero cross with rising histogram = strong.

### 6.5 Divergence
Same construction as RSI divergence but on the MACD line vs. price.

---

## 7. Stochastic

Stochastic(14, 3, 3).

### 7.1 Bullish Stoch
%K crosses above %D while both in oversold (< 20).

### 7.2 Bearish Stoch
Mirror.

---

## 8. ADX Signals

### 8.1 Strong Trend
ADX(14) > 25 for the first time in ≥ 20 bars.

### 8.2 Weak Trend
ADX(14) < 15 for ≥ 10 consecutive bars.

### 8.3 Trend Exhaustion
ADX(14) rises above 40 then turns down for 3 consecutive bars. Warns of a coming reversal.

---

## 9. Bollinger Band Signals

### 9.1 Squeeze
See §3.25.

### 9.2 Expansion
Bandwidth in top decile of last 100 bars AND close > upper band (bullish) or < lower band (bearish).

### 9.3 Walking the Bands
Close in the top 5% of the band range for ≥ 4 consecutive bars = strong trend; useful as a filter, low as a standalone signal.

### 9.4 Mean Reversion
Close ≤ lower band AND RSI < 30 AND next bar closes back inside the band.

---

## 10. ATR Signals

### 10.1 Volatility Expansion
ATR(14) in top decile of last 100 bars, direction from close vs. open of the bar.

### 10.2 Volatility Contraction
ATR(14) in bottom quartile of last 100 bars — used as a pre-condition for §3.24, §3.25, §3.26.

---

## 11. Fibonacci

Given the most recent `swing_high` and `swing_low` from the zigzag (over N ≥ 20 bars):

- **Retracement levels:** 0.236, 0.382, 0.5, 0.618, 0.786.
- **Extensions:** 1.272, 1.618, 2.0, 2.618, 3.618.
- **Confluence:** levels are compared with S/R clusters (§0.3). Any Fib level within `0.5·ATR14` of a horizontal level or trendline is stamped `confluence=true`.

Signal fires when price touches a Fib level with:
- Reversal candlestick pattern (hammer / engulfing) at the level, AND
- RSI < 40 (bull retracement) or RSI > 60 (bear retracement).

---

## 12. Support / Resistance & Zones

### 12.1 Swing-Based Levels
Every `swing_high` and `swing_low` from the zigzag is a candidate level. Cluster within `0.5·ATR14` using the KDE approach.

### 12.2 Supply / Demand Zones
A **demand zone** is the origin of a strong impulsive move: last consolidation candle body immediately before an impulsive bar (`range >= 2·ATR14`). Zone bounds = `(consolidation_low, consolidation_high)`. Zone remains valid until a close **through and beyond** the far edge with follow-through.

### 12.3 Volume Profile
Per lookback window, bucket close prices into 50 bins weighted by volume. **Value Area** = smallest contiguous set of bins containing 70% of volume. **POC** (Point of Control) = highest-volume bin. These become dynamic S/R references for scanners.

### 12.4 Pivots
Classical pivots: `P = (H+L+C)/3, R1 = 2P-L, S1 = 2P-H, R2 = P + (H-L), S2 = P - (H-L)`. Camarilla and Fibonacci pivots computed alongside; UI lets user pick.

---

## 13. Volume Analysis

### 13.1 Volume Spike
Volume ≥ 3× rolling median (20). Direction from candle color.

### 13.2 Average Volume Change
20-day avg volume rising 30%+ vs. prior 20-day. Signals institutional interest.

### 13.3 Volume Dry-Up
Volume in the bottom quartile of the last 40 bars for ≥ 3 consecutive bars, typically the last stage of a consolidation.

### 13.4 Delivery Volume
When the exchange provides delivery-vs-traded ratio (NSE/BSE), fires when delivery ratio > 60% AND absolute delivery volume in top quartile.

### 13.5 Volume Breakout
Close above resistance (§12.1) with volume ≥ 2× average. Combined with the pattern scanners as a confluence booster.

### 13.6 OBV
Trend of OBV(21) via linear regression slope. Bullish divergence: price LL, OBV HL over last 40 bars.

### 13.7 VWAP
Anchored VWAP from last swing high/low. Reclaim (close crossing VWAP from below) with volume = bullish.

### 13.8 Chaikin Money Flow (20)
CMF > 0.1 sustained = bullish accumulation; < -0.1 = distribution.

### 13.9 Money Flow Index (14)
Oversold < 20, overbought > 80, divergences same as RSI.

---

## 14. EMA Crossovers

Every pair `(fast, slow)` in `{(5,9),(9,20),(20,50),(50,100),(100,200)}` gets its own scanner:
- Cross event: `sign(fast - slow)` flips.
- Direction: sign of the crossover.
- Filter: slow EMA slope must be > 0 for a bullish cross (avoid crosses within a downtrend).
- Volume confirmation for daily; not required intraday.

**Golden Cross:** EMA50 crosses above EMA200. **Death Cross:** below.

Confidence increases when (a) the crossover coincides with ADX(14) > 20 rising, (b) `close > EMA200` at the moment of a 50/200 cross.

---

## 15. Multi-Timeframe Confluence

MTF is applied at the engine level, not inside each scanner. For a fired signal on the primary timeframe, the same scanner is re-run on the next higher timeframe. If it also fires (with any confidence), the composite score gains `+10`; if the higher timeframe is in an opposite trend regime (per §1.4), the composite is penalized `-15`. This is the mechanism by which the platform prefers signals that align with the higher-timeframe view.

---

## 16. Scoring Composite (per signal)

Weights (defaults, user-tunable per preset):

| Dimension    | Weight |
|--------------|--------|
| trend        | 0.18   |
| momentum     | 0.14   |
| pattern      | 0.20   |
| volume       | 0.13   |
| breakout     | 0.12   |
| risk         | 0.10   |
| reward       | 0.13   |

Each dimension is scored 0–100 by simple, transparent formulas:
- **trend**: EMA alignment quality × ADX proximity to strong-trend threshold.
- **momentum**: RSI position + MACD histogram slope + rate-of-change(20).
- **pattern**: scanner-specific quality metric normalized to 0–100.
- **volume**: relative volume + OBV slope + CMF.
- **breakout**: distance beyond breakout level (in ATR) + volume × structure clarity.
- **risk**: inverse of `atr14 / price` (lower vol = higher risk score).
- **reward**: R:R to T1, capped and normalized.

Composite = weighted average, rounded to nearest integer.

---

## 17. Machine Learning Adjustment

The rule-based composite is not overwritten. The ML model's output (`prob_hit`, `expected_r`) attaches to the signal, and the UI can sort by either the classical composite or the ML rank. This preserves explainability and lets us catch model drift without losing signal history.

---

## 18. Determinism, Provenance, and Testing

Every scanner exposes:
- A `version` string bumped on any algorithm change.
- A `params_hash` computed from its resolved parameters + timeframe.
- Golden test cases in `tests/fixtures/ohlcv/` for both positive detections and near-miss negatives.

The signal record persists `scanner_id`, `version`, `params_hash`, and the git SHA of the running service so any historical signal can be exactly reproduced from the corresponding OHLCV snapshot.
