"""Data engine: fetches market data / news and runs the strategy engine.

Runs on the main Qt thread, driven by a QTimer (see app.py). yfinance's network
backend (curl_cffi) is not reliably safe to call from a background QThread on
Windows - it produced hard access-violation crashes there - so refreshes happen
synchronously on a timer instead. Each refresh takes ~1-2s, which is an acceptable
brief pause for a widget that only needs to update every tens of seconds.
"""
from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QObject, Signal

from .. import config, market_data, news, risk, strategies


@dataclass
class RefreshResult:
    symbol: str
    spec: config.ContractSpec
    snapshot: market_data.Snapshot | None
    ensemble: strategies.Ensemble
    trade_plan: risk.TradePlan | None
    headlines: list[news.Headline]


class Engine(QObject):
    resultReady = Signal(object)   # RefreshResult
    errorOccurred = Signal(str)
    refreshing = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.symbol = config.DEFAULT_SYMBOL
        self.account_balance = 25000.0  # CME Futures Challenge starting balance
        self.risk_pct = 1.0

    def set_symbol(self, symbol: str) -> None:
        self.symbol = symbol
        self.refresh()

    def set_balance(self, balance: float) -> None:
        self.account_balance = balance

    def set_risk_pct(self, pct: float) -> None:
        self.risk_pct = pct

    def refresh(self) -> None:
        self.refreshing.emit()
        try:
            spec = config.CONTRACTS[self.symbol]
            data = market_data.fetch_multi_timeframe(spec.yahoo_ticker)
            daily = data.get("1d")
            snapshot = market_data.snapshot_from_daily(daily) if daily is not None else None
            ensemble = strategies.run_all(data)

            direction = None
            if ensemble.bias in ("BUY", "STRONG BUY"):
                direction = "BUY"
            elif ensemble.bias in ("SELL", "STRONG SELL"):
                direction = "SELL"

            sizing_df = data.get("15m")
            trade_plan = None
            if direction and sizing_df is not None:
                trade_plan = risk.build_trade_plan(
                    sizing_df, spec, direction, self.account_balance, self.risk_pct
                )

            headlines = news.fetch_headlines(spec)

            self.resultReady.emit(
                RefreshResult(
                    symbol=self.symbol,
                    spec=spec,
                    snapshot=snapshot,
                    ensemble=ensemble,
                    trade_plan=trade_plan,
                    headlines=headlines,
                )
            )
        except Exception as exc:  # noqa: BLE001 - report to UI instead of raising into the timer
            self.errorOccurred.emit(str(exc))
