"""Tests for LLM prompts."""

import pytest

from cs2_replay_analyzer.llm.prompts.aiming import AimingPrompts, AIMING_SYSTEM_PROMPT
from cs2_replay_analyzer.llm.prompts.counterstrafe import CounterStrafePrompts, COUNTERSTRAFE_SYSTEM_PROMPT


@pytest.fixture
def sample_tick_data():
    """Create sample tick data for testing."""
    return [
        {
            "tick": 100,
            "player_name": "TestPlayer",
            "view_angle": {"pitch": -5.0, "yaw": 90.0},
            "velocity": 250.0,
            "duck_amount": 0.0,
        },
        {
            "tick": 101,
            "player_name": "TestPlayer",
            "view_angle": {"pitch": -4.5, "yaw": 91.0},
            "velocity": 0.0,
            "duck_amount": 0.0,
        },
        {
            "tick": 100,
            "player_name": "OtherPlayer",
            "view_angle": {"pitch": 0.0, "yaw": 270.0},
            "velocity": 200.0,
        },
    ]


@pytest.fixture
def sample_kills():
    """Create sample kill data for testing."""
    return [
        {
            "tick": 101,
            "attacker_name": "TestPlayer",
            "victim_name": "OtherPlayer",
            "weapon": "AK-47",
            "headshot": True,
            "through_smoke": False,
            "penetrated": False,
            "no_scope": False,
        },
        {
            "tick": 200,
            "attacker_name": "TestPlayer",
            "victim_name": "Enemy2",
            "weapon": "AWP",
            "headshot": False,
            "through_smoke": False,
            "penetrated": False,
            "no_scope": False,
        },
    ]


class TestAimingPrompts:
    """Test aiming analysis prompts."""

    def test_crosshair_placement_prompt_format(self, sample_tick_data, sample_kills):
        """Test crosshair placement prompt is properly formatted."""
        prompt = AimingPrompts.crosshair_placement_prompt(
            player_name="TestPlayer",
            tick_data=sample_tick_data,
            kills=sample_kills,
            map_name="de_dust2",
        )
        assert "TestPlayer" in prompt
        assert "de_dust2" in prompt
        assert "crosshair" in prompt.lower()
        assert "JSON" in prompt
        assert "score" in prompt
        assert "head_level_accuracy" in prompt

    def test_reaction_time_prompt_format(self, sample_tick_data, sample_kills):
        """Test reaction time prompt is properly formatted."""
        prompt = AimingPrompts.reaction_time_prompt(
            player_name="TestPlayer",
            tick_data=sample_tick_data,
            kills=sample_kills,
        )
        assert "TestPlayer" in prompt
        assert "reaction" in prompt.lower()
        assert "average_ms" in prompt
        assert "by_weapon" in prompt

    def test_first_bullet_accuracy_prompt_format(self, sample_tick_data, sample_kills):
        """Test first bullet accuracy prompt is properly formatted."""
        prompt = AimingPrompts.first_bullet_accuracy_prompt(
            player_name="TestPlayer",
            tick_data=sample_tick_data,
            kills=sample_kills,
        )
        assert "TestPlayer" in prompt
        assert "accuracy" in prompt.lower()
        assert "by_distance" in prompt
        assert "spray_transfer" in prompt

    def test_combined_aiming_prompt_format(self, sample_tick_data, sample_kills):
        """Test combined aiming prompt includes all sub-analyses."""
        prompt = AimingPrompts.combined_aiming_prompt(
            player_name="TestPlayer",
            tick_data=sample_tick_data,
            kills=sample_kills,
            map_name="de_dust2",
        )
        assert "TestPlayer" in prompt
        assert "crosshair_placement" in prompt
        assert "reaction_time" in prompt
        assert "first_bullet_accuracy" in prompt
        assert "overall_score" in prompt

    def test_prompt_includes_kill_data(self, sample_tick_data, sample_kills):
        """Test that prompts include kill data."""
        prompt = AimingPrompts.combined_aiming_prompt(
            player_name="TestPlayer",
            tick_data=sample_tick_data,
            kills=sample_kills,
            map_name="de_dust2",
        )
        assert "AK-47" in prompt
        assert "AWP" in prompt

    def test_system_prompt_requirements(self):
        """Test system prompt has required elements."""
        assert "JSON" in AIMING_SYSTEM_PROMPT
        assert "CS2" in AIMING_SYSTEM_PROMPT
        assert "data" in AIMING_SYSTEM_PROMPT.lower()


class TestCounterStrafePrompts:
    """Test counter-strafing analysis prompts."""

    def test_quality_prompt_format(self, sample_tick_data, sample_kills):
        """Test counter-strafe quality prompt is properly formatted."""
        prompt = CounterStrafePrompts.quality_prompt(
            player_name="TestPlayer",
            tick_data=sample_tick_data,
            kills=sample_kills,
        )
        assert "TestPlayer" in prompt
        assert "counter-strafe" in prompt.lower() or "counterstrafe" in prompt.lower()
        assert "stop_time" in prompt
        assert "over_counter_strafe" in prompt
        assert "under_counter_strafe" in prompt

    def test_timing_prompt_format(self, sample_tick_data, sample_kills):
        """Test shooting timing prompt is properly formatted."""
        prompt = CounterStrafePrompts.timing_prompt(
            player_name="TestPlayer",
            tick_data=sample_tick_data,
            kills=sample_kills,
        )
        assert "TestPlayer" in prompt
        assert "timing" in prompt.lower()
        assert "shoot_before_stop" in prompt
        assert "burst_discipline" in prompt

    def test_combined_counterstrafe_prompt_format(self, sample_tick_data, sample_kills):
        """Test combined counter-strafe prompt includes all sub-analyses."""
        prompt = CounterStrafePrompts.combined_counterstrafe_prompt(
            player_name="TestPlayer",
            tick_data=sample_tick_data,
            kills=sample_kills,
        )
        assert "TestPlayer" in prompt
        assert "quality" in prompt
        assert "timing" in prompt
        assert "overall_score" in prompt

    def test_prompt_includes_velocity_data(self, sample_tick_data, sample_kills):
        """Test that prompts include velocity data."""
        prompt = CounterStrafePrompts.combined_counterstrafe_prompt(
            player_name="TestPlayer",
            tick_data=sample_tick_data,
            kills=sample_kills,
        )
        # Should reference velocity/movement data
        assert "velocity" in prompt.lower() or "movement" in prompt.lower()

    def test_system_prompt_requirements(self):
        """Test system prompt has required elements."""
        assert "JSON" in COUNTERSTRAFE_SYSTEM_PROMPT
        assert "counter-straf" in COUNTERSTRAFE_SYSTEM_PROMPT.lower()


class TestPromptSchemaCompliance:
    """Test that prompts define valid JSON schemas."""

    def test_aiming_schema_has_required_fields(self):
        """Test aiming prompt schema has all required fields."""
        prompt = AimingPrompts.combined_aiming_prompt(
            player_name="Test",
            tick_data=[],
            kills=[],
            map_name="de_dust2",
        )
        # Check that the schema mentions all required output fields
        required_fields = [
            "crosshair_placement",
            "reaction_time",
            "first_bullet_accuracy",
            "overall_score",
            "key_strengths",
            "key_weaknesses",
            "priority_improvements",
        ]
        for field in required_fields:
            assert field in prompt, f"Missing required field: {field}"

    def test_counterstrafe_schema_has_required_fields(self):
        """Test counter-strafe prompt schema has all required fields."""
        prompt = CounterStrafePrompts.combined_counterstrafe_prompt(
            player_name="Test",
            tick_data=[],
            kills=[],
        )
        required_fields = [
            "quality",
            "timing",
            "overall_score",
            "key_strengths",
            "key_weaknesses",
            "priority_improvements",
        ]
        for field in required_fields:
            assert field in prompt, f"Missing required field: {field}"

    def test_crosshair_placement_schema_fields(self):
        """Test crosshair placement sub-schema has required fields."""
        prompt = AimingPrompts.crosshair_placement_prompt(
            player_name="Test",
            tick_data=[],
            kills=[],
            map_name="de_dust2",
        )
        required = ["score", "head_level_accuracy", "pre_aim_quality", "common_mistakes", "suggestions"]
        for field in required:
            assert field in prompt, f"Missing crosshair placement field: {field}"

    def test_reaction_time_schema_fields(self):
        """Test reaction time sub-schema has required fields."""
        prompt = AimingPrompts.reaction_time_prompt(
            player_name="Test",
            tick_data=[],
            kills=[],
        )
        required = ["average_ms", "fastest_ms", "slowest_ms", "consistency_score", "by_weapon"]
        for field in required:
            assert field in prompt, f"Missing reaction time field: {field}"
