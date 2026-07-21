"""
Tests for the CS2 replay analyzer.

Run with: pytest tests/ -v

Note: Full integration tests require a real .dem file.
Set CS2_DEMO_PATH env var to enable integration tests.
"""

import json
import os
from pathlib import Path

import pytest

from cs2_replay_analyzer.models import (
    Vector3, ViewAngle, PlayerTickData, KillEvent,
    GrenadeEvent, EconomySnapshot, MatchInfo, DemoAnalysisResult,
)
from cs2_replay_analyzer.extractors.ticks import extract_tick_data
from cs2_replay_analyzer.extractors.events import extract_kills, extract_grenades
from cs2_replay_analyzer.extractors.economy import extract_economy


# ── Data Model Tests ──────────────────────────────────────────────

class TestModels:
    """Test data model serialization and defaults."""

    def test_vector3_defaults(self):
        v = Vector3()
        assert v.x == 0.0
        assert v.y == 0.0
        assert v.z == 0.0

    def test_view_angle_defaults(self):
        va = ViewAngle()
        assert va.pitch == 0.0
        assert va.yaw == 0.0

    def test_player_tick_data_defaults(self):
        ptd = PlayerTickData(tick=100, steamid=12345, player_name="TestPlayer")
        assert ptd.tick == 100
        assert ptd.steamid == 12345
        assert ptd.player_name == "TestPlayer"
        assert ptd.health == 100
        assert ptd.is_alive is True
        assert ptd.velocity == 0.0

    def test_kill_event_creation(self):
        ke = KillEvent(
            tick=500,
            attacker_steamid=111,
            attacker_name="Attacker",
            victim_steamid=222,
            victim_name="Victim",
            weapon="ak47",
            headshot=True,
        )
        assert ke.headshot is True
        assert ke.weapon == "ak47"
        assert ke.flash_assister_steamid is None

    def test_grenade_event_creation(self):
        ge = GrenadeEvent(
            tick=1000,
            thrower_steamid=333,
            thrower_name="Smoker",
            grenade_type="smokegrenade",
            throw_position=Vector3(100.0, 200.0, 50.0),
        )
        assert ge.grenade_type == "smokegrenade"
        assert ge.detonation_position is None

    def test_economy_snapshot_defaults(self):
        es = EconomySnapshot(tick=0, steamid=123, player_name="Player")
        assert es.balance == 0
        assert es.total_cash_spent == 0
        assert es.equipment_value == 0

    def test_match_info_defaults(self):
        mi = MatchInfo()
        assert mi.map_name == ""
        assert mi.tick_rate == 0.0

    def test_demo_analysis_result_to_json(self):
        result = DemoAnalysisResult(
            match_info=MatchInfo(map_name="de_dust2", tick_rate=64.0),
            player_ticks=[
                PlayerTickData(tick=0, steamid=123, player_name="P1", health=100),
            ],
            kills=[
                KillEvent(
                    tick=100, attacker_steamid=123, attacker_name="P1",
                    victim_steamid=456, victim_name="P2", weapon="ak47",
                ),
            ],
        )
        json_str = result.to_json()
        parsed = json.loads(json_str)
        assert parsed["match_info"]["map_name"] == "de_dust2"
        assert len(parsed["player_ticks"]) == 1
        assert len(parsed["kills"]) == 1

    def test_summary(self):
        result = DemoAnalysisResult(
            match_info=MatchInfo(map_name="de_mirage", tick_rate=128.0, playback_ticks=1000),
            player_ticks=[
                PlayerTickData(tick=0, steamid=1, player_name="A"),
                PlayerTickData(tick=0, steamid=2, player_name="B"),
                PlayerTickData(tick=1, steamid=1, player_name="A"),
            ],
            kills=[KillEvent(tick=50, attacker_steamid=1, attacker_name="A",
                             victim_steamid=2, victim_name="B", weapon="m4a1")],
        )
        s = result.summary()
        assert s["map"] == "de_mirage"
        assert s["unique_players"] == 2
        assert s["tick_data_points"] == 3
        assert s["kills"] == 1


# ── Extractor Tests (empty DataFrame) ────────────────────────────

class TestExtractors:
    """Test extractors handle empty/None input gracefully."""

    def test_extract_tick_data_none(self):
        assert extract_tick_data(None) == []

    def test_extract_tick_data_empty(self):
        import pandas as pd
        assert extract_tick_data(pd.DataFrame()) == []

    def test_extract_kills_none(self):
        assert extract_kills(None) == []

    def test_extract_grenades_none(self):
        assert extract_grenades(None) == []

    def test_extract_economy_none(self):
        assert extract_economy(None) == []


# ── Integration Tests (require real .dem file) ────────────────────

DEMO_PATH = os.environ.get("CS2_DEMO_PATH")


@pytest.mark.skipif(not DEMO_PATH, reason="CS2_DEMO_PATH not set")
class TestIntegration:
    """Integration tests with a real CS2 demo file.

    Set CS2_DEMO_PATH=/path/to/match.dem to enable.
    """

    @pytest.fixture(autouse=True)
    def setup(self):
        self.demo_path = Path(DEMO_PATH)
        if not self.demo_path.exists():
            pytest.skip(f"Demo file not found: {self.demo_path}")

    def test_parse_header(self):
        from cs2_replay_analyzer.parser import CS2DemoParser
        parser = CS2DemoParser(self.demo_path)
        header = parser.get_header()
        assert isinstance(header, dict)

    def test_list_events(self):
        from cs2_replay_analyzer.parser import CS2DemoParser
        parser = CS2DemoParser(self.demo_path)
        events = parser.list_available_events()
        assert isinstance(events, list)
        assert len(events) > 0

    def test_full_parse(self):
        from cs2_replay_analyzer.parser import CS2DemoParser
        parser = CS2DemoParser(self.demo_path)
        result = parser.parse(tick_interval=128)

        # Match info
        assert result.match_info.map_name != ""
        assert result.match_info.tick_rate > 0

        # Should have some data
        assert len(result.player_ticks) > 0
        assert len(result.kills) >= 0  # kills may be 0 in some demos

        # Verify JSON serialization works
        json_str = result.to_json()
        parsed = json.loads(json_str)
        assert "match_info" in parsed
        assert "player_ticks" in parsed
        assert "kills" in parsed

    def test_full_parse_no_sampling(self):
        from cs2_replay_analyzer.parser import CS2DemoParser
        parser = CS2DemoParser(self.demo_path)
        # Parse all ticks (no interval) - should work but may be large
        result = parser.parse()
        assert result.match_info.map_name != ""
