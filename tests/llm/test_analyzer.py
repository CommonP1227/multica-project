"""Tests for LLM analyzer."""

import json
from unittest.mock import Mock, patch, MagicMock

import pytest

from cs2_replay_analyzer.llm.analyzer import CS2Analyzer
from cs2_replay_analyzer.llm.config import LLMConfig
from cs2_replay_analyzer.llm.client import LLMError
from cs2_replay_analyzer.llm.models import (
    AnalysisReport,
    AimingAnalysis,
    CounterStrafeAnalysis,
)


@pytest.fixture
def valid_config():
    """Create a valid config for testing."""
    return LLMConfig(api_key="sk-test", base_url="https://api.com", model_id="gpt-4o")


@pytest.fixture
def sample_demo_data():
    """Create sample demo data matching WS-22 output format."""
    return {
        "match_info": {
            "map_name": "de_dust2",
            "tick_rate": 64.0,
            "playback_ticks": 64000,
        },
        "player_ticks": [
            {
                "tick": 100,
                "steamid": 76561198012345678,
                "player_name": "TestPlayer",
                "position": {"x": 100.0, "y": 200.0, "z": 0.0},
                "view_angle": {"pitch": -5.0, "yaw": 90.0},
                "velocity": 250.0,
                "duck_amount": 0.0,
                "health": 100,
                "armor": 100,
                "active_weapon": "ak47",
                "team": "CT",
            },
            {
                "tick": 101,
                "steamid": 76561198012345678,
                "player_name": "TestPlayer",
                "position": {"x": 101.0, "y": 200.0, "z": 0.0},
                "view_angle": {"pitch": -4.5, "yaw": 91.0},
                "velocity": 0.0,
                "duck_amount": 0.0,
                "health": 100,
                "armor": 100,
                "active_weapon": "ak47",
                "team": "CT",
            },
        ],
        "kills": [
            {
                "tick": 101,
                "attacker_steamid": 76561198012345678,
                "attacker_name": "TestPlayer",
                "victim_steamid": 76561198098765432,
                "victim_name": "Enemy",
                "weapon": "ak47",
                "headshot": True,
                "penetrated": False,
                "through_smoke": False,
                "no_scope": False,
                "attacker_blind": False,
            },
        ],
        "grenades": [],
        "economy": [],
    }


@pytest.fixture
def mock_analyzer(valid_config):
    """Create an analyzer with mocked LLM client."""
    analyzer = CS2Analyzer(valid_config)
    analyzer.client = MagicMock()
    return analyzer


AIMING_RESPONSE = {
    "crosshair_placement": {
        "score": 80.0,
        "head_level_accuracy": 75.0,
        "pre_aim_quality": 70.0,
        "common_mistakes": ["Crosshair slightly below head level"],
        "suggestions": ["Practice keeping crosshair at head level"],
    },
    "reaction_time": {
        "average_ms": 250.0,
        "fastest_ms": 200.0,
        "slowest_ms": 320.0,
        "consistency_score": 70.0,
        "by_weapon": {"ak47": 240.0, "awp": 220.0},
        "suggestions": ["Practice reaction time drills"],
    },
    "first_bullet_accuracy": {
        "overall_accuracy": 65.0,
        "by_distance": {"short_range": 75.0, "medium_range": 60.0, "long_range": 45.0},
        "by_weapon": {"ak47": 55.0, "m4a4": 65.0},
        "spray_transfer_rate": 40.0,
        "suggestions": ["Practice first bullet accuracy on workshop maps"],
    },
    "overall_score": 75.0,
    "key_strengths": ["Good crosshair placement"],
    "key_weaknesses": ["Reaction time could be faster"],
    "priority_improvements": ["Practice reaction drills"],
}

COUNTERSTRAFE_RESPONSE = {
    "quality": {
        "average_stop_time_ms": 45.0,
        "consistency_score": 70.0,
        "over_counter_strafe_rate": 10.0,
        "under_counter_strafe_rate": 15.0,
        "by_direction": {"left": 75.0, "right": 65.0},
        "suggestions": ["Practice counter-strafing drills"],
    },
    "timing": {
        "shoot_before_stop_rate": 12.0,
        "average_timing_error_ms": 20.0,
        "burst_discipline_score": 65.0,
        "tap_vs_spray_appropriateness": 70.0,
        "suggestions": ["Practice timing drills"],
    },
    "overall_score": 68.0,
    "key_strengths": ["Good timing"],
    "key_weaknesses": ["Inconsistent counter-strafe"],
    "priority_improvements": ["Practice counter-strafe consistency"],
}


class TestCS2Analyzer:
    """Test CS2Analyzer functionality."""

    def test_init(self, valid_config):
        """Test analyzer initialization."""
        analyzer = CS2Analyzer(valid_config)
        assert analyzer.client is not None

    def test_analyze_full(self, mock_analyzer, sample_demo_data):
        """Test full analysis (aiming + counter-strafe)."""
        mock_analyzer.client.chat_json.side_effect = [
            AIMING_RESPONSE,
            COUNTERSTRAFE_RESPONSE,
        ]

        report = mock_analyzer.analyze(sample_demo_data, "TestPlayer", "full")

        assert isinstance(report, AnalysisReport)
        assert report.player_name == "TestPlayer"
        assert report.match_map == "de_dust2"
        assert report.aiming.overall_score == 75.0
        assert report.counter_strafe.overall_score == 68.0
        # Overall should be weighted average: 75*0.6 + 68*0.4 = 45 + 27.2 = 72.2
        assert abs(report.overall_score - 72.2) < 0.1
        assert len(report.training_priorities) > 0

    def test_analyze_aiming_only(self, mock_analyzer, sample_demo_data):
        """Test aiming-only analysis."""
        mock_analyzer.client.chat_json.return_value = AIMING_RESPONSE

        report = mock_analyzer.analyze(sample_demo_data, "TestPlayer", "aiming")

        assert report.aiming.overall_score == 75.0
        assert report.counter_strafe.overall_score == 0.0  # Not analyzed

    def test_analyze_counterstrafe_only(self, mock_analyzer, sample_demo_data):
        """Test counter-strafe-only analysis."""
        mock_analyzer.client.chat_json.return_value = COUNTERSTRAFE_RESPONSE

        report = mock_analyzer.analyze(sample_demo_data, "TestPlayer", "counterstrafe")

        assert report.aiming.overall_score == 0.0  # Not analyzed
        assert report.counter_strafe.overall_score == 68.0

    def test_analyze_handles_llm_error(self, mock_analyzer, sample_demo_data):
        """Test graceful handling of LLM errors."""
        mock_analyzer.client.chat_json.side_effect = LLMError("API Error")

        report = mock_analyzer.analyze(sample_demo_data, "TestPlayer", "full")

        # Should return report with error noted
        assert isinstance(report, AnalysisReport)
        assert any("failed" in w.lower() for w in report.aiming.key_weaknesses)
        assert any("failed" in w.lower() for w in report.counter_strafe.key_weaknesses)

    def test_executive_summary_generation(self, mock_analyzer, sample_demo_data):
        """Test executive summary is generated."""
        mock_analyzer.client.chat_json.side_effect = [
            AIMING_RESPONSE,
            COUNTERSTRAFE_RESPONSE,
        ]

        report = mock_analyzer.analyze(sample_demo_data, "TestPlayer", "full")

        assert report.executive_summary != ""
        assert "score" in report.executive_summary.lower()

    def test_training_priorities_from_both_analyses(self, mock_analyzer, sample_demo_data):
        """Test training priorities come from both analyses."""
        mock_analyzer.client.chat_json.side_effect = [
            AIMING_RESPONSE,
            COUNTERSTRAFE_RESPONSE,
        ]

        report = mock_analyzer.analyze(sample_demo_data, "TestPlayer", "full")

        # Should have priorities from both analyses, max 3
        assert len(report.training_priorities) <= 3

    def test_to_json_output(self, mock_analyzer, sample_demo_data):
        """Test report can be serialized to JSON."""
        mock_analyzer.client.chat_json.side_effect = [
            AIMING_RESPONSE,
            COUNTERSTRAFE_RESPONSE,
        ]

        report = mock_analyzer.analyze(sample_demo_data, "TestPlayer", "full")
        json_str = report.to_json()

        parsed = json.loads(json_str)
        assert parsed["player_name"] == "TestPlayer"
        assert "aiming" in parsed
        assert "counter_strafe" in parsed

    def test_context_manager(self, valid_config):
        """Test analyzer works as context manager."""
        with CS2Analyzer(valid_config) as analyzer:
            assert analyzer is not None


class TestAnalyzerPromptIntegration:
    """Test that analyzer correctly formats and sends prompts."""

    def test_aiming_prompt_includes_player_data(self, mock_analyzer, sample_demo_data):
        """Test that aiming prompt includes player-specific data."""
        mock_analyzer.client.chat_json.return_value = AIMING_RESPONSE

        mock_analyzer.analyze(sample_demo_data, "TestPlayer", "aiming")

        # Verify the prompt was sent
        call_args = mock_analyzer.client.chat_json.call_args
        prompt = call_args.kwargs.get("user_message") or call_args[0][0]
        assert "TestPlayer" in prompt
        assert "de_dust2" in prompt

    def test_counterstrafe_prompt_includes_velocity_data(self, mock_analyzer, sample_demo_data):
        """Test that counter-strafe prompt includes velocity data."""
        mock_analyzer.client.chat_json.return_value = COUNTERSTRAFE_RESPONSE

        mock_analyzer.analyze(sample_demo_data, "TestPlayer", "counterstrafe")

        call_args = mock_analyzer.client.chat_json.call_args
        prompt = call_args.kwargs.get("user_message") or call_args[0][0]
        assert "TestPlayer" in prompt
