"""
Demo parser wrapper for the CS2 AI Coach backend.

Wraps cs2_replay_analyzer to extract simplified data for demo-stage analysis.
"""

from __future__ import annotations

import sys
import os
import logging
import math
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import Optional

# Add parent directory to path so we can import cs2_replay_analyzer
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from cs2_replay_analyzer.parser import CS2DemoParser
from cs2_replay_analyzer.models import (
    DemoAnalysisResult, KillEvent, PlayerTickData, EconomySnapshot, GrenadeEvent
)

logger = logging.getLogger(__name__)


@dataclass
class SimplifiedKill:
    """Simplified kill data for LLM analysis."""
    tick: int
    attacker_name: str
    victim_name: str
    weapon: str
    headshot: bool
    attacker_speed: float = 0.0  # speed at kill tick


@dataclass
class SimplifiedViewAngle:
    """Simplified view angle sample."""
    tick: int
    player_name: str
    pitch: float
    yaw: float


@dataclass
class SimplifiedVelocity:
    """Simplified velocity sample."""
    tick: int
    player_name: str
    speed: float


@dataclass
class SimplifiedEconomy:
    """Simplified economy snapshot."""
    tick: int
    player_name: str
    balance: int
    equipment_value: int
    team: str


@dataclass
class SimplifiedGrenade:
    """Simplified grenade event."""
    tick: int
    thrower_name: str
    grenade_type: str


@dataclass
class PlayerStats:
    """Aggregated player statistics."""
    player_name: str
    total_kills: int = 0
    total_deaths: int = 0
    headshot_kills: int = 0
    kd_ratio: float = 0.0
    headshot_rate: float = 0.0


@dataclass
class ParsedDemoData:
    """Simplified demo data for LLM analysis.

    Contains only the fields needed for demo-stage coaching analysis,
    keeping token usage low for LLM calls.
    """
    map_name: str = ""
    tick_rate: float = 0.0
    total_ticks: int = 0
    player_name: str = ""  # The player being analyzed (first player found or specified)

    # Simplified data arrays
    kills: list[SimplifiedKill] = field(default_factory=list)
    view_angles: list[SimplifiedViewAngle] = field(default_factory=list)
    velocities: list[SimplifiedVelocity] = field(default_factory=list)
    economy: list[SimplifiedEconomy] = field(default_factory=list)
    grenades: list[SimplifiedGrenade] = field(default_factory=list)

    # Aggregated stats
    player_stats: Optional[PlayerStats] = None

    def to_dict(self) -> dict:
        """Convert to dict for JSON serialization."""
        return asdict(self)

    def to_json(self, indent: int = 2) -> str:
        """Serialize to JSON."""
        import json
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)


def parse_demo(
    demo_path: str | Path,
    player_name: Optional[str] = None,
    tick_interval: int = 64,
) -> ParsedDemoData:
    """Parse a .dem file and return simplified data for LLM analysis.

    Args:
        demo_path: Path to the .dem file.
        player_name: Player to focus analysis on. If None, uses the first player found.
        tick_interval: Sample every N ticks for view angle/velocity data.
            64 = ~1/sec for 64-tick demos.

    Returns:
        ParsedDemoData with simplified fields.
    """
    parser = CS2DemoParser(demo_path)
    result = parser.parse(tick_interval=tick_interval)

    # Build simplified data
    parsed = ParsedDemoData(
        map_name=result.match_info.map_name,
        tick_rate=result.match_info.tick_rate,
        total_ticks=result.match_info.playback_ticks,
    )

    # Find target player
    player_steamid = _find_target_player(result, player_name)
    if player_steamid:
        parsed.player_name = _get_player_name(result, player_steamid)
    elif result.player_ticks:
        # Default to first player
        player_steamid = result.player_ticks[0].steamid
        parsed.player_name = result.player_ticks[0].player_name

    # Build speed lookup for kills (tick+steamid -> speed)
    speed_lookup: dict[tuple[int, int], float] = {}
    for pt in result.player_ticks:
        if pt.steamid == player_steamid:
            speed_lookup[(pt.tick, pt.steamid)] = pt.velocity

    # Simplified kills (only for target player)
    for kill in result.kills:
        if kill.attacker_steamid == player_steamid or kill.victim_steamid == player_steamid:
            attacker_speed = speed_lookup.get((kill.tick, kill.attacker_steamid), 0.0)
            parsed.kills.append(SimplifiedKill(
                tick=kill.tick,
                attacker_name=kill.attacker_name,
                victim_name=kill.victim_name,
                weapon=kill.weapon,
                headshot=kill.headshot,
                attacker_speed=round(attacker_speed, 1),
            ))

    # Simplified view angles (only target player)
    for pt in result.player_ticks:
        if pt.steamid == player_steamid:
            parsed.view_angles.append(SimplifiedViewAngle(
                tick=pt.tick,
                player_name=pt.player_name,
                pitch=round(pt.view_angle.pitch, 2),
                yaw=round(pt.view_angle.yaw, 2),
            ))
            parsed.velocities.append(SimplifiedVelocity(
                tick=pt.tick,
                player_name=pt.player_name,
                speed=round(pt.velocity, 1),
            ))

    # Simplified economy (only target player)
    for econ in result.economy:
        if econ.steamid == player_steamid:
            parsed.economy.append(SimplifiedEconomy(
                tick=econ.tick,
                player_name=econ.player_name,
                balance=econ.balance,
                equipment_value=econ.equipment_value,
                team=econ.team,
            ))

    # Simplified grenades (only target player)
    for grenade in result.grenades:
        if grenade.thrower_steamid == player_steamid:
            parsed.grenades.append(SimplifiedGrenade(
                tick=grenade.tick,
                thrower_name=grenade.thrower_name,
                grenade_type=grenade.grenade_type,
            ))

    # Compute player stats
    parsed.player_stats = _compute_player_stats(result, player_steamid)

    logger.info(
        "Parsed demo: map=%s, player=%s, kills=%d, view_angles=%d, velocities=%d",
        parsed.map_name, parsed.player_name,
        len(parsed.kills), len(parsed.view_angles), len(parsed.velocities),
    )

    return parsed


def _find_target_player(result: DemoAnalysisResult, player_name: Optional[str]) -> Optional[int]:
    """Find the target player's steamid by name, or return None."""
    if not player_name:
        return None

    player_name_lower = player_name.lower()
    for pt in result.player_ticks:
        if pt.player_name.lower() == player_name_lower:
            return pt.steamid

    # Partial match
    for pt in result.player_ticks:
        if player_name_lower in pt.player_name.lower():
            return pt.steamid

    return None


def _get_player_name(result: DemoAnalysisResult, steamid: int) -> str:
    """Get player name from steamid."""
    for pt in result.player_ticks:
        if pt.steamid == steamid:
            return pt.player_name
    return "Unknown"


def _compute_player_stats(result: DemoAnalysisResult, steamid: int) -> PlayerStats:
    """Compute aggregated stats for a player."""
    stats = PlayerStats(player_name=_get_player_name(result, steamid))

    for kill in result.kills:
        if kill.attacker_steamid == steamid:
            stats.total_kills += 1
            if kill.headshot:
                stats.headshot_kills += 1
        if kill.victim_steamid == steamid:
            stats.total_deaths += 1

    stats.kd_ratio = stats.total_kills / max(stats.total_deaths, 1)
    stats.headshot_rate = stats.headshot_kills / max(stats.total_kills, 1)

    return stats
