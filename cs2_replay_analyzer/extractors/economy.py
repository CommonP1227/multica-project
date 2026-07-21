"""
Economy data extractor.

Extracts player economy state: balance, cash spent, equipment value.
"""

from __future__ import annotations

import math
import pandas as pd

from ..models import EconomySnapshot


# Economy-related properties
ECONOMY_PROPS = [
    "m_iAccount",              # current cash balance
    "m_iTotalCashSpent",       # total cash spent this half
    "m_iEquipmentValue",       # current equipment value
    "m_iTeamNum",              # team
]

TEAM_NAMES = {0: "unassigned", 1: "spectator", 2: "T", 3: "CT"}


def _safe_int(val, default: int = 0) -> int:
    try:
        return int(val)
    except (TypeError, ValueError):
        return default


def _safe_float(val, default: float = 0.0) -> float:
    try:
        f = float(val)
        return default if math.isnan(f) else f
    except (TypeError, ValueError):
        return default


def extract_economy(df: pd.DataFrame) -> list[EconomySnapshot]:
    """Extract economy snapshots from a tick DataFrame with economy props.

    Args:
        df: DataFrame returned by DemoParser.parse_ticks() with ECONOMY_PROPS.

    Returns:
        List of EconomySnapshot objects.
    """
    if df is None or df.empty:
        return []

    snapshots: list[EconomySnapshot] = []

    for _, row in df.iterrows():
        tick = _safe_int(row.get("tick", 0))
        steamid = _safe_int(row.get("steamid", 0))
        name = str(row.get("name", ""))
        team_num = _safe_int(row.get("m_iTeamNum", 0))

        snap = EconomySnapshot(
            tick=tick,
            steamid=steamid,
            player_name=name,
            balance=_safe_int(row.get("m_iAccount", 0)),
            total_cash_spent=_safe_int(row.get("m_iTotalCashSpent", 0)),
            equipment_value=_safe_int(row.get("m_iEquipmentValue", 0)),
            team=TEAM_NAMES.get(team_num, str(team_num)),
        )
        snapshots.append(snap)

    return snapshots
