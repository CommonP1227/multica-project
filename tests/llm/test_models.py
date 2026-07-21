"""Tests for LLM analysis models."""

import json

import pytest

from cs2_replay_analyzer.llm.models import (
    CrosshairPlacement,
    ReactionTime,
    FirstBulletAccuracy,
    AimingAnalysis,
    CounterStrafeQuality,
    ShootingTiming,
    CounterStrafeAnalysis,
    AnalysisReport,
)


class TestCrosshairPlacement:
    """Test CrosshairPlacement model."""

    def test_default_values(self):
        """Test default values."""
        cp = CrosshairPlacement()
        assert cp.score == 0.0
        assert cp.head_level_accuracy == 0.0
        assert cp.pre_aim_quality == 0.0
        assert cp.common_mistakes == []
        assert cp.suggestions == []

    def test_custom_values(self):
        """Test custom values."""
        cp = CrosshairPlacement(
            score=75.5,
            head_level_accuracy=80.0,
            pre_aim_quality=65.0,
            common_mistakes=["Crosshair too low"],
            suggestions=["Practice at head level"],
        )
        assert cp.score == 75.5
        assert cp.head_level_accuracy == 80.0
        assert len(cp.common_mistakes) == 1
        assert len(cp.suggestions) == 1


class TestReactionTime:
    """Test ReactionTime model."""

    def test_default_values(self):
        """Test default values."""
        rt = ReactionTime()
        assert rt.average_ms == 0.0
        assert rt.fastest_ms == 0.0
        assert rt.slowest_ms == 0.0
        assert rt.consistency_score == 0.0
        assert rt.by_weapon == {}

    def test_with_weapon_data(self):
        """Test with weapon-specific data."""
        rt = ReactionTime(
            average_ms=250.0,
            fastest_ms=180.0,
            slowest_ms=350.0,
            consistency_score=70.0,
            by_weapon={"AWP": 200.0, "AK-47": 270.0},
        )
        assert rt.by_weapon["AWP"] == 200.0
        assert rt.by_weapon["AK-47"] == 270.0


class TestFirstBulletAccuracy:
    """Test FirstBulletAccuracy model."""

    def test_default_values(self):
        """Test default values."""
        fba = FirstBulletAccuracy()
        assert fba.overall_accuracy == 0.0
        assert fba.by_distance == {}
        assert fba.by_weapon == {}
        assert fba.spray_transfer_rate == 0.0

    def test_with_data(self):
        """Test with accuracy data."""
        fba = FirstBulletAccuracy(
            overall_accuracy=65.0,
            by_distance={"short": 75.0, "medium": 60.0, "long": 45.0},
            by_weapon={"AK-47": 55.0, "M4A4": 65.0},
            spray_transfer_rate=40.0,
        )
        assert fba.by_distance["short"] == 75.0
        assert fba.by_weapon["AK-47"] == 55.0


class TestAimingAnalysis:
    """Test AimingAnalysis model."""

    def test_default_values(self):
        """Test default values."""
        aa = AimingAnalysis()
        assert aa.overall_score == 0.0
        assert aa.key_strengths == []
        assert aa.key_weaknesses == []
        assert aa.priority_improvements == []

    def test_nested_models(self):
        """Test nested model initialization."""
        aa = AimingAnalysis(
            crosshair_placement=CrosshairPlacement(score=80.0),
            reaction_time=ReactionTime(average_ms=250.0),
            first_bullet_accuracy=FirstBulletAccuracy(overall_accuracy=60.0),
            overall_score=70.0,
        )
        assert aa.crosshair_placement.score == 80.0
        assert aa.reaction_time.average_ms == 250.0
        assert aa.first_bullet_accuracy.overall_accuracy == 60.0


class TestCounterStrafeQuality:
    """Test CounterStrafeQuality model."""

    def test_default_values(self):
        """Test default values."""
        csq = CounterStrafeQuality()
        assert csq.average_stop_time_ms == 0.0
        assert csq.consistency_score == 0.0
        assert csq.over_counter_strafe_rate == 0.0
        assert csq.under_counter_strafe_rate == 0.0
        assert csq.by_direction == {}

    def test_with_direction_data(self):
        """Test with direction-specific data."""
        csq = CounterStrafeQuality(
            average_stop_time_ms=50.0,
            consistency_score=75.0,
            by_direction={"left": 80.0, "right": 70.0},
        )
        assert csq.by_direction["left"] == 80.0


class TestShootingTiming:
    """Test ShootingTiming model."""

    def test_default_values(self):
        """Test default values."""
        st = ShootingTiming()
        assert st.shoot_before_stop_rate == 0.0
        assert st.average_timing_error_ms == 0.0
        assert st.burst_discipline_score == 0.0
        assert st.tap_vs_spray_appropriateness == 0.0


class TestCounterStrafeAnalysis:
    """Test CounterStrafeAnalysis model."""

    def test_default_values(self):
        """Test default values."""
        csa = CounterStrafeAnalysis()
        assert csa.overall_score == 0.0
        assert csa.key_strengths == []
        assert csa.key_weaknesses == []
        assert csa.priority_improvements == []

    def test_nested_models(self):
        """Test nested model initialization."""
        csa = CounterStrafeAnalysis(
            quality=CounterStrafeQuality(consistency_score=80.0),
            timing=ShootingTiming(burst_discipline_score=70.0),
            overall_score=75.0,
        )
        assert csa.quality.consistency_score == 80.0
        assert csa.timing.burst_discipline_score == 70.0


class TestAnalysisReport:
    """Test AnalysisReport model."""

    def test_default_values(self):
        """Test default values."""
        report = AnalysisReport()
        assert report.player_name == ""
        assert report.match_map == ""
        assert report.analysis_version == "1.0"
        assert report.overall_score == 0.0
        assert report.executive_summary == ""
        assert report.training_priorities == []

    def test_to_dict(self):
        """Test conversion to dictionary."""
        report = AnalysisReport(
            player_name="TestPlayer",
            overall_score=75.0,
        )
        d = report.to_dict()
        assert d["player_name"] == "TestPlayer"
        assert d["overall_score"] == 75.0
        assert "aiming" in d
        assert "counter_strafe" in d

    def test_to_json(self):
        """Test JSON serialization."""
        report = AnalysisReport(player_name="TestPlayer")
        j = report.to_json()
        parsed = json.loads(j)
        assert parsed["player_name"] == "TestPlayer"
        assert parsed["analysis_version"] == "1.0"

    def test_from_dict(self):
        """Test creation from dictionary."""
        data = {
            "player_name": "TestPlayer",
            "match_map": "de_dust2",
            "overall_score": 80.0,
            "executive_summary": "Good performance",
            "training_priorities": ["Aim training", "Movement"],
            "aiming": {
                "overall_score": 85.0,
                "key_strengths": ["Good crosshair"],
                "key_weaknesses": ["Slow reaction"],
                "priority_improvements": ["Practice reaction time"],
                "crosshair_placement": {
                    "score": 90.0,
                    "head_level_accuracy": 85.0,
                },
                "reaction_time": {
                    "average_ms": 250.0,
                    "consistency_score": 70.0,
                },
                "first_bullet_accuracy": {
                    "overall_accuracy": 60.0,
                },
            },
            "counter_strafe": {
                "overall_score": 70.0,
                "key_strengths": ["Good timing"],
                "key_weaknesses": ["Inconsistent"],
                "quality": {
                    "average_stop_time_ms": 45.0,
                    "consistency_score": 65.0,
                },
                "timing": {
                    "shoot_before_stop_rate": 15.0,
                    "burst_discipline_score": 75.0,
                },
            },
        }
        report = AnalysisReport.from_dict(data)
        assert report.player_name == "TestPlayer"
        assert report.match_map == "de_dust2"
        assert report.overall_score == 80.0
        assert report.aiming.overall_score == 85.0
        assert report.aiming.crosshair_placement.score == 90.0
        assert report.aiming.reaction_time.average_ms == 250.0
        assert report.counter_strafe.quality.average_stop_time_ms == 45.0
        assert len(report.training_priorities) == 2

    def test_from_dict_partial(self):
        """Test from_dict with partial data."""
        data = {"player_name": "TestPlayer"}
        report = AnalysisReport.from_dict(data)
        assert report.player_name == "TestPlayer"
        assert report.aiming.overall_score == 0.0  # Default
        assert report.counter_strafe.overall_score == 0.0  # Default

    def test_from_dict_empty(self):
        """Test from_dict with empty dict."""
        report = AnalysisReport.from_dict({})
        assert report.player_name == ""
        assert report.aiming.overall_score == 0.0

    def test_roundtrip(self):
        """Test dict -> JSON -> dict roundtrip."""
        original = AnalysisReport(
            player_name="TestPlayer",
            overall_score=75.0,
            aiming=AimingAnalysis(overall_score=80.0),
        )
        # to_dict -> from_dict -> to_dict should be stable
        d1 = original.to_dict()
        restored = AnalysisReport.from_dict(d1)
        d2 = restored.to_dict()
        assert d1["player_name"] == d2["player_name"]
        assert d1["overall_score"] == d2["overall_score"]
