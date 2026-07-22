"""
Integration tests for the demo_parser wrapper layer.

Tests that demo_parser correctly wraps cs2_replay_analyzer and produces
the expected ParsedDemoData structure.

Run with: pytest tests/test_demo_parser.py -v
"""

import json
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

from cs2_replay_analyzer.models import (
    Vector3, ViewAngle, PlayerTickData, KillEvent,
    GrenadeEvent, EconomySnapshot, MatchInfo, DemoAnalysisResult,
)
from backend.demo_parser import (
    parse_demo, ParsedDemoData, PlayerStats,
    SimplifiedKill, SimplifiedViewAngle, SimplifiedVelocity,
    SimplifiedEconomy, SimplifiedGrenade,
    _find_target_player, _get_player_name, _compute_player_stats,
)


# ── Fixtures ───────────────────────────────────────────────────────

def _make_demo_result(
    players=None,
    kills=None,
    grenades=None,
    economy=None,
    map_name="de_dust2",
    tick_rate=64.0,
    playback_ticks=6400,
) -> DemoAnalysisResult:
    """Build a DemoAnalysisResult with sensible defaults."""
    if players is None:
        players = [
            PlayerTickData(tick=0, steamid=1001, player_name="Alice", health=100, velocity=200.0,
                           view_angle=ViewAngle(pitch=-5.0, yaw=90.0)),
            PlayerTickData(tick=0, steamid=1002, player_name="Bob", health=100, velocity=0.0,
                           view_angle=ViewAngle(pitch=0.0, yaw=180.0)),
        ]
    return DemoAnalysisResult(
        match_info=MatchInfo(map_name=map_name, tick_rate=tick_rate, playback_ticks=playback_ticks),
        player_ticks=players,
        kills=kills or [],
        grenades=grenades or [],
        economy=economy or [],
    )


# ── ParsedDemoData Model Tests ─────────────────────────────────────

class TestParsedDemoDataModel:
    """Test ParsedDemoData dataclass."""

    def test_defaults(self):
        p = ParsedDemoData()
        assert p.map_name == ""
        assert p.tick_rate == 0.0
        assert p.total_ticks == 0
        assert p.player_name == ""
        assert p.kills == []
        assert p.view_angles == []
        assert p.velocities == []
        assert p.economy == []
        assert p.grenades == []
        assert p.player_stats is None

    def test_to_dict(self):
        p = ParsedDemoData(map_name="de_mirage", player_name="Test")
        d = p.to_dict()
        assert isinstance(d, dict)
        assert d["map_name"] == "de_mirage"
        assert d["player_name"] == "Test"

    def test_to_json(self):
        p = ParsedDemoData(map_name="de_nuke")
        j = p.to_json()
        parsed = json.loads(j)
        assert parsed["map_name"] == "de_nuke"


class TestSimplifiedDataclasses:
    """Test simplified data classes."""

    def test_simplified_kill(self):
        sk = SimplifiedKill(tick=100, attacker_name="A", victim_name="B", weapon="ak47", headshot=True)
        assert sk.headshot is True
        assert sk.attacker_speed == 0.0

    def test_simplified_view_angle(self):
        sva = SimplifiedViewAngle(tick=50, player_name="P", pitch=-5.0, yaw=90.0)
        assert sva.pitch == -5.0

    def test_simplified_velocity(self):
        sv = SimplifiedVelocity(tick=50, player_name="P", speed=250.5)
        assert sv.speed == 250.5

    def test_simplified_economy(self):
        se = SimplifiedEconomy(tick=0, player_name="P", balance=4000, equipment_value=2000, team="CT")
        assert se.team == "CT"

    def test_simplified_grenade(self):
        sg = SimplifiedGrenade(tick=100, thrower_name="P", grenade_type="flashbang")
        assert sg.grenade_type == "flashbang"

    def test_player_stats(self):
        ps = PlayerStats(player_name="Test", total_kills=10, total_deaths=5)
        assert ps.kd_ratio == 0.0  # Not computed yet
        assert ps.headshot_rate == 0.0


# ── Helper Function Tests ──────────────────────────────────────────

class TestFindTargetPlayer:
    """Test _find_target_player helper."""

    def test_exact_match(self):
        result = _make_demo_result()
        steamid = _find_target_player(result, "Alice")
        assert steamid == 1001

    def test_case_insensitive_match(self):
        result = _make_demo_result()
        steamid = _find_target_player(result, "alice")
        assert steamid == 1001

    def test_partial_match(self):
        result = _make_demo_result()
        steamid = _find_target_player(result, "Ali")
        assert steamid == 1001

    def test_no_match_returns_none(self):
        result = _make_demo_result()
        steamid = _find_target_player(result, "Charlie")
        assert steamid is None

    def test_none_name_returns_none(self):
        result = _make_demo_result()
        steamid = _find_target_player(result, None)
        assert steamid is None

    def test_empty_name_returns_none(self):
        result = _make_demo_result()
        steamid = _find_target_player(result, "")
        assert steamid is None


class TestGetPlayerName:
    """Test _get_player_name helper."""

    def test_found(self):
        result = _make_demo_result()
        name = _get_player_name(result, 1001)
        assert name == "Alice"

    def test_not_found(self):
        result = _make_demo_result()
        name = _get_player_name(result, 9999)
        assert name == "Unknown"


class TestComputePlayerStats:
    """Test _compute_player_stats helper."""

    def test_kills_and_deaths(self):
        kills = [
            KillEvent(tick=100, attacker_steamid=1001, attacker_name="Alice",
                      victim_steamid=1002, victim_name="Bob", weapon="ak47", headshot=True),
            KillEvent(tick=200, attacker_steamid=1001, attacker_name="Alice",
                      victim_steamid=1002, victim_name="Bob", weapon="m4a1", headshot=False),
            KillEvent(tick=300, attacker_steamid=1002, attacker_name="Bob",
                      victim_steamid=1001, victim_name="Alice", weapon="deagle", headshot=True),
        ]
        result = _make_demo_result(kills=kills)
        stats = _compute_player_stats(result, 1001)

        assert stats.player_name == "Alice"
        assert stats.total_kills == 2
        assert stats.total_deaths == 1
        assert stats.headshot_kills == 1
        assert stats.kd_ratio == 2.0
        assert stats.headshot_rate == 0.5

    def test_no_kills(self):
        result = _make_demo_result(kills=[])
        stats = _compute_player_stats(result, 1001)

        assert stats.total_kills == 0
        assert stats.total_deaths == 0
        assert stats.kd_ratio == 0.0  # 0 / max(0, 1) = 0
        assert stats.headshot_rate == 0.0  # 0 / max(0, 1) = 0


# ── parse_demo Integration Tests (mocked CS2DemoParser) ────────────

class TestParseDemo:
    """Test the main parse_demo function with mocked CS2DemoParser."""

    def test_basic_parse(self):
        """parse_demo should return a ParsedDemoData with correct fields."""
        mock_result = _make_demo_result()

        with patch("backend.demo_parser.CS2DemoParser") as MockParser:
            instance = MockParser.return_value
            instance.parse.return_value = mock_result

            parsed = parse_demo(Path("/fake/match.dem"))

        assert parsed.map_name == "de_dust2"
        assert parsed.tick_rate == 64.0
        assert parsed.total_ticks == 6400
        assert parsed.player_name == "Alice"  # First player

    def test_parse_with_player_name(self):
        """Specifying player_name should select that player."""
        kills = [
            KillEvent(tick=100, attacker_steamid=1001, attacker_name="Alice",
                      victim_steamid=1002, victim_name="Bob", weapon="ak47", headshot=True),
        ]
        mock_result = _make_demo_result(kills=kills)

        with patch("backend.demo_parser.CS2DemoParser") as MockParser:
            MockParser.return_value.parse.return_value = mock_result
            parsed = parse_demo(Path("/fake/match.dem"), player_name="Bob")

        assert parsed.player_name == "Bob"
        # Bob is victim in the kill, so should be included
        assert len(parsed.kills) == 1

    def test_parse_filters_kills_for_target_player(self):
        """Only kills involving the target player should be included."""
        kills = [
            KillEvent(tick=100, attacker_steamid=1001, attacker_name="Alice",
                      victim_steamid=1002, victim_name="Bob", weapon="ak47", headshot=True),
            KillEvent(tick=200, attacker_steamid=1002, attacker_name="Bob",
                      victim_steamid=1001, victim_name="Alice", weapon="m4a1", headshot=False),
            KillEvent(tick=300, attacker_steamid=1002, attacker_name="Bob",
                      victim_steamid=1003, victim_name="Charlie", weapon="deagle", headshot=False),
        ]
        # Add Charlie to players
        players = [
            PlayerTickData(tick=0, steamid=1001, player_name="Alice", velocity=100.0),
            PlayerTickData(tick=0, steamid=1002, player_name="Bob", velocity=50.0),
            PlayerTickData(tick=0, steamid=1003, player_name="Charlie", velocity=0.0),
        ]
        mock_result = _make_demo_result(players=players, kills=kills)

        with patch("backend.demo_parser.CS2DemoParser") as MockParser:
            MockParser.return_value.parse.return_value = mock_result
            parsed = parse_demo(Path("/fake/match.dem"), player_name="Alice")

        # Alice is involved in kills 1 and 2, not 3
        assert len(parsed.kills) == 2

    def test_parse_view_angles_filtered(self):
        """Only view angles for the target player should be included."""
        players = [
            PlayerTickData(tick=0, steamid=1001, player_name="Alice",
                           view_angle=ViewAngle(pitch=-5.0, yaw=90.0)),
            PlayerTickData(tick=1, steamid=1001, player_name="Alice",
                           view_angle=ViewAngle(pitch=-3.0, yaw=95.0)),
            PlayerTickData(tick=0, steamid=1002, player_name="Bob",
                           view_angle=ViewAngle(pitch=0.0, yaw=180.0)),
        ]
        mock_result = _make_demo_result(players=players)

        with patch("backend.demo_parser.CS2DemoParser") as MockParser:
            MockParser.return_value.parse.return_value = mock_result
            parsed = parse_demo(Path("/fake/match.dem"), player_name="Alice")

        assert len(parsed.view_angles) == 2
        assert all(a.player_name == "Alice" for a in parsed.view_angles)

    def test_parse_velocities_filtered(self):
        """Only velocities for the target player should be included."""
        players = [
            PlayerTickData(tick=0, steamid=1001, player_name="Alice", velocity=200.0),
            PlayerTickData(tick=1, steamid=1001, player_name="Alice", velocity=150.0),
            PlayerTickData(tick=0, steamid=1002, player_name="Bob", velocity=0.0),
        ]
        mock_result = _make_demo_result(players=players)

        with patch("backend.demo_parser.CS2DemoParser") as MockParser:
            MockParser.return_value.parse.return_value = mock_result
            parsed = parse_demo(Path("/fake/match.dem"), player_name="Alice")

        assert len(parsed.velocities) == 2
        assert all(v.player_name == "Alice" for v in parsed.velocities)

    def test_parse_economy_filtered(self):
        """Only economy data for the target player should be included."""
        economy = [
            EconomySnapshot(tick=0, steamid=1001, player_name="Alice", balance=800, equipment_value=0, team="CT"),
            EconomySnapshot(tick=0, steamid=1002, player_name="Bob", balance=800, equipment_value=0, team="T"),
        ]
        mock_result = _make_demo_result(economy=economy)

        with patch("backend.demo_parser.CS2DemoParser") as MockParser:
            MockParser.return_value.parse.return_value = mock_result
            parsed = parse_demo(Path("/fake/match.dem"), player_name="Alice")

        assert len(parsed.economy) == 1
        assert parsed.economy[0].player_name == "Alice"

    def test_parse_grenades_filtered(self):
        """Only grenades for the target player should be included."""
        grenades = [
            GrenadeEvent(tick=100, thrower_steamid=1001, thrower_name="Alice", grenade_type="smokegrenade"),
            GrenadeEvent(tick=200, thrower_steamid=1002, thrower_name="Bob", grenade_type="flashbang"),
        ]
        mock_result = _make_demo_result(grenades=grenades)

        with patch("backend.demo_parser.CS2DemoParser") as MockParser:
            MockParser.return_value.parse.return_value = mock_result
            parsed = parse_demo(Path("/fake/match.dem"), player_name="Alice")

        assert len(parsed.grenades) == 1
        assert parsed.grenades[0].thrower_name == "Alice"

    def test_parse_player_stats_computed(self):
        """Player stats should be computed from kills."""
        kills = [
            KillEvent(tick=100, attacker_steamid=1001, attacker_name="Alice",
                      victim_steamid=1002, victim_name="Bob", weapon="ak47", headshot=True),
            KillEvent(tick=200, attacker_steamid=1002, attacker_name="Bob",
                      victim_steamid=1001, victim_name="Alice", weapon="m4a1", headshot=False),
        ]
        mock_result = _make_demo_result(kills=kills)

        with patch("backend.demo_parser.CS2DemoParser") as MockParser:
            MockParser.return_value.parse.return_value = mock_result
            parsed = parse_demo(Path("/fake/match.dem"), player_name="Alice")

        assert parsed.player_stats is not None
        assert parsed.player_stats.total_kills == 1
        assert parsed.player_stats.total_deaths == 1
        assert parsed.player_stats.headshot_kills == 1
        assert parsed.player_stats.kd_ratio == 1.0

    def test_parse_no_players(self):
        """Empty player list should still return valid data."""
        mock_result = _make_demo_result(players=[])

        with patch("backend.demo_parser.CS2DemoParser") as MockParser:
            MockParser.return_value.parse.return_value = mock_result
            parsed = parse_demo(Path("/fake/match.dem"))

        assert parsed.player_name == ""
        assert parsed.player_stats is not None

    def test_parse_json_serialization(self):
        """Parsed result should serialize to JSON correctly."""
        kills = [
            KillEvent(tick=100, attacker_steamid=1001, attacker_name="Alice",
                      victim_steamid=1002, victim_name="Bob", weapon="ak47", headshot=True),
        ]
        mock_result = _make_demo_result(kills=kills)

        with patch("backend.demo_parser.CS2DemoParser") as MockParser:
            MockParser.return_value.parse.return_value = mock_result
            parsed = parse_demo(Path("/fake/match.dem"))

        json_str = parsed.to_json()
        data = json.loads(json_str)
        assert data["map_name"] == "de_dust2"
        assert len(data["kills"]) == 1
        assert data["kills"][0]["headshot"] is True
