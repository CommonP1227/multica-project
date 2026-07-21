"""
Output data models for LLM analysis results.

Defines structured JSON schemas for aiming analysis,
counter-strafing analysis, and the combined report.
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Optional
import json


@dataclass
class CrosshairPlacement:
    """Crosshair placement analysis result."""
    score: float = 0.0  # 0-100
    head_level_accuracy: float = 0.0  # % of time crosshair at head level
    pre_aim_quality: float = 0.0  # 0-100, how well player pre-aims common angles
    common_mistakes: list[str] = field(default_factory=list)
    suggestions: list[str] = field(default_factory=list)


@dataclass
class ReactionTime:
    """Reaction time analysis result."""
    average_ms: float = 0.0  # Average reaction time in milliseconds
    fastest_ms: float = 0.0  # Fastest reaction
    slowest_ms: float = 0.0  # Slowest reaction
    consistency_score: float = 0.0  # 0-100, how consistent reactions are
    by_weapon: dict[str, float] = field(default_factory=dict)  # weapon -> avg ms
    suggestions: list[str] = field(default_factory=list)


@dataclass
class FirstBulletAccuracy:
    """First bullet accuracy analysis result."""
    overall_accuracy: float = 0.0  # 0-100%
    by_distance: dict[str, float] = field(default_factory=dict)  # distance_range -> accuracy
    by_weapon: dict[str, float] = field(default_factory=dict)  # weapon -> accuracy
    spray_transfer_rate: float = 0.0  # % of successful spray transfers
    suggestions: list[str] = field(default_factory=list)


@dataclass
class AimingAnalysis:
    """Combined aiming analysis across all sub-dimensions."""
    crosshair_placement: CrosshairPlacement = field(default_factory=CrosshairPlacement)
    reaction_time: ReactionTime = field(default_factory=ReactionTime)
    first_bullet_accuracy: FirstBulletAccuracy = field(default_factory=FirstBulletAccuracy)
    overall_score: float = 0.0  # 0-100
    key_strengths: list[str] = field(default_factory=list)
    key_weaknesses: list[str] = field(default_factory=list)
    priority_improvements: list[str] = field(default_factory=list)


@dataclass
class CounterStrafeQuality:
    """Counter-strafing quality analysis result."""
    average_stop_time_ms: float = 0.0  # Average time to reach zero velocity
    consistency_score: float = 0.0  # 0-100
    over_counter_strafe_rate: float = 0.0  # % of times over-corrected
    under_counter_strafe_rate: float = 0.0  # % of times under-corrected
    by_direction: dict[str, float] = field(default_factory=dict)  # direction -> quality score
    suggestions: list[str] = field(default_factory=list)


@dataclass
class ShootingTiming:
    """Shooting timing analysis result."""
    shoot_before_stop_rate: float = 0.0  # % of shots fired before fully stopped
    average_timing_error_ms: float = 0.0  # Average ms between stop and first shot
    burst_discipline_score: float = 0.0  # 0-100, how well player controls burst length
    tap_vs_spray_appropriateness: float = 0.0  # 0-100, correct weapon usage
    suggestions: list[str] = field(default_factory=list)


@dataclass
class CounterStrafeAnalysis:
    """Combined counter-strafing analysis."""
    quality: CounterStrafeQuality = field(default_factory=CounterStrafeQuality)
    timing: ShootingTiming = field(default_factory=ShootingTiming)
    overall_score: float = 0.0  # 0-100
    key_strengths: list[str] = field(default_factory=list)
    key_weaknesses: list[str] = field(default_factory=list)
    priority_improvements: list[str] = field(default_factory=list)


@dataclass
class AnalysisReport:
    """Complete analysis report combining all dimensions.

    This is the top-level output structure that the LLM analysis
    pipeline produces. It contains all sub-analyses and metadata.
    """
    player_name: str = ""
    match_map: str = ""
    analysis_version: str = "1.0"
    aiming: AimingAnalysis = field(default_factory=AimingAnalysis)
    counter_strafe: CounterStrafeAnalysis = field(default_factory=CounterStrafeAnalysis)
    overall_score: float = 0.0  # 0-100, weighted combination
    executive_summary: str = ""
    training_priorities: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Convert to a plain dict for JSON serialization."""
        return asdict(self)

    def to_json(self, indent: int = 2) -> str:
        """Serialize to JSON string."""
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)

    @classmethod
    def from_dict(cls, data: dict) -> AnalysisReport:
        """Create an AnalysisReport from a dictionary.

        This handles nested dataclass construction from raw dict data,
        typically from LLM JSON output.
        """
        # Helper to safely convert dict to dataclass
        def _to_dataclass(cls_type, data_dict):
            if not isinstance(data_dict, dict):
                return cls_type()
            field_types = {f.name: f.type for f in cls_type.__dataclass_fields__.values()}
            kwargs = {}
            for key, value in data_dict.items():
                if key in field_types:
                    kwargs[key] = value
            return cls_type(**kwargs)

        report = cls()
        report.player_name = data.get("player_name", "")
        report.match_map = data.get("match_map", "")
        report.overall_score = data.get("overall_score", 0.0)
        report.executive_summary = data.get("executive_summary", "")
        report.training_priorities = data.get("training_priorities", [])

        # Parse aiming analysis
        if "aiming" in data:
            aiming_data = data["aiming"]
            report.aiming = AimingAnalysis(
                overall_score=aiming_data.get("overall_score", 0.0),
                key_strengths=aiming_data.get("key_strengths", []),
                key_weaknesses=aiming_data.get("key_weaknesses", []),
                priority_improvements=aiming_data.get("priority_improvements", []),
                crosshair_placement=_to_dataclass(CrosshairPlacement, aiming_data.get("crosshair_placement", {})),
                reaction_time=_to_dataclass(ReactionTime, aiming_data.get("reaction_time", {})),
                first_bullet_accuracy=_to_dataclass(FirstBulletAccuracy, aiming_data.get("first_bullet_accuracy", {})),
            )

        # Parse counter-strafe analysis
        if "counter_strafe" in data:
            cs_data = data["counter_strafe"]
            report.counter_strafe = CounterStrafeAnalysis(
                overall_score=cs_data.get("overall_score", 0.0),
                key_strengths=cs_data.get("key_strengths", []),
                key_weaknesses=cs_data.get("key_weaknesses", []),
                priority_improvements=cs_data.get("priority_improvements", []),
                quality=_to_dataclass(CounterStrafeQuality, cs_data.get("quality", {})),
                timing=_to_dataclass(ShootingTiming, cs_data.get("timing", {})),
            )

        return report
