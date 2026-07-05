# 06 — UI Wireframes

The frontend is a Next.js (app router) application styled with Tailwind. Charts use **TradingView Lightweight Charts** for candlesticks and **Plotly** for backtest analytics. All screens are dark-mode default with a light-mode toggle. Layout is responsive down to 1280px comfortably; the desktop breakpoint is the primary target because this is a professional scanner.

Legend:
- `[…]` = clickable button or link
- `<…>` = input / dropdown / control
- `▲/▼` = sort indicators
- `●` = status dot (green/amber/red)
- `▮▮▮▯▯` = progress or score bar
- `▬▬▬` = chart region
- `···` = data continues

---

## 0. App Shell

Every authenticated page uses the same shell.

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│  SwingScan   ◈    <Global Symbol Search…>            Exchange:<NSE▼>  ●  🌙  A. Kumar ▼ │
├──────────────┬─────────────────────────────────────────────────────────────────────────┤
│              │                                                                          │
│  ▸ Dashboard │                                                                          │
│  ▸ Scanner   │                          <route content>                                 │
│  ▸ Symbols   │                                                                          │
│  ▸ Watchlist │                                                                          │
│  ▸ Portfolio │                                                                          │
│  ▸ Backtests │                                                                          │
│  ▸ Alerts    │                                                                          │
│  ▸ Journal   │                                                                          │
│  ▸ Settings  │                                                                          │
│              │                                                                          │
│  Presets     │                                                                          │
│  · High Vol  │                                                                          │
│  · Reversals │                                                                          │
│              │                                                                          │
│  Runs        │                                                                          │
│  · 2026-07-04 succeeded 09:47 IST                                                       │
│  · 2026-07-03 succeeded 09:51 IST                                                       │
└──────────────┴─────────────────────────────────────────────────────────────────────────┘
```

Notes:
- The global search is command-palette style (⌘K / Ctrl-K). Fuzzy across symbols, presets, saved filters, backtest runs.
- The Runs panel is a live feed via WebSocket; the current in-flight run shows a progress bar.
- The top-right indicator (●) is the connection state to the API/WS.

---

## 1. Dashboard

```
┌────────────────────────────── Market Overview  NSE · 2026-07-04 15:30 IST ─────────────────────────────┐
│                                                                                                        │
│ ┌── Breadth ────────────┐ ┌── Regime ────────────┐ ┌── Sector Heat ─────────────────────────────────┐ │
│ │ Adv:  1,247   +8.2%   │ │  RISK-ON             │ │  IT ▮▮▮▮▮ +2.1%   Banks ▮▮▮▯▯ +1.4%           │ │
│ │ Dec:  423     -3.1%   │ │  VIX 12.4  ▼ 0.6     │ │  Auto ▮▮▮▯▯ +0.9%  Metals ▮▮▯▯▯ +0.4%          │ │
│ │ Unch: 87              │ │  >20EMA:  62%        │ │  Pharma ▮▮▯▯▯ +0.2% Realty ▯▯▯▯▯ -0.8%         │ │
│ │ New 52wH: 41          │ │  >50EMA:  55%        │ │  Energy ▮▮▮▯▯ +1.1% FMCG   ▮▮▯▯▯ +0.3%         │ │
│ │ New 52wL:  7          │ │  >200EMA: 71%        │ │  ···                                            │ │
│ └───────────────────────┘ └──────────────────────┘ └────────────────────────────────────────────────┘ │
│                                                                                                        │
│ ┌── Top Breakouts ─────────────────────────────┐ ┌── Reversal Candidates ──────────────────────────┐ │
│ │  ●  RELIANCE   Cup+Handle  ▮▮▮▮▮ 88 [Chart]  │ │  ●  TCS       DoubleBottom ▮▮▮▮▯ 84 [Chart]     │ │
│ │  ●  HDFCBANK   AscTriangle ▮▮▮▮▯ 82 [Chart]  │ │  ●  INFY      FirstHigherLow ▮▮▮▮▯ 80 [Chart]   │ │
│ │  ●  ADANIPORT  BullFlag    ▮▮▮▮▯ 81 [Chart]  │ │  ●  WIPRO     InvH&S       ▮▮▮▯▯ 77 [Chart]     │ │
│ │  ●  ICICIBANK  ChannelBrk  ▮▮▮▯▯ 76 [Chart]  │ │  ●  TATASTEEL BullDivergence ▮▮▮▯▯ 74 [Chart]   │ │
│ │  ●  ···                                       │ │  ●  ···                                          │ │
│ │  [ See all 47 → ]                             │ │  [ See all 22 → ]                                │ │
│ └───────────────────────────────────────────────┘ └──────────────────────────────────────────────────┘ │
│                                                                                                        │
│ ┌── Double Bottoms ─────────────┐ ┌── EMA Crossovers ──────────────┐ ┌── RSI Oversold ─────────────┐ │
│ │  ●  TCS       ▮▮▮▮▯ 84         │ │  ●  BAJFINANCE  50x200 Golden   │ │  ●  MARUTI    RSI 27 ▮▮▯▯▯ │ │
│ │  ●  DIVISLAB  ▮▮▮▮▯ 79         │ │  ●  ITC         20x50           │ │  ●  ONGC      RSI 29 ▮▮▯▯▯ │ │
│ │  ●  ···                        │ │  ●  ···                          │ │  ●  ···                    │ │
│ └────────────────────────────────┘ └──────────────────────────────────┘ └────────────────────────────┘ │
│                                                                                                        │
│ ┌── High Volume Stocks ──────────┐ ┌── My Watchlist Signals ────────┐ ┌── Latest Alerts ────────────┐ │
│ │  ●  YESBANK   6.8× avg  +4.2%  │ │  RELIANCE      Cup+Handle 88    │ │  16:02  TCS  DoubleBottom  │ │
│ │  ●  IDEA      5.2× avg  +2.1%  │ │  TCS           DoubleBot  84    │ │  15:59  RELIANCE Cup+Hdle  │ │
│ │  ●  ···                        │ │  ···                            │ │  ···                        │ │
│ └────────────────────────────────┘ └──────────────────────────────────┘ └────────────────────────────┘ │
└────────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

Interaction:
- Any row → opens the **SignalDrawer** (Section 3.2) without navigation.
- `[Chart]` → symbol page (Section 4).
- The **Sector Heat** grid is a click-to-filter shortcut into the Scanner.

---

## 2. Scanner

The primary work-surface. Left rail = filters, right = a virtualized table.

```
┌──────────────────────────────── Scanner ───────────────────────────────────────────────────────────────┐
│ Preset: <Momentum Breakouts ▼>    Run: 2026-07-04 succeeded  · 2,140 signals  [Rescan Adhoc]           │
├─────────────────────┬─────────────────────────────────────────────────────────────────────────────────┤
│ Filters             │  # ▲│Symbol   │Pattern            │Bias│Score▼│ML  │Entry  │Stop  │T1   │RR │… │
│                     │  1 │RELIANCE │CupHandle,BB Sqz   │Lng │  88  │0.74│2510.0 │2465 │2620│2.4│  │
│ Exchange <NSE▼>     │  2 │TCS      │DoubleBottom       │Lng │  84  │0.71│3620.5 │3555 │3760│2.1│  │
│ Timeframe <1D ▼>    │  3 │HDFCBANK │AscTriangle        │Lng │  82  │0.68│1665.0 │1638 │1730│2.4│  │
│ Sector <IT▼> <IT>  │  4 │ADANIPORT│BullFlag           │Lng │  81  │0.64│1310.4 │1272 │1395│2.2│  │
│ MktCap <Large ▼>    │  5 │INFY     │FirstHigherLow     │Lng │  80  │0.65│1495.0 │1471 │1560│2.7│  │
│                     │  6 │ICICIBANK│ChannelBreakout    │Lng │  76  │0.61│1102.5 │1080 │1155│2.3│  │
│ Patterns:           │  7 │WIPRO    │InvHeadShoulders   │Lng │  77  │0.58│ 470.2 │ 458 │ 495│2.1│  │
│  [x] Double Bottom  │  8 │MARUTI   │RSI Oversold       │Lng │  74  │0.55│11380  │11150│11720│1.5│ │
│  [x] Cup+Handle     │  9 │…                                                                          │  │
│  [x] Asc Triangle   │                                                                                │  │
│  [x] Bull Flag      │                                                                                │  │
│  [ ] Inverse H&S    │                                                                                │  │
│                     │                                                                                │  │
│ Score ≥ <70>        │                                                                                │  │
│ ML conf ≥ <0.5>     │                                                                                │  │
│ RR ≥ <2.0>          │                                                                                │  │
│ Vol ≥ <1.5x avg>    │                                                                                │  │
│                     │                                                                                │  │
│ [ Save preset ]     │                                                                                │  │
│ [ Reset ]           │  Showing 8 of 214 · [ Load more ]                     [ Export CSV ]  [ ⚙ Cols ]│
└─────────────────────┴─────────────────────────────────────────────────────────────────────────────────┘
```

Notes:
- The results table is **virtualized** (react-virtual). Hovering a row live-previews a mini-chart in a popover.
- Column ⚙ opens a chooser for optional columns: ADX, RSI14, ATR%, Sector, MktCap, Volume × avg, VWAP status, Distance to entry, Distance to stop, Days since breakout, Confluence badges.
- Multi-select via checkbox column with a bulk action bar: `Add to watchlist ▾ · Set alert · Open in charts (max 6)`.
- `[Rescan Adhoc]` opens the ad-hoc scan modal (Section 2.1).

### 2.1 Ad-hoc Scan Modal

```
┌── Run scan ──────────────────────────────────────────────────────┐
│  Universe:   ( ) Full exchange   (•) Watchlist   ( ) Symbols     │
│              Symbols: <TCS, INFY, WIPRO>                          │
│                                                                   │
│  Preset:     <Momentum Breakouts ▼>                              │
│  Timeframe:  <1D ▼>                                              │
│                                                                   │
│  [ Cancel ]                                        [ Run scan ]  │
└──────────────────────────────────────────────────────────────────┘
```

Result: enqueues a `POST /scan/adhoc` and shows a live progress bar in the Runs panel; the results appear on the scanner page when done.

### 2.2 Signal Drawer

Opens as a right-side drawer over any list.

```
┌──────────────────── RELIANCE · Cup and Handle · 88 ──────────────────────┐
│ Score  ▮▮▮▮▮  88 / 100     ML conf 0.74      Bias: Long   Timeframe: 1D  │
│                                                                          │
│  ┌───────────────────── mini-chart with overlays ──────────────────────┐ │
│  │                                                                     │ │
│  │  ▬▬▬▬▬  neckline ┈┈┈┈┈  breakout ▲   entry ●  stop ✕  T1 T2 T3 ★  │ │
│  │                                                                     │ │
│  └─────────────────────────────────────────────────────────────────────┘ │
│                                                                          │
│  Levels                                                                  │
│  Entry  2510.00   +1.0%                                                  │
│  Stop   2465.00   -1.8%                                                  │
│  T1     2620.00   R=2.4    T2 2705.00 R=4.3    T3 2810.00 R=6.6          │
│                                                                          │
│  Scores                                                                  │
│  Trend 75 · Momentum 72 · Pattern 88 · Volume 80 · Breakout 81 · Risk 78 │
│                                                                          │
│  Why this qualifies                                                      │
│  "Cup and Handle over 96 bars with 22% cup depth. Handle contraction     │
│   with drying volume. Closed above rim with 1.8× average volume. RSI 62  │
│   and MACD histogram expanding. Confluent with monthly demand zone at    │
│   2450 and 200-EMA at 2440."                                             │
│                                                                          │
│  [Add to watchlist]  [Set alert]  [Add to portfolio…]  [Open chart]      │
└──────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Symbol Page

```
┌──────── RELIANCE · Reliance Industries · NSE · Large-cap · Energy · Oil & Gas ─────────┐
│ ●  ₹2,510.30  +1.2%   Vol 12.4M (1.8× avg)   RSI 62  ADX 27  ATR 45  52w H/L 2680/1810 │
│                                                                                        │
│ Timeframe:  [ 15m ] [ 1H ] [ 4H ] [ 1D* ] [ 1W ] [ 1M ]      [Fullscreen] [Compare +]  │
│                                                                                        │
│ ┌────────────────────── candlestick chart (TradingView LWC) ─────────────────────────┐ │
│ │                                                                                    │ │
│ │  overlays:  EMA20 / EMA50 / EMA200  ┈  BB(20,2)  ┈  VWAP anchored                  │ │
│ │  patterns:  Cup+Handle annotated with pivots + neckline + breakout marker          │ │
│ │  levels:    horizontal S/R lines shaded by strength, supply/demand zones           │ │
│ │  entry/stop/targets pinned to right axis with dashed guide lines                    │ │
│ │                                                                                    │ │
│ └────────────────────────────────────────────────────────────────────────────────────┘ │
│ ┌────────── Volume pane ────────────┐ ┌────────── RSI (14) ─────────────┐              │
│ │  ▮▮▮▮▮  colored by direction      │ │   overbought ┈┈┈┈┈  oversold    │              │
│ └───────────────────────────────────┘ └─────────────────────────────────┘              │
│ ┌────────── MACD (12,26,9) ─────────┐                                                   │
│ │  line, signal, histogram          │                                                   │
│ └───────────────────────────────────┘                                                   │
│                                                                                        │
│ Overlays  [x] EMA(20,50,200)  [x] BB  [x] VWAP  [x] Supertrend  [ ] Ichimoku          │
│ Patterns  [x] Cup+Handle  [x] Support/Resistance  [x] Trendlines  [x] Fib retracement  │
│                                                                                        │
│ ┌── Signals on this symbol ──────────────────────────────────────────────────────────┐ │
│ │  2026-07-04  Cup+Handle · 88  Long   Entry 2510 · Stop 2465 · T1 2620              │ │
│ │  2026-06-28  BullFlag   · 74  Long   completed at T1 (+2.2%)                       │ │
│ │  2026-05-11  DoubleBot  · 81  Long   completed at T2 (+4.6%)                       │ │
│ │  ···                                                                                │ │
│ └────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                        │
│ ┌── Notes ───────────────────────┐  ┌── Related ─────────────────────────────────────┐ │
│ │  "Watching post-earnings…"     │  │ Same pattern in sector: TCS, INFY, WIPRO        │ │
│ └────────────────────────────────┘  └────────────────────────────────────────────────┘ │
└────────────────────────────────────────────────────────────────────────────────────────┘
```

Interactions:
- Drawing tools (trendline, Fib, rectangle) in the chart toolbar; drawings persist per user per symbol.
- Right-click on any candle → "Set alert on this bar's level".
- The signals list is the same drawer as Section 2.2 when a row is clicked.

---

## 4. Watchlist

```
┌───────────────────────── Watchlists ────────────────────────────┐
│  [ Momentum ]  [ Value ]  [ Earnings ]  [ + New ]               │
├─────────────────────────────────────────────────────────────────┤
│  Symbol   │Last   │Chg   │Sig?│Pattern           │Score│ Note   │
│  RELIANCE │2510.3 │+1.2% │ ●  │CupHandle         │  88 │ post-Q │
│  TCS      │3620.5 │+0.9% │ ●  │DoubleBottom      │  84 │        │
│  INFY     │1495.0 │+1.4% │ ●  │FirstHigherLow    │  80 │        │
│  MARUTI   │11380  │-0.8% │ ●  │RSI Oversold      │  74 │        │
│  ONGC     │ 268.4 │+0.3% │    │—                 │   — │ hold   │
│  ···                                                             │
└─────────────────────────────────────────────────────────────────┘
```

- Row hover → mini-chart popover.
- Bulk actions: send to backtest, create alert rule from this list, open all in the multi-chart view.

---

## 5. Portfolio

```
┌────────── Portfolio · Growth Account · INR ─────────────────────────────────┐
│  Equity 12.40L  · P&L today +1.8%  · Open positions 6  · Cash 4.20L         │
│                                                                             │
│  ┌── Equity curve (Plotly) ─────────────────────────────────────────────┐   │
│  │   ▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬                                       │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
│  Open positions                                                             │
│  Symbol   │Qty │Entry │Now  │Stop │Target│R:R   │Risk  │Unrealized  │       │
│  RELIANCE │ 40 │2510  │2545 │2465 │2620  │2.4  │1.8%  │+1400 (+1.4%)│      │
│  TCS      │ 12 │3620  │3640 │3555 │3760  │2.1  │2.1%  │+240 (+0.5%) │      │
│  ···                                                                        │
│                                                                             │
│  Closed trades this month                                                   │
│  Symbol  Entry/Exit  R  P&L  Days  Setup                                   │
│  ···                                                                        │
│                                                                             │
│  [ + New position from signal… ]  [ Import CSV ]  [ Export ]                │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 6. Backtests

### 6.1 List

```
┌────────── Backtests ─────────────────────────────────────────────────────────┐
│  [ + New backtest ]                                                          │
│  Name                    Universe        TF  Range         Runtime  Status   │
│  DB v2 NSE large-caps    NSE · Large     1D  2020-01-26/26 03m 12s  ✓ done   │
│  CupHandle IT            NSE · IT        1D  2018-01-26/26 06m 47s  ✓ done   │
│  Momentum breakout suite NSE · Mid+Lg    1D  2015-01-26/26 22m 09s  ● 63%    │
│  ···                                                                          │
└──────────────────────────────────────────────────────────────────────────────┘
```

### 6.2 New Backtest

```
┌────────── New backtest ───────────────────────────────────────────────────┐
│  Name        <DB v2 NSE large-caps>                                       │
│  Preset      <DoubleBottom v2 ▼>                                          │
│  Universe    Exchange <NSE ▼>  MktCap <Large ▼>  Sector <All ▼>          │
│  Timeframe   <1D ▼>                                                       │
│  Range       <2020-01-01>  to  <2026-06-30>                              │
│                                                                           │
│  Initial equity  <10,00,000>    Risk/trade  <1.0%>                        │
│  Commission bps  <3>            Slippage bps  <5>                         │
│  Walk-forward    Train <24m>   Test <3m>   Step <3m>                      │
│                                                                           │
│                                                        [ Cancel ] [ Run ] │
└───────────────────────────────────────────────────────────────────────────┘
```

### 6.3 Report

```
┌─── DB v2 NSE large-caps · 2020-01 to 2026-06 · walk-forward 24/3/3 ─────────────────┐
│                                                                                     │
│  ┌── KPIs ──────────────────────────────────────────────────────────────────────┐   │
│  │ Trades 412 · Win 58% · Avg R 0.71 · PF 1.82 · Sharpe 1.34 · Sortino 1.98    │   │
│  │ MDD 11.8% · CAGR 22.4% · Expectancy 0.32R · Ulcer 3.2 · Tail ratio 1.4      │   │
│  └──────────────────────────────────────────────────────────────────────────────┘   │
│                                                                                     │
│  ┌── Equity curve (Plotly) ──────────────────────────────────────────────────────┐  │
│  │                                                                                │  │
│  └────────────────────────────────────────────────────────────────────────────────┘  │
│                                                                                     │
│  ┌── Drawdown ───────────────────┐ ┌── Monthly heat ─────────────────────────────┐  │
│  │                                │ │  Jan +2.1% · Feb -0.4% · Mar +3.6% · …     │  │
│  └────────────────────────────────┘ └────────────────────────────────────────────┘  │
│                                                                                     │
│  Trade table   [ symbol | entry | exit | R | P&L | days | exit reason ]             │
│  ···                                                                                │
│                                                                                     │
│  [ Export CSV ]  [ Export PDF ]  [ Save as preset ]                                 │
└─────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 7. Alerts

### 7.1 Rules

```
┌──────── Alert rules ──────────────────────────────────────────────────────────────┐
│  [ + New rule ]                                                                    │
│  Name                       Channels          Throttle  Enabled   Deliveries 30d   │
│  Big NSE Breakouts          email, telegram   2h        ✓          142             │
│  Watchlist double-bottoms   telegram          1h        ✓           28             │
│  Any 50/200 golden cross    email             24h       ✗           —              │
└────────────────────────────────────────────────────────────────────────────────────┘
```

### 7.2 Rule Editor

```
┌── New alert rule ────────────────────────────────────────────────────────────┐
│  Name       <Big NSE Breakouts>                                              │
│                                                                              │
│  Filters                                                                     │
│    Exchange <NSE ▼>    Timeframe <1D ▼>                                     │
│    Scanners <Cup+Handle, AscTriangle, DoubleBottom>                          │
│    Min composite score  <80>                                                 │
│    Min ML confidence    <0.6>                                                │
│    Sectors  <IT, Banks>                                                      │
│    Symbols  Include <>   Exclude <YESBANK>                                   │
│                                                                              │
│  Channels                                                                    │
│    [x] Email   to sanjekaronkar0@gmail.com                                   │
│    [x] Telegram   chat @swingscan                                            │
│    [ ] SMS   number +91…                                                     │
│    [ ] Webhook   URL <…>                                                     │
│                                                                              │
│  Throttle  <2 hours per symbol>                                              │
│  Quiet hours  <22:00–07:00 Asia/Kolkata>                                     │
│                                                                              │
│                                                     [ Cancel ]  [ Save ]     │
└──────────────────────────────────────────────────────────────────────────────┘
```

### 7.3 Delivery Log

```
┌── Deliveries ────────────────────────────────────────────────────────────────┐
│  16:02 · TCS DoubleBottom · Big NSE Breakouts · telegram · sent              │
│  15:59 · RELIANCE Cup+Handle · Big NSE Breakouts · email · sent              │
│  15:59 · RELIANCE Cup+Handle · Big NSE Breakouts · telegram · sent           │
│  15:58 · YESBANK VolumeSpike · Big NSE Breakouts · suppressed (excluded)     │
└──────────────────────────────────────────────────────────────────────────────┘
```

---

## 8. Journal

```
┌── Trade journal ──────────────────────────────────────────────────────────────┐
│  [ + New entry ]  Tags: <all ▼>  Mood: <all ▼>                                │
│                                                                               │
│  2026-07-04 · RELIANCE · Cup+Handle · mood 4 · #breakout #discipline          │
│    "Entry taken at neckline breakout. Volume 1.8×. Stop tight below           │
│     handle low. Plan to trail to breakeven at T1."                            │
│                                                                               │
│  2026-06-28 · INFY · BullFlag · mood 3 · #FOMO                                │
│    "Entered late by half an ATR. Learned: wait for close, not tick."          │
└───────────────────────────────────────────────────────────────────────────────┘
```

- Entries support markdown, image paste, and link to signal / position.
- Filters: date, symbol, tag, mood, setup type.

---

## 9. Settings

```
┌── Settings ───────────────────────────────────────────────────────────────────┐
│  Profile      Email  <sanjekaronkar0@gmail.com>    Timezone <Asia/Kolkata>   │
│               Password [Change]   2FA [Enable]                               │
│                                                                              │
│  Trading      Default exchange <NSE ▼>   Default timeframe <1D ▼>            │
│               Account equity  <10,00,000>   Risk per trade  <1.0%>           │
│                                                                              │
│  Notifications   [x] Email  [x] Telegram  [ ] SMS  [ ] WhatsApp  [x] Web-push│
│                  Quiet hours  <22:00–07:00>                                   │
│                                                                              │
│  Providers    Configure keys                                                 │
│               Yahoo — public (no key)                                        │
│               Polygon — <●●●●●●●●>   status ✓                                 │
│               Twelve Data — <not set>                                        │
│                                                                              │
│  AI narratives  Provider <Anthropic ▼>   API key <●●●●●●●●>                  │
│                                                                              │
│  API access   Personal API tokens · [+ New token]                            │
│                                                                              │
│  Data         Delete account · Export data                                   │
└──────────────────────────────────────────────────────────────────────────────┘
```

---

## 10. Admin (role: admin)

```
┌── Admin ──────────────────────────────────────────────────────────────────────┐
│  Providers                                                                    │
│    yahoo         calls today 12,400 / -   errors 0.1%   [Disable]             │
│    polygon       calls today  9,120 / 30,000   errors 0.0%   [Disable]        │
│    twelve_data   calls today      0 / 10,000   errors 0.0%   [Disable]        │
│                                                                               │
│  Runs                                                                         │
│    ingest.daily  2026-07-04 17:32  succeeded 2,140 / 2,140                    │
│    scan.daily    2026-07-04 17:38  succeeded  1,984 / 2,140  156 partial      │
│    [ Retry partial ]                                                          │
│                                                                               │
│  Users        <search> · list · impersonate (audited)                         │
│  Feature flags   ENABLE_INTRADAY  [x]   ENABLE_ML_RANK  [x]   LLM_NARR  [x]   │
└──────────────────────────────────────────────────────────────────────────────┘
```

---

## 11. Interaction / UX Rules

- **Everything is keyboard-navigable.** `?` opens a shortcuts sheet on every page.
- **Live updates via WebSocket.** Signals stream in during a scan run; the Scanner table auto-updates with a subtle highlight and a `[Show 12 new] ` pill.
- **Loading states are skeletons, not spinners.** Skeletons match the final layout to avoid layout shift.
- **Empty states have next actions**, not just illustrations. e.g., an empty watchlist offers "Add from today's top signals".
- **Numbers are locale-aware.** Indian users see 1,00,000; US users see 100,000. Currency symbol derived from the exchange.
- **Colors follow the palette in `dataviz/references/palette.md`**, mapped to bull/bear once (green/red) and reused everywhere for consistency. Score bars use a sequential scale, not raw green/red.
- **Reduced-motion** respected: no animated transitions when `prefers-reduced-motion` is set.
- **Accessibility**: WCAG AA contrast in both themes; all interactive elements have visible focus rings; the SignalDrawer traps focus and is dismissable with `Esc`.

## 12. Design System Notes

- Base grid: 8px.
- Typography: `Inter` for UI, `IBM Plex Mono` for numbers in tables.
- Icon set: `lucide`.
- Components sourced from a shadcn-style primitive layer (`components/ui`) with Tailwind tokens; no external component library dictates our styles.
- Score badge uses six tiers with fixed colors: 90+ elite, 80+ strong, 70+ good, 60+ okay, 50+ weak, <50 fail.
- Chart theme: single stroke width for candles, thin gridlines, no fills under wicks; overlays each get a distinct hue from the palette, never green/red (reserved for bull/bear price semantics).
