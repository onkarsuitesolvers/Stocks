"use client";

import { useEffect, useRef } from "react";
import {
  ColorType,
  CrosshairMode,
  LineStyle,
  createChart,
  type IChartApi,
  type SeriesMarker,
  type Time,
  type UTCTimestamp,
} from "lightweight-charts";
import type { SymbolAnalysisResponse } from "@/lib/api";

function toTimestamp(iso: string): UTCTimestamp {
  return Math.floor(new Date(iso).getTime() / 1000) as UTCTimestamp;
}

interface ThemeColors {
  border: string;
  muted: string;
  bull: string;
  bear: string;
}

function readThemeColors(): ThemeColors {
  if (typeof window === "undefined") {
    return { border: "#e2e8f0", muted: "#64748b", bull: "#16a34a", bear: "#dc2626" };
  }
  const style = getComputedStyle(document.documentElement);
  const rgb = (name: string) =>
    `rgb(${style.getPropertyValue(name).trim().split(/\s+/).join(",")})`;
  return {
    border: rgb("--border"),
    muted: rgb("--muted"),
    bull: rgb("--bull"),
    bear: rgb("--bear"),
  };
}

const EMA_COLORS: Record<number, string> = {
  5: "#f97316",
  9: "#eab308",
  20: "#22c55e",
  50: "#3b82f6",
  100: "#8b5cf6",
  200: "#ec4899",
};

const BIAS_COLOR: Record<string, string> = {
  bullish: "#16a34a",
  bearish: "#dc2626",
  neutral: "#eab308",
};

const DEFAULT_MAS = [20, 50, 200];

export function AnalysisChart({
  data,
  selectedMAs = DEFAULT_MAS,
}: {
  data: SymbolAnalysisResponse;
  selectedMAs?: number[];
}) {
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const container = containerRef.current;
    if (!container || data.candles.length === 0) return undefined;

    const colors = readThemeColors();
    const chart: IChartApi = createChart(container, {
      layout: {
        background: { type: ColorType.Solid, color: "transparent" },
        textColor: colors.muted,
      },
      grid: { vertLines: { color: colors.border }, horzLines: { color: colors.border } },
      crosshair: { mode: CrosshairMode.Normal },
      rightPriceScale: { borderColor: colors.border },
      timeScale: { borderColor: colors.border },
      autoSize: true,
    });

    const candleSeries = chart.addCandlestickSeries({
      upColor: colors.bull,
      downColor: colors.bear,
      borderVisible: false,
      wickUpColor: colors.bull,
      wickDownColor: colors.bear,
    });
    candleSeries.setData(
      data.candles.map((c) => ({
        time: toTimestamp(c.ts),
        open: c.o,
        high: c.h,
        low: c.l,
        close: c.c,
      })),
    );

    for (const period of selectedMAs) {
      const values = data.overlays[`ema_${period}`];
      if (!values) continue;
      const line = chart.addLineSeries({
        color: EMA_COLORS[period] ?? colors.muted,
        lineWidth: 1,
        title: `EMA ${period}`,
        priceLineVisible: false,
        lastValueVisible: false,
      });
      line.setData(
        data.candles
          .map((c, i) => ({ time: toTimestamp(c.ts), value: values[i] }))
          .filter((p): p is { time: UTCTimestamp; value: number } => p.value != null),
      );
    }

    const lastIndex = data.candles.length - 1;
    const lastCandle = data.candles[lastIndex];
    if (!lastCandle) return undefined;
    const lastTime = toTimestamp(lastCandle.ts);
    for (const line of data.trendlines) {
      const extendedPrice = line.start.price + line.slope * (lastIndex - line.start.index);
      const series = chart.addLineSeries({
        color: line.kind === "resistance" ? colors.bear : colors.bull,
        lineWidth: 2,
        lineStyle: LineStyle.Dashed,
        priceLineVisible: false,
        lastValueVisible: false,
        title: line.kind,
      });
      series.setData([
        { time: toTimestamp(line.start.ts), value: line.start.price },
        { time: lastTime, value: extendedPrice },
      ]);
    }

    for (const level of data.support_resistance.slice(0, 8)) {
      candleSeries.createPriceLine({
        price: level.price,
        color: level.kind === "resistance" ? colors.bear : colors.bull,
        lineWidth: 1,
        lineStyle: LineStyle.Dotted,
        axisLabelVisible: true,
        title: `${level.kind === "resistance" ? "R" : "S"} ${level.strength.toFixed(2)}`,
      });
    }

    const markers: SeriesMarker<Time>[] = [];
    for (const pattern of data.chart_patterns) {
      const color = BIAS_COLOR[pattern.bias] ?? colors.muted;
      for (const point of pattern.points) {
        markers.push({
          time: toTimestamp(point.ts),
          position: pattern.bias === "bearish" ? "aboveBar" : "belowBar",
          color,
          shape: "circle",
          text: point.label,
        });
      }
    }
    for (const pattern of data.harmonic_patterns) {
      const color = pattern.bias === "bullish" ? colors.bull : colors.bear;
      for (const point of pattern.points) {
        markers.push({
          time: toTimestamp(point.ts),
          position: pattern.bias === "bullish" ? "belowBar" : "aboveBar",
          color,
          shape: "square",
          text: point.label,
        });
      }
    }
    markers.sort((a, b) => (a.time as number) - (b.time as number));
    candleSeries.setMarkers(markers);

    return () => {
      chart.remove();
    };
  }, [data, selectedMAs]);

  return <div ref={containerRef} className="h-[520px] w-full" />;
}
