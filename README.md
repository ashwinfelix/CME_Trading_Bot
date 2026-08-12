# CME Trading Bot - Signal Advisor Widget

A small always-on-top desktop buddy for the [CME Futures Challenge](https://www.cmegroup.com/futures_challenge/simulator).
It watches a futures contract you pick, runs 10 independent strategies against it, and shows a
buy/sell/hold recommendation with a suggested stop-loss, take-profit, and position size in a chat
bubble. The avatar turns green (bullish) or red (bearish) so you can tell the bias at a glance
without opening the panel.

**This tool is analysis-only.** It never logs into CME/CQG and never places trades - you stay in
full control and execute everything yourself in the simulator. See [Important limitations](#important-limitations) below.

## Why it doesn't log into the simulator

The Futures Challenge simulator is actually a third-party professional trading platform (CQG),
not a simple CME web page - its charts render on canvas/WebGL rather than as readable page text,
and it's the kind of real trading platform where bot-automation is fragile and best avoided. So
instead of watching your screen, the app pulls the same underlying market data independently and
for free from Yahoo Finance, and you tell it (via a dropdown) which contract you're currently
trading. Your CME login is never used or stored by this app.

## What it does

- **10 strategies**, each explainable in one line: EMA 9/21 crossover, EMA 50/200 golden/death
  cross, RSI(14) mean reversion, MACD crossover, Bollinger Band reversion, Bollinger Band
  breakout, support/resistance breakout, Donchian channel breakout, VWAP trend, and scalp
  momentum (1-minute EMA + rate-of-change).
- An **ensemble bias** (STRONG BUY / BUY / NEUTRAL / SELL / STRONG SELL) built from a
  confidence-weighted vote across all 10.
- A **trade plan** when there's a clear bias: entry, ATR-based stop-loss and take-profit,
  suggested contract count sized off your account balance and risk %, and approximate margin
  used/remaining.
- **News headlines** relevant to the contract (Yahoo Finance, no signup needed; optionally
  NewsAPI.org for broader coverage if you add a free key).
- Auto-refreshes on a timer (default 45s, configurable).

## Important limitations

- **Prices are Yahoo Finance's free feed**, not CQG's live feed - treat them as *close enough for
  analysis*, not as your fill price. Always check the real price/margin in your simulator before
  acting.
- **Margin figures are rough, illustrative approximations** per contract (see `config.py`) - they
  move with volatility and aren't official CME numbers. Use them for ballpark sizing only.
  Consider standard-sized contracts (ES, NQ, CL, GC...) too large for aggressive sizing on a
  $25,000 account at 1% risk - the micro contracts (MES, MNQ, MCL, MGC, M2K, MYM) size much more
  sensibly for a small account, which the app will show you.
- **Recommendation only** - the bot never clicks or submits anything in your simulator. You place
  every trade yourself.

## Setup (development)

Requires Python 3.10+ and [uv](https://docs.astral.sh/uv/).

```powershell
uv sync
uv run cme-trading-bot
```

Optional: copy `.env.example` to `.env` to set a `NEWSAPI_KEY` (free tier at newsapi.org) or
change `REFRESH_INTERVAL_SECONDS`. Neither is required - the app works out of the box.

> **Note on this machine specifically:** the C: drive here has almost no free space, so the dev
> virtual environment was created on `D:\venvs\cme-trading-bot` instead of the default `.venv`
> (`UV_CACHE_DIR`/`UV_PROJECT_ENVIRONMENT` pointed at D: during setup). If you free up C: later
> you can delete `D:\venvs\cme-trading-bot` and re-run `uv sync` normally.

## Using the app

- Click the floating avatar to open/close the info bubble. Drag the avatar to reposition it
  anywhere on screen.
- Pick your contract from the dropdown (matches CME ticker symbols: ES, MES, NQ, MNQ, YM, MYM,
  RTY, M2K, CL, MCL, GC, MGC, SI, NG, ZN, ZB, ZC, ZS, 6E, 6J).
- Enter your current account balance and risk % per trade (defaults to $25,000 - the Futures
  Challenge starting balance - and 1%) so position sizing matches your real account.
- Click **Quit** in the bubble to close the app.

## Building the .exe

```powershell
.\build_exe.ps1
```

This produces `D:\CME_Trading_Bot_dist\CME-Trading-Bot\CME-Trading-Bot.exe` (routed to D: for the
same disk-space reason as above - PyInstaller's usual "onefile" mode self-extracts to `%TEMP%` on
C: on every launch, which wouldn't work here, so this builds `--onedir` instead: a folder next to
the .exe with no runtime extraction step).

**To move or share it, copy the whole `CME-Trading-Bot` folder together** (the .exe depends on the
`_internal` folder next to it) - not just the .exe file by itself.

## Project layout

```
src/cme_trading_bot/
  config.py        contract specs (tick size/value, approx margin), .env settings
  indicators.py     EMA/SMA/RSI/MACD/Bollinger/ATR/Donchian/VWAP/ROC/Stochastic
  market_data.py    OHLC candles from Yahoo Finance across 4 timeframes
  news.py           headline fetching (Yahoo RSS, optional NewsAPI)
  strategies.py     the 10 strategies + ensemble aggregator
  risk.py           ATR-based stop/target + position sizing
  gui/widget.py     the floating avatar + chat bubble
  gui/worker.py     data engine (fetch + strategies + risk, driven by a QTimer)
  app.py            wires everything together and starts the Qt event loop
```
