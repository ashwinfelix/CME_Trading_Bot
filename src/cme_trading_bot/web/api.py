"""FastAPI backend for the mobile/web version of the signal advisor.

Reuses the same config/market_data/strategies/risk/news modules as the desktop
widget (gui/worker.py) - this is the same analysis engine, just returned as JSON
over HTTP instead of pushed into a Qt widget, so it can be opened from a phone
browser and installed as a home-screen PWA.
"""
from __future__ import annotations

from dataclasses import asdict
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

from .. import config, market_data, news, risk, strategies

STATIC_DIR = Path(__file__).resolve().parent / "static"

app = FastAPI(title="CME Trading Bot")


@app.get("/api/symbols")
def get_symbols() -> list[dict]:
    return [
        {"symbol": spec.symbol, "name": spec.name}
        for spec in sorted(config.CONTRACTS.values(), key=lambda s: s.symbol)
    ]


@app.get("/api/signal")
def get_signal(symbol: str = config.DEFAULT_SYMBOL, balance: float = 25000.0, risk_pct: float = 1.0) -> dict:
    symbol = symbol.upper()
    spec = config.CONTRACTS.get(symbol)
    if spec is None:
        raise HTTPException(status_code=404, detail=f"unknown symbol {symbol!r}")

    try:
        data = market_data.fetch_multi_timeframe(spec.yahoo_ticker)
    except market_data.DataUnavailableError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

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
        trade_plan = risk.build_trade_plan(sizing_df, spec, direction, balance, risk_pct)

    headlines = news.fetch_headlines(spec)

    return {
        "symbol": symbol,
        "spec": asdict(spec),
        "snapshot": asdict(snapshot) if snapshot else None,
        "ensemble": {
            "bias": ensemble.bias,
            "score": ensemble.score,
            "results": [asdict(r) for r in ensemble.results],
        },
        "trade_plan": asdict(trade_plan) if trade_plan else None,
        "headlines": [asdict(h) for h in headlines],
        "refresh_interval_seconds": config.REFRESH_INTERVAL_SECONDS,
    }


app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")


def main() -> int:
    import os

    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
