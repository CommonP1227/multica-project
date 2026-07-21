"""
Main LLM analyzer that orchestrates the analysis pipeline.

Combines demo parsing output with LLM prompts to produce
structured analysis reports.
"""

from __future__ import annotations

import logging
from typing import Any, Optional

from .client import LLMClient, LLMError
from .config import LLMConfig
from .models import AnalysisReport, AimingAnalysis, CounterStrafeAnalysis
from .prompts.aiming import AimingPrompts, AIMING_SYSTEM_PROMPT
from .prompts.counterstrafe import CounterStrafePrompts, COUNTERSTRAFE_SYSTEM_PROMPT

logger = logging.getLogger(__name__)


class CS2Analyzer:
    """Main analyzer that combines demo data with LLM analysis.

    Usage:
        config = LLMConfig(api_key="sk-...", base_url="...", model_id="gpt-4o")
        analyzer = CS2Analyzer(config)

        # demo_data is the output from CS2DemoParser
        report = analyzer.analyze(demo_data, player_name="Player1")
        print(report.to_json())
    """

    def __init__(self, config: LLMConfig):
        """Initialize analyzer with LLM configuration.

        Args:
            config: LLM configuration with API credentials.
        """
        self.client = LLMClient(config)

    def analyze(
        self,
        demo_data: dict[str, Any],
        player_name: str,
        analysis_type: str = "full",
    ) -> AnalysisReport:
        """Run full analysis on demo data for a specific player.

        Args:
            demo_data: Parsed demo data dict (from DemoAnalysisResult.to_dict()).
            player_name: Name of the player to analyze.
            analysis_type: Type of analysis ("full", "aiming", "counterstrafe").

        Returns:
            AnalysisReport with all requested analyses.

        Raises:
            LLMError: If LLM API calls fail.
        """
        # Extract data from demo
        match_info = demo_data.get("match_info", {})
        map_name = match_info.get("map_name", "unknown")
        tick_data = demo_data.get("player_ticks", [])
        kills = demo_data.get("kills", [])

        report = AnalysisReport(
            player_name=player_name,
            match_map=map_name,
        )

        # Run aiming analysis
        if analysis_type in ("full", "aiming"):
            logger.info(f"Running aiming analysis for {player_name}")
            report.aiming = self._analyze_aiming(player_name, tick_data, kills, map_name)

        # Run counter-strafe analysis
        if analysis_type in ("full", "counterstrafe"):
            logger.info(f"Running counter-strafe analysis for {player_name}")
            report.counter_strafe = self._analyze_counterstrafe(player_name, tick_data, kills)

        # Calculate overall score
        if analysis_type == "full":
            # Weighted average: aiming 60%, counter-strafe 40%
            report.overall_score = (
                report.aiming.overall_score * 0.6 +
                report.counter_strafe.overall_score * 0.4
            )
            report.executive_summary = self._generate_summary(report)
            report.training_priorities = self._get_training_priorities(report)

        return report

    def _analyze_aiming(
        self,
        player_name: str,
        tick_data: list[dict],
        kills: list[dict],
        map_name: str,
    ) -> AimingAnalysis:
        """Run aiming analysis via LLM."""
        prompt = AimingPrompts.combined_aiming_prompt(
            player_name=player_name,
            tick_data=tick_data,
            kills=kills,
            map_name=map_name,
        )

        try:
            result = self.client.chat_json(
                user_message=prompt,
                system_prompt=AIMING_SYSTEM_PROMPT,
            )
            return self._parse_aiming_result(result)
        except LLMError as e:
            logger.error(f"Aiming analysis failed: {e}")
            # Return empty analysis with error note
            analysis = AimingAnalysis()
            analysis.key_weaknesses.append(f"Analysis failed: {e}")
            return analysis

    def _analyze_counterstrafe(
        self,
        player_name: str,
        tick_data: list[dict],
        kills: list[dict],
    ) -> CounterStrafeAnalysis:
        """Run counter-strafe analysis via LLM."""
        prompt = CounterStrafePrompts.combined_counterstrafe_prompt(
            player_name=player_name,
            tick_data=tick_data,
            kills=kills,
        )

        try:
            result = self.client.chat_json(
                user_message=prompt,
                system_prompt=COUNTERSTRAFE_SYSTEM_PROMPT,
            )
            return self._parse_counterstrafe_result(result)
        except LLMError as e:
            logger.error(f"Counter-strafe analysis failed: {e}")
            analysis = CounterStrafeAnalysis()
            analysis.key_weaknesses.append(f"Analysis failed: {e}")
            return analysis

    def _parse_aiming_result(self, data: dict) -> AimingAnalysis:
        """Parse LLM JSON output into AimingAnalysis."""
        from .models import CrosshairPlacement, ReactionTime, FirstBulletAccuracy

        crosshair = CrosshairPlacement(
            score=data.get("crosshair_placement", {}).get("score", 0),
            head_level_accuracy=data.get("crosshair_placement", {}).get("head_level_accuracy", 0),
            pre_aim_quality=data.get("crosshair_placement", {}).get("pre_aim_quality", 0),
            common_mistakes=data.get("crosshair_placement", {}).get("common_mistakes", []),
            suggestions=data.get("crosshair_placement", {}).get("suggestions", []),
        )

        reaction = ReactionTime(
            average_ms=data.get("reaction_time", {}).get("average_ms", 0),
            fastest_ms=data.get("reaction_time", {}).get("fastest_ms", 0),
            slowest_ms=data.get("reaction_time", {}).get("slowest_ms", 0),
            consistency_score=data.get("reaction_time", {}).get("consistency_score", 0),
            by_weapon=data.get("reaction_time", {}).get("by_weapon", {}),
            suggestions=data.get("reaction_time", {}).get("suggestions", []),
        )

        first_bullet = FirstBulletAccuracy(
            overall_accuracy=data.get("first_bullet_accuracy", {}).get("overall_accuracy", 0),
            by_distance=data.get("first_bullet_accuracy", {}).get("by_distance", {}),
            by_weapon=data.get("first_bullet_accuracy", {}).get("by_weapon", {}),
            spray_transfer_rate=data.get("first_bullet_accuracy", {}).get("spray_transfer_rate", 0),
            suggestions=data.get("first_bullet_accuracy", {}).get("suggestions", []),
        )

        return AimingAnalysis(
            crosshair_placement=crosshair,
            reaction_time=reaction,
            first_bullet_accuracy=first_bullet,
            overall_score=data.get("overall_score", 0),
            key_strengths=data.get("key_strengths", []),
            key_weaknesses=data.get("key_weaknesses", []),
            priority_improvements=data.get("priority_improvements", []),
        )

    def _parse_counterstrafe_result(self, data: dict) -> CounterStrafeAnalysis:
        """Parse LLM JSON output into CounterStrafeAnalysis."""
        from .models import CounterStrafeQuality, ShootingTiming

        quality = CounterStrafeQuality(
            average_stop_time_ms=data.get("quality", {}).get("average_stop_time_ms", 0),
            consistency_score=data.get("quality", {}).get("consistency_score", 0),
            over_counter_strafe_rate=data.get("quality", {}).get("over_counter_strafe_rate", 0),
            under_counter_strafe_rate=data.get("quality", {}).get("under_counter_strafe_rate", 0),
            by_direction=data.get("quality", {}).get("by_direction", {}),
            suggestions=data.get("quality", {}).get("suggestions", []),
        )

        timing = ShootingTiming(
            shoot_before_stop_rate=data.get("timing", {}).get("shoot_before_stop_rate", 0),
            average_timing_error_ms=data.get("timing", {}).get("average_timing_error_ms", 0),
            burst_discipline_score=data.get("timing", {}).get("burst_discipline_score", 0),
            tap_vs_spray_appropriateness=data.get("timing", {}).get("tap_vs_spray_appropriateness", 0),
            suggestions=data.get("timing", {}).get("suggestions", []),
        )

        return CounterStrafeAnalysis(
            quality=quality,
            timing=timing,
            overall_score=data.get("overall_score", 0),
            key_strengths=data.get("key_strengths", []),
            key_weaknesses=data.get("key_weaknesses", []),
            priority_improvements=data.get("priority_improvements", []),
        )

    def _generate_summary(self, report: AnalysisReport) -> str:
        """Generate a brief executive summary from the analysis."""
        strengths = []
        weaknesses = []

        if report.aiming.overall_score >= 70:
            strengths.append("aiming")
        else:
            weaknesses.append("aiming")

        if report.counter_strafe.overall_score >= 70:
            strengths.append("counter-strafing")
        else:
            weaknesses.append("counter-strafing")

        summary_parts = []
        if strengths:
            summary_parts.append(f"Strong in: {', '.join(strengths)}")
        if weaknesses:
            summary_parts.append(f"Needs improvement: {', '.join(weaknesses)}")

        summary_parts.append(f"Overall score: {report.overall_score:.0f}/100")

        return ". ".join(summary_parts) + "."

    def _get_training_priorities(self, report: AnalysisReport) -> list[str]:
        """Extract top training priorities from all analyses."""
        priorities = []

        # Collect all priority improvements
        priorities.extend(report.aiming.priority_improvements)
        priorities.extend(report.counter_strafe.priority_improvements)

        # Return top 3
        return priorities[:3]

    def close(self) -> None:
        """Close the underlying LLM client."""
        self.client.close()

    def __enter__(self) -> CS2Analyzer:
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()
