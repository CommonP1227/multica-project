"""
Game event extractors.

Extracts kill events (player_death) and grenade events from the demo.
"""

from __future__ import annotations

import math
import pandas as pd

from ..models import KillEvent, GrenadeEvent, Vector3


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


def _safe_bool(val, default: bool = False) -> bool:
    try:
        return bool(val)
    except (TypeError, ValueError):
        return default


def extract_kills(df: pd.DataFrame) -> list[KillEvent]:
    """Extract kill events from a player_death event DataFrame.

    Args:
        df: DataFrame returned by DemoParser.parse_event("player_death").

    Returns:
        List of KillEvent objects.
    """
    if df is None or df.empty:
        return []

    kills: list[KillEvent] = []

    for _, row in df.iterrows():
        tick = _safe_int(row.get("tick", 0))

        # Attacker info
        attacker_sid = _safe_int(row.get("attacker_steamid", 0))
        attacker_name = str(row.get("attacker_name", ""))

        # Victim info
        victim_sid = _safe_int(row.get("user_steamid", row.get("victim_steamid", 0)))
        victim_name = str(row.get("user_name", row.get("victim_name", "")))

        # Weapon and flags
        weapon = str(row.get("weapon", ""))

        ke = KillEvent(
            tick=tick,
            attacker_steamid=attacker_sid,
            attacker_name=attacker_name,
            victim_steamid=victim_sid,
            victim_name=victim_name,
            weapon=weapon,
            headshot=_safe_bool(row.get("headshot", False)),
            penetrated=_safe_bool(row.get("penetrated", False)),
            no_scope=_safe_bool(row.get("noscope", False)),
            through_smoke=_safe_bool(row.get("thrusmoke", False)),
            attacker_blind=_safe_bool(row.get("attackerblind", False)),
        )

        # Flash assister
        flash_sid = _safe_int(row.get("flash_assister_steamid", 0))
        if flash_sid:
            ke.flash_assister_steamid = flash_sid

        # Assister
        assister_sid = _safe_int(row.get("assister_steamid", 0))
        if assister_sid:
            ke.assister_steamid = assister_sid

        kills.append(ke)

    return kills


def extract_grenades(df: pd.DataFrame) -> list[GrenadeEvent]:
    """Extract grenade events from a grenades DataFrame.

    Args:
        df: DataFrame returned by DemoParser.parse_grenades().

    Returns:
        List of GrenadeEvent objects.
    """
    if df is None or df.empty:
        return []

    grenades: list[GrenadeEvent] = []

    for _, row in df.iterrows():
        tick = _safe_int(row.get("tick", 0))
        thrower_sid = _safe_int(row.get("user_steamid", row.get("steamid", 0)))
        thrower_name = str(row.get("user_name", row.get("name", "")))

        # Grenade type may be in 'weapon' or 'grenade_type' column
        grenade_type = str(row.get("weapon", row.get("grenade_type", "unknown")))

        throw_pos = Vector3(
            x=_safe_float(row.get("X", 0.0)),
            y=_safe_float(row.get("Y", 0.0)),
            z=_safe_float(row.get("Z", 0.0)),
        )

        # Detonation position (may not exist for all grenade types)
        det_x = row.get("detonation_x", row.get("end_X", None))
        det_y = row.get("detonation_y", row.get("end_Y", None))
        det_z = row.get("detonation_z", row.get("end_Z", None))

        det_pos = None
        if det_x is not None and det_y is not None and det_z is not None:
            det_pos = Vector3(
                x=_safe_float(det_x),
                y=_safe_float(det_y),
                z=_safe_float(det_z),
            )

        ge = GrenadeEvent(
            tick=tick,
            thrower_steamid=thrower_sid,
            thrower_name=thrower_name,
            grenade_type=grenade_type,
            throw_position=throw_pos,
            detonation_position=det_pos,
        )
        grenades.append(ge)

    return grenades
