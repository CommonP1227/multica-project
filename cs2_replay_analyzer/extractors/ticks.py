"""
Tick-level data extractor.

Extracts per-tick player state: position, view angles, velocity,
duck amount, health, armor, and equipment.
"""

from __future__ import annotations

import math
import pandas as pd

from ..models import PlayerTickData, Vector3, ViewAngle


# demoparser2 property names for tick-level player data
TICK_PROPS = [
    "X", "Y", "Z",                          # position
    "pitch", "yaw",                          # view angles
    "velocity_X", "velocity_Y", "velocity_Z", # velocity components
    "m_flDuckAmount",                        # crouch amount (0.0 - 1.0)
    "m_iHealth",                             # current health
    "m_ArmorValue",                          # armor points
    "m_iTeamNum",                            # team (2=T, 3=CT)
    "m_bHasHelmet",                          # helmet equipped
    "m_bHasDefuser",                         # defuse kit
]

# Friendly team name mapping
TEAM_NAMES = {0: "unassigned", 1: "spectator", 2: "T", 3: "CT"}


def _safe_float(val, default: float = 0.0) -> float:
    """Convert a value to float, returning default on NaN or error."""
    try:
        f = float(val)
        return default if math.isnan(f) else f
    except (TypeError, ValueError):
        return default


def _safe_int(val, default: int = 0) -> int:
    """Convert a value to int, returning default on error."""
    try:
        return int(val)
    except (TypeError, ValueError):
        return default


def _safe_bool(val, default: bool = False) -> bool:
    """Convert a value to bool, returning default on error."""
    try:
        return bool(val)
    except (TypeError, ValueError):
        return default


def extract_tick_data(df: pd.DataFrame) -> list[PlayerTickData]:
    """Convert a demoparser2 tick DataFrame into PlayerTickData objects.

    Args:
        df: DataFrame returned by DemoParser.parse_ticks() with TICK_PROPS.

    Returns:
        List of PlayerTickData objects, one per player per tick.
    """
    if df is None or df.empty:
        return []

    results: list[PlayerTickData] = []

    for _, row in df.iterrows():
        tick = _safe_int(row.get("tick", 0))
        steamid = _safe_int(row.get("steamid", 0))
        name = str(row.get("name", ""))

        position = Vector3(
            x=_safe_float(row.get("X", 0.0)),
            y=_safe_float(row.get("Y", 0.0)),
            z=_safe_float(row.get("Z", 0.0)),
        )

        view_angle = ViewAngle(
            pitch=_safe_float(row.get("pitch", 0.0)),
            yaw=_safe_float(row.get("yaw", 0.0)),
        )

        # Compute speed from velocity components
        vx = _safe_float(row.get("velocity_X", 0.0))
        vy = _safe_float(row.get("velocity_Y", 0.0))
        vz = _safe_float(row.get("velocity_Z", 0.0))
        speed = math.sqrt(vx * vx + vy * vy + vz * vz)

        team_num = _safe_int(row.get("m_iTeamNum", 0))

        ptd = PlayerTickData(
            tick=tick,
            steamid=steamid,
            player_name=name,
            position=position,
            view_angle=view_angle,
            velocity=speed,
            duck_amount=_safe_float(row.get("m_flDuckAmount", 0.0)),
            health=_safe_int(row.get("m_iHealth", 100)),
            armor=_safe_int(row.get("m_ArmorValue", 0)),
            team=TEAM_NAMES.get(team_num, str(team_num)),
            is_alive=_safe_int(row.get("m_iHealth", 100)) > 0,
            has_helmet=_safe_bool(row.get("m_bHasHelmet", False)),
            has_defuser=_safe_bool(row.get("m_bHasDefuser", False)),
        )
        results.append(ptd)

    return results
