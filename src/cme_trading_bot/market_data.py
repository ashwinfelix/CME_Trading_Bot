"""Live OHLC candle data for CME futures, sourced from Yahoo Finance (free, no API key).

Yahoo's continuous-contract futures tickers (ES=F, CL=F, GC=F, ...) track the same
underlying market your CME/CQG simulator prices are drawn from, just via a different
(free, delayed) feed - this app never touches your simulator account directly.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass

import pandas as pd
import yfinance as yf

logger = logging.getLogger(__name__)


class DataUnavailableError(RuntimeError):
    pass


@dataclass
class Snapshot:
    last_price: float
    prev_close: float
    change: float
    change_pct: float


def fetch_ohlc(yahoo_ticker: str, period: str, interval: str) -> pd.DataFrame:
    """Fetch OHLCV candles. Raises DataUnavailableError on failure/empty result."""
    try:
        df = yf.Ticker(yahoo_ticker).history(period=period, interval=interval, auto_adjust=False)
    except Exception as exc:  # noqa: BLE001 - surface any network/library error uniformly
        raise DataUnavailableError(f"failed to fetch {yahoo_ticker} ({interval}): {exc}") from exc
    if df is None or df.empty:
        raise DataUnavailableError(f"no data returned for {yahoo_ticker} ({interval})")
    return df.dropna(subset=["Open", "High", "Low", "Close"])


def fetch_multi_timeframe(yahoo_ticker: str) -> dict[str, pd.DataFrame]:
    """Fetch the timeframes the strategy engine needs, one Yahoo call each.

    Any single timeframe that fails is dropped rather than aborting the whole
    refresh - strategies that need it are simply skipped for this cycle.
    """
    requests = {
        "1m": ("1d", "1m"),
        "5m": ("5d", "5m"),
        "15m": ("5d", "15m"),
        "1d": ("2y", "1d"),
    }
    out: dict[str, pd.DataFrame] = {}
    for label, (period, interval) in requests.items():
        try:
            out[label] = fetch_ohlc(yahoo_ticker, period, interval)
        except DataUnavailableError as exc:
            logger.warning("%s", exc)
    if not out:
        raise DataUnavailableError(f"no timeframe data available for {yahoo_ticker}")
    return out


def snapshot_from_daily(df: pd.DataFrame) -> Snapshot:
    last_price = float(df["Close"].iloc[-1])
    prev_close = float(df["Close"].iloc[-2]) if len(df) > 1 else last_price
    change = last_price - prev_close
    change_pct = (change / prev_close * 100) if prev_close else 0.0
    return Snapshot(last_price, prev_close, change, change_pct)
