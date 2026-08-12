"""Stop-loss / take-profit levels and position sizing.

Everything here is guidance derived from recent volatility (ATR) and the account
size/risk% you enter - it is not the authoritative margin or fill price. Always
cross-check the numbers your simulator actually shows before placing a trade.
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from . import indicators as ind
from .config import ContractSpec

BUY, SELL = "BUY", "SELL"


@dataclass
class TradePlan:
    direction: str
    entry: float
    stop: float
    target: float
    stop_distance: float
    target_distance: float
    atr: float
    contracts: int
    dollar_risk: float
    dollar_reward: float
    margin_used: float
    margin_available: float
    note: str = ""


def build_trade_plan(
    df_intraday: pd.DataFrame,
    spec: ContractSpec,
    direction: str,
    account_balance: float,
    risk_pct: float,
    reward_risk_ratio: float = 2.0,
    atr_multiple: float = 1.5,
) -> TradePlan | None:
    """direction must be BUY or SELL. Returns None if there isn't enough data.

    Uses an intraday timeframe (e.g. 15m bars) for ATR/entry, not the daily chart -
    a daily-bar ATR produces stop distances far wider than a short trading-challenge
    account can reasonably size for.
    """
    if direction not in (BUY, SELL) or len(df_intraday) < 15:
        return None

    a = ind.atr(df_intraday, 14).iloc[-1]
    entry = float(df_intraday["Close"].iloc[-1])
    if pd.isna(a) or a <= 0:
        return None

    stop_distance_points = a * atr_multiple
    target_distance_points = stop_distance_points * reward_risk_ratio

    if direction == BUY:
        stop = entry - stop_distance_points
        target = entry + target_distance_points
    else:
        stop = entry + stop_distance_points
        target = entry - target_distance_points

    dollar_risk_per_contract = stop_distance_points * spec.point_value
    dollar_reward_per_contract = target_distance_points * spec.point_value

    risk_budget = account_balance * (risk_pct / 100)
    contracts_by_risk = int(risk_budget // dollar_risk_per_contract) if dollar_risk_per_contract > 0 else 0
    contracts_by_margin = int(account_balance // spec.approx_margin) if spec.approx_margin > 0 else 0
    contracts = max(0, min(contracts_by_risk, contracts_by_margin))

    note = ""
    if contracts == 0:
        note = "0 contracts: risk budget or margin too small for 1 contract at current volatility"

    return TradePlan(
        direction=direction,
        entry=entry,
        stop=stop,
        target=target,
        stop_distance=stop_distance_points,
        target_distance=target_distance_points,
        atr=float(a),
        contracts=contracts,
        dollar_risk=contracts * dollar_risk_per_contract,
        dollar_reward=contracts * dollar_reward_per_contract,
        margin_used=contracts * spec.approx_margin,
        margin_available=account_balance - contracts * spec.approx_margin,
        note=note,
    )
