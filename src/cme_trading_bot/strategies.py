"""Ten independent signal strategies plus an ensemble aggregator.

Each strategy is intentionally simple and explainable - this is a decision-support
tool, not a black box. Every strategy returns BUY / SELL / HOLD with a confidence
(0-1) and a one-line reason so you can see *why* before you act on it.
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from . import indicators as ind

BUY, SELL, HOLD = "BUY", "SELL", "HOLD"


@dataclass
class StrategyResult:
    name: str
    timeframe: str
    signal: str
    confidence: float
    reason: str


def _missing(name: str, timeframe: str) -> StrategyResult:
    return StrategyResult(name, timeframe, HOLD, 0.0, "data unavailable this cycle")


def _need(data: dict[str, pd.DataFrame], tf: str, min_rows: int) -> pd.DataFrame | None:
    df = data.get(tf)
    if df is None or len(df) < min_rows:
        return None
    return df


# 1. EMA 9/21 crossover - short-term trend
def ema_crossover(data: dict[str, pd.DataFrame]) -> StrategyResult:
    name, tf = "EMA 9/21 Crossover", "5m"
    df = _need(data, tf, 25)
    if df is None:
        return _missing(name, tf)
    fast, slow = ind.ema(df["Close"], 9), ind.ema(df["Close"], 21)
    up_now, up_prev = fast.iloc[-1] > slow.iloc[-1], fast.iloc[-2] > slow.iloc[-2]
    if up_now and not up_prev:
        return StrategyResult(name, tf, BUY, 0.7, "EMA9 just crossed above EMA21")
    if not up_now and up_prev:
        return StrategyResult(name, tf, SELL, 0.7, "EMA9 just crossed below EMA21")
    if up_now:
        return StrategyResult(name, tf, BUY, 0.4, "EMA9 remains above EMA21")
    return StrategyResult(name, tf, SELL, 0.4, "EMA9 remains below EMA21")


# 2. EMA 50/200 golden/death cross - position-level trend
def golden_cross(data: dict[str, pd.DataFrame]) -> StrategyResult:
    name, tf = "EMA 50/200 Golden/Death Cross", "1d"
    df = _need(data, tf, 205)
    if df is None:
        return _missing(name, tf)
    fast, slow = ind.ema(df["Close"], 50), ind.ema(df["Close"], 200)
    up_now, up_prev = fast.iloc[-1] > slow.iloc[-1], fast.iloc[-2] > slow.iloc[-2]
    if up_now and not up_prev:
        return StrategyResult(name, tf, BUY, 0.9, "golden cross: EMA50 just crossed above EMA200")
    if not up_now and up_prev:
        return StrategyResult(name, tf, SELL, 0.9, "death cross: EMA50 just crossed below EMA200")
    if up_now:
        return StrategyResult(name, tf, BUY, 0.5, "long-term trend is up (EMA50 > EMA200)")
    return StrategyResult(name, tf, SELL, 0.5, "long-term trend is down (EMA50 < EMA200)")


# 3. RSI(14) mean reversion
def rsi_mean_reversion(data: dict[str, pd.DataFrame]) -> StrategyResult:
    name, tf = "RSI(14) Mean Reversion", "15m"
    df = _need(data, tf, 20)
    if df is None:
        return _missing(name, tf)
    r = ind.rsi(df["Close"], 14).iloc[-1]
    if r < 30:
        return StrategyResult(name, tf, BUY, min(0.9, (30 - r) / 30 + 0.5), f"RSI {r:.0f} oversold")
    if r > 70:
        return StrategyResult(name, tf, SELL, min(0.9, (r - 70) / 30 + 0.5), f"RSI {r:.0f} overbought")
    return StrategyResult(name, tf, HOLD, 0.2, f"RSI {r:.0f} neutral")


# 4. MACD crossover
def macd_crossover(data: dict[str, pd.DataFrame]) -> StrategyResult:
    name, tf = "MACD Crossover", "1d"
    df = _need(data, tf, 35)
    if df is None:
        return _missing(name, tf)
    macd_line, signal_line, _ = ind.macd(df["Close"])
    up_now = macd_line.iloc[-1] > signal_line.iloc[-1]
    up_prev = macd_line.iloc[-2] > signal_line.iloc[-2]
    if up_now and not up_prev:
        return StrategyResult(name, tf, BUY, 0.75, "MACD just crossed above signal line")
    if not up_now and up_prev:
        return StrategyResult(name, tf, SELL, 0.75, "MACD just crossed below signal line")
    if up_now:
        return StrategyResult(name, tf, BUY, 0.35, "MACD above signal line")
    return StrategyResult(name, tf, SELL, 0.35, "MACD below signal line")


# 5. Bollinger Band mean-reversion (touch/pierce a band)
def bollinger_reversion(data: dict[str, pd.DataFrame]) -> StrategyResult:
    name, tf = "Bollinger Band Reversion", "15m"
    df = _need(data, tf, 25)
    if df is None:
        return _missing(name, tf)
    mid, upper, lower = ind.bollinger_bands(df["Close"], 20, 2.0)
    price = df["Close"].iloc[-1]
    if price <= lower.iloc[-1]:
        return StrategyResult(name, tf, BUY, 0.65, "price at/below lower Bollinger Band")
    if price >= upper.iloc[-1]:
        return StrategyResult(name, tf, SELL, 0.65, "price at/above upper Bollinger Band")
    return StrategyResult(name, tf, HOLD, 0.15, "price inside Bollinger Bands")


# 6. Bollinger Band squeeze breakout
def bollinger_breakout(data: dict[str, pd.DataFrame]) -> StrategyResult:
    name, tf = "Bollinger Band Breakout", "1d"
    df = _need(data, tf, 40)
    if df is None:
        return _missing(name, tf)
    mid, upper, lower = ind.bollinger_bands(df["Close"], 20, 2.0)
    width = (upper - lower) / mid
    squeeze = width.iloc[-20:-1].mean()
    price, prev_price = df["Close"].iloc[-1], df["Close"].iloc[-2]
    if width.iloc[-1] > squeeze and prev_price <= upper.iloc[-2] and price > upper.iloc[-1]:
        return StrategyResult(name, tf, BUY, 0.7, "breakout above upper band after a squeeze")
    if width.iloc[-1] > squeeze and prev_price >= lower.iloc[-2] and price < lower.iloc[-1]:
        return StrategyResult(name, tf, SELL, 0.7, "breakdown below lower band after a squeeze")
    return StrategyResult(name, tf, HOLD, 0.1, "no band breakout")


# 7. Support/Resistance breakout (rolling swing high/low)
def support_resistance_breakout(data: dict[str, pd.DataFrame]) -> StrategyResult:
    name, tf = "Support/Resistance Breakout", "15m"
    df = _need(data, tf, 25)
    if df is None:
        return _missing(name, tf)
    support, resistance = ind.rolling_support_resistance(df, 20)
    price = df["Close"].iloc[-1]
    r, s = resistance.iloc[-1], support.iloc[-1]
    if price > r:
        return StrategyResult(name, tf, BUY, 0.75, f"price broke above resistance {r:.2f}")
    if price < s:
        return StrategyResult(name, tf, SELL, 0.75, f"price broke below support {s:.2f}")
    dist_to_r = (r - price) / price if price else 0
    dist_to_s = (price - s) / price if price else 0
    if dist_to_r < 0.001:
        return StrategyResult(name, tf, HOLD, 0.3, f"approaching resistance {r:.2f}")
    if dist_to_s < 0.001:
        return StrategyResult(name, tf, HOLD, 0.3, f"approaching support {s:.2f}")
    return StrategyResult(name, tf, HOLD, 0.1, f"range-bound between support {s:.2f} / resistance {r:.2f}")


# 8. Donchian channel breakout (turtle-style)
def donchian_breakout(data: dict[str, pd.DataFrame]) -> StrategyResult:
    name, tf = "Donchian Channel Breakout", "1d"
    df = _need(data, tf, 25)
    if df is None:
        return _missing(name, tf)
    upper, lower = ind.donchian(df, 20)
    price = df["Close"].iloc[-1]
    if price >= upper.iloc[-2]:
        return StrategyResult(name, tf, BUY, 0.7, "new 20-day high (Donchian breakout)")
    if price <= lower.iloc[-2]:
        return StrategyResult(name, tf, SELL, 0.7, "new 20-day low (Donchian breakdown)")
    return StrategyResult(name, tf, HOLD, 0.1, "inside 20-day Donchian channel")


# 9. VWAP trend/reversion
def vwap_trend(data: dict[str, pd.DataFrame]) -> StrategyResult:
    name, tf = "VWAP Trend", "5m"
    df = _need(data, tf, 10)
    if df is None:
        return _missing(name, tf)
    try:
        vw = ind.vwap(df)
    except Exception:
        return _missing(name, tf)
    price, v = df["Close"].iloc[-1], vw.iloc[-1]
    if pd.isna(v):
        return _missing(name, tf)
    pct = (price - v) / v * 100 if v else 0
    if pct > 0.05:
        return StrategyResult(name, tf, BUY, min(0.8, 0.4 + abs(pct) / 2), f"price {pct:.2f}% above session VWAP")
    if pct < -0.05:
        return StrategyResult(name, tf, SELL, min(0.8, 0.4 + abs(pct) / 2), f"price {pct:.2f}% below session VWAP")
    return StrategyResult(name, tf, HOLD, 0.15, "price near session VWAP")


# 10. Scalp momentum (fast EMA + rate of change on 1-minute bars)
def scalp_momentum(data: dict[str, pd.DataFrame]) -> StrategyResult:
    name, tf = "Scalp Momentum", "1m"
    df = _need(data, tf, 20)
    if df is None:
        return _missing(name, tf)
    fast, slow = ind.ema(df["Close"], 5), ind.ema(df["Close"], 13)
    momentum = ind.roc(df["Close"], 5).iloc[-1]
    trend_up = fast.iloc[-1] > slow.iloc[-1]
    if trend_up and momentum > 0.03:
        return StrategyResult(name, tf, BUY, min(0.85, 0.5 + momentum / 2), f"fast uptrend, {momentum:.2f}% 5-bar ROC")
    if not trend_up and momentum < -0.03:
        return StrategyResult(name, tf, SELL, min(0.85, 0.5 + abs(momentum) / 2), f"fast downtrend, {momentum:.2f}% 5-bar ROC")
    return StrategyResult(name, tf, HOLD, 0.15, "no clean scalp momentum")


ALL_STRATEGIES = [
    ema_crossover,
    golden_cross,
    rsi_mean_reversion,
    macd_crossover,
    bollinger_reversion,
    bollinger_breakout,
    support_resistance_breakout,
    donchian_breakout,
    vwap_trend,
    scalp_momentum,
]


@dataclass
class Ensemble:
    bias: str            # STRONG BUY / BUY / NEUTRAL / SELL / STRONG SELL
    score: float          # -1..+1
    results: list[StrategyResult]


def run_all(data: dict[str, pd.DataFrame]) -> Ensemble:
    results = [strat(data) for strat in ALL_STRATEGIES]
    weighted = 0.0
    total_weight = 0.0
    for r in results:
        w = r.confidence
        if r.signal == BUY:
            weighted += w
        elif r.signal == SELL:
            weighted -= w
        total_weight += w
    score = weighted / total_weight if total_weight else 0.0

    if score >= 0.45:
        bias = "STRONG BUY"
    elif score >= 0.15:
        bias = "BUY"
    elif score <= -0.45:
        bias = "STRONG SELL"
    elif score <= -0.15:
        bias = "SELL"
    else:
        bias = "NEUTRAL"

    return Ensemble(bias=bias, score=score, results=results)
