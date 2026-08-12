"""Static configuration: contract specs, settings loaded from .env, symbol metadata.

Margin figures are rough, illustrative approximations (they move with volatility and
change often) - always confirm the real number shown in your CQG/simulator account
panel before sizing a trade. They exist here only so the app can give you a ballpark
contract count; they are not a substitute for your broker's real margin figure.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent.parent / ".env")

NEWSAPI_KEY = os.getenv("NEWSAPI_KEY", "").strip()
REFRESH_INTERVAL_SECONDS = int(os.getenv("REFRESH_INTERVAL_SECONDS", "45") or 45)


@dataclass(frozen=True)
class ContractSpec:
    symbol: str          # CME ticker, e.g. "ES"
    yahoo_ticker: str    # Yahoo Finance continuous-contract ticker, e.g. "ES=F"
    name: str
    news_query: str
    point_value: float   # $ value of a 1.00 move in price
    tick_size: float      # smallest price increment
    tick_value: float     # $ value of one tick move
    approx_margin: float  # rough intraday margin per contract, USD


CONTRACTS: dict[str, ContractSpec] = {
    spec.symbol: spec
    for spec in [
        ContractSpec("ES", "ES=F", "E-mini S&P 500", "S&P 500 futures stock market", 50, 0.25, 12.50, 13200),
        ContractSpec("MES", "MES=F", "Micro E-mini S&P 500", "S&P 500 futures stock market", 5, 0.25, 1.25, 1320),
        ContractSpec("NQ", "NQ=F", "E-mini Nasdaq-100", "Nasdaq 100 futures tech stocks", 20, 0.25, 5.00, 17600),
        ContractSpec("MNQ", "MNQ=F", "Micro E-mini Nasdaq-100", "Nasdaq 100 futures tech stocks", 2, 0.25, 0.50, 1760),
        ContractSpec("YM", "YM=F", "E-mini Dow", "Dow Jones futures", 5, 1.0, 5.00, 8800),
        ContractSpec("MYM", "MYM=F", "Micro E-mini Dow", "Dow Jones futures", 0.5, 1.0, 0.50, 880),
        ContractSpec("RTY", "RTY=F", "E-mini Russell 2000", "Russell 2000 futures small cap", 50, 0.1, 5.00, 7700),
        ContractSpec("M2K", "M2K=F", "Micro E-mini Russell 2000", "Russell 2000 futures small cap", 5, 0.1, 0.50, 770),
        ContractSpec("CL", "CL=F", "Crude Oil WTI", "crude oil price WTI OPEC", 1000, 0.01, 10.00, 6600),
        ContractSpec("MCL", "MCL=F", "Micro Crude Oil", "crude oil price WTI OPEC", 100, 0.01, 1.00, 660),
        ContractSpec("GC", "GC=F", "Gold", "gold price bullion", 100, 0.1, 10.00, 11000),
        ContractSpec("MGC", "MGC=F", "Micro Gold", "gold price bullion", 10, 0.1, 1.00, 1100),
        ContractSpec("SI", "SI=F", "Silver", "silver price", 5000, 0.005, 25.00, 14000),
        ContractSpec("NG", "NG=F", "Natural Gas", "natural gas price", 10000, 0.001, 10.00, 2200),
        ContractSpec("ZN", "ZN=F", "10-Year T-Note", "treasury yields Fed rates bonds", 1000, 0.015625, 15.625, 2000),
        ContractSpec("ZB", "ZB=F", "30-Year T-Bond", "treasury yields Fed rates bonds", 1000, 0.03125, 31.25, 4000),
        ContractSpec("ZC", "ZC=F", "Corn", "corn price agriculture", 50, 0.25, 12.50, 1500),
        ContractSpec("ZS", "ZS=F", "Soybeans", "soybean price agriculture", 50, 0.25, 12.50, 3000),
        ContractSpec("6E", "6E=F", "Euro FX", "euro dollar forex ECB", 125000, 0.00005, 6.25, 2500),
        ContractSpec("6J", "6J=F", "Japanese Yen", "yen dollar forex Bank of Japan", 12500000, 0.0000005, 6.25, 2500),
    ]
}

DEFAULT_SYMBOL = "ES"
