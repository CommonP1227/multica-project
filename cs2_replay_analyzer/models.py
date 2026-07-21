"""
Data models for CS2 demo analysis output.

Defines standardized JSON-serializable structures for tick-level data,
game events (kills, grenades), and economy snapshots.
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Optional
import json


@dataclass
class Vector3:
    """3D position vector."""
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0


@dataclass
class ViewAngle:
    """Player view angle (pitch = vertical, yaw = horizontal)."""
    pitch: float = 0.0
    yaw: float = 0.0


@dataclass
class PlayerTickData:
    """Per-tick player state snapshot.

    Captures position, view angle, movement, and combat state
    for each player at a specific game tick.
    """
    tick: int
    steamid: int
    player_name: str
    position: Vector3 = field(default_factory=Vector3)
    view_angle: ViewAngle = field(default_factory=ViewAngle)
    velocity: float = 0.0
    duck_amount: float = 0.0
    health: int = 100
    armor: int = 0
    active_weapon: str = ""
    team: str = ""
    is_alive: bool = True
    has_helmet: bool = False
    has_defuser: bool = False


@dataclass
class KillEvent:
    """A kill event in the match.

    Records attacker, victim, weapon, and contextual info
    like headshot, wallbang, and flash assists.
    """
    tick: int
    attacker_steamid: int
    attacker_name: str
    victim_steamid: int
    victim_name: str
    weapon: str
    headshot: bool = False
    penetrated: bool = False
    no_scope: bool = False
    through_smoke: bool = False
    attacker_blind: bool = False
    flash_assister_steamid: Optional[int] = None
    assister_steamid: Optional[int] = None


@dataclass
class GrenadeEvent:
    """A grenade throw event.

    Tracks the thrower, grenade type, and throw/detonation positions.
    """
    tick: int
    thrower_steamid: int
    thrower_name: str
    grenade_type: str
    throw_position: Vector3 = field(default_factory=Vector3)
    # Detonation position may be None for grenades that don't detonate (e.g. decoy at throw time)
    detonation_position: Optional[Vector3] = None


@dataclass
class EconomySnapshot:
    """Player economy state at a specific tick.

    Tracks money balance, cash spent, and equipment value
    for economic analysis.
    """
    tick: int
    steamid: int
    player_name: str
    balance: int = 0
    total_cash_spent: int = 0
    equipment_value: int = 0
    team: str = ""


@dataclass
class MatchInfo:
    """High-level match metadata from the demo header."""
    map_name: str = ""
    server_name: str = ""
    demo_version: str = ""
    tick_rate: float = 0.0
    playback_ticks: int = 0
    playback_frames: int = 0


@dataclass
class DemoAnalysisResult:
    """Complete analysis result for a .dem file.

    Aggregates all extracted data: match info, tick-level player data,
    kill events, grenade events, and economy snapshots.
    """
    match_info: MatchInfo = field(default_factory=MatchInfo)
    player_ticks: list[PlayerTickData] = field(default_factory=list)
    kills: list[KillEvent] = field(default_factory=list)
    grenades: list[GrenadeEvent] = field(default_factory=list)
    economy: list[EconomySnapshot] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Convert to a plain dict for JSON serialization."""
        return asdict(self)

    def to_json(self, indent: int = 2) -> str:
        """Serialize to JSON string."""
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)

    def summary(self) -> dict:
        """Return a summary with counts and key stats."""
        unique_players = set()
        for pt in self.player_ticks:
            unique_players.add(pt.steamid)

        return {
            "map": self.match_info.map_name,
            "tick_rate": self.match_info.tick_rate,
            "total_ticks": self.match_info.playback_ticks,
            "unique_players": len(unique_players),
            "tick_data_points": len(self.player_ticks),
            "kills": len(self.kills),
            "grenades_thrown": len(self.grenades),
            "economy_snapshots": len(self.economy),
        }
