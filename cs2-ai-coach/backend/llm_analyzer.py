"""
LLM analysis module for CS2 AI Coach.

Calls OpenAI-compatible APIs to analyze parsed demo data and produce
structured coaching reports.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field, asdict
from typing import Any, Optional

import httpx

from .prompts import (
    AIM_ANALYSIS_PROMPT,
    COUNTER_STRAFE_PROMPT,
    OVERALL_PROMPT,
)
from .demo_parser import ParsedDemoData

logger = logging.getLogger(__name__)


@dataclass
class AnalysisSection:
    """A single analysis section (aim, counter-strafe, etc.)."""
    section_type: str  # "aim", "counter_strafe", "overall"
    score: int = 0
    summary: str = ""
    details: list[dict] = field(default_factory=list)
    suggestions: list[str] = field(default_factory=list)
    # For overall analysis
    overall_score: Optional[int] = None
    strengths: list[str] = field(default_factory=list)
    weaknesses: list[str] = field(default_factory=list)
    priority_improvements: list[dict] = field(default_factory=list)
    practice_routine: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class CoachReport:
    """Complete coaching report combining all analysis sections."""
    player_name: str = ""
    map_name: str = ""
    match_summary: str = ""

    aim: Optional[AnalysisSection] = None
    counter_strafe: Optional[AnalysisSection] = None
    overall: Optional[AnalysisSection] = None

    # Raw stats
    total_kills: int = 0
    total_deaths: int = 0
    kd_ratio: float = 0.0
    headshot_rate: float = 0.0

    def to_dict(self) -> dict:
        return asdict(self)

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)


@dataclass
class LLMConfig:
    """LLM API configuration."""
    api_key: str
    base_url: str = "https://api.openai.com/v1"
    model_id: str = "gpt-4o-mini"


async def call_llm(
    config: LLMConfig,
    prompt: str,
    max_tokens: int = 2000,
) -> str:
    """Call an OpenAI-compatible LLM API.

    Args:
        config: API configuration (key, base_url, model).
        prompt: The user prompt to send.
        max_tokens: Maximum tokens in the response.

    Returns:
        The LLM's response text.

    Raises:
        httpx.HTTPStatusError: If the API returns an error.
        ValueError: If the response is empty.
    """
    url = f"{config.base_url.rstrip('/')}/chat/completions"

    headers = {
        "Authorization": f"Bearer {config.api_key}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": config.model_id,
        "messages": [
            {
                "role": "system",
                "content": "You are a professional CS2 esports coach and analyst. Always respond with valid JSON only, no markdown formatting or code blocks."
            },
            {
                "role": "user",
                "content": prompt,
            }
        ],
        "max_tokens": max_tokens,
        "temperature": 0.7,
    }

    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(url, json=payload, headers=headers)
        response.raise_for_status()

    data = response.json()
    content = data["choices"][0]["message"]["content"]

    if not content:
        raise ValueError("Empty response from LLM API")

    # Strip markdown code fences if present
    content = content.strip()
    if content.startswith("```"):
        # Remove opening fence (with optional language tag)
        first_newline = content.index("\n")
        content = content[first_newline + 1:]
    if content.endswith("```"):
        content = content[:-3]
    content = content.strip()

    return content


def _parse_llm_json(raw: str) -> dict:
    """Parse LLM response as JSON, with fallback handling."""
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        # Try to find JSON in the response
        start = raw.find("{")
        end = raw.rfind("}") + 1
        if start >= 0 and end > start:
            try:
                return json.loads(raw[start:end])
            except json.JSONDecodeError:
                pass
        logger.warning("Failed to parse LLM response as JSON: %s", raw[:200])
        return {"score": 0, "summary": "Failed to parse LLM response", "details": [], "suggestions": []}


def _format_kill_data(kills: list, limit: int = 30) -> str:
    """Format kill data for the prompt."""
    lines = []
    for k in kills[-limit:]:
        hs = " [HEADSHOT]" if k.headshot else ""
        speed = f" (speed: {k.attacker_speed:.0f})" if k.attacker_speed > 0 else ""
        lines.append(f"  Tick {k.tick}: {k.attacker_name} killed {k.victim_name} with {k.weapon}{hs}{speed}")
    return "\n".join(lines) if lines else "  No kills recorded"


def _format_view_angles(angles: list, limit: int = 50) -> str:
    """Format view angle data for the prompt."""
    lines = []
    for a in angles[-limit:]:
        lines.append(f"  Tick {a.tick}: pitch={a.pitch:.1f}, yaw={a.yaw:.1f}")
    return "\n".join(lines) if lines else "  No view angle data"


def _format_velocities(velocities: list, limit: int = 50) -> str:
    """Format velocity data for the prompt."""
    lines = []
    for v in velocities[-limit:]:
        lines.append(f"  Tick {v.tick}: speed={v.speed:.1f}")
    return "\n".join(lines) if lines else "  No velocity data"


def _format_kill_velocity(kills: list, limit: int = 30) -> str:
    """Format kill events with velocity context."""
    lines = []
    for k in kills[-limit:]:
        hs = " [HS]" if k.headshot else ""
        stationary = " [STOPPED]" if k.attacker_speed < 10 else " [MOVING]" if k.attacker_speed > 50 else ""
        lines.append(
            f"  Tick {k.tick}: {k.attacker_name} killed {k.victim_name} "
            f"with {k.weapon}{hs} | speed={k.attacker_speed:.0f}{stationary}"
        )
    return "\n".join(lines) if lines else "  No kill data"


async def analyze_aim(config: LLMConfig, data: ParsedDemoData) -> AnalysisSection:
    """Run aim analysis via LLM."""
    if not data.kills:
        return AnalysisSection(
            section_type="aim",
            score=0,
            summary="Insufficient kill data for aim analysis.",
            suggestions=["Play more rounds to generate analysis data."],
        )

    stats = data.player_stats
    prompt = AIM_ANALYSIS_PROMPT.format(
        kill_count=len(data.kills),
        kill_data=_format_kill_data(data.kills),
        tick_interval=64,
        view_angle_data=_format_view_angles(data.view_angles),
        total_kills=stats.total_kills if stats else len(data.kills),
        headshot_rate=stats.headshot_rate if stats else 0.0,
        total_deaths=stats.total_deaths if stats else 0,
        kd_ratio=stats.kd_ratio if stats else 0.0,
    )

    raw = await call_llm(config, prompt)
    parsed = _parse_llm_json(raw)

    return AnalysisSection(
        section_type="aim",
        score=parsed.get("score", 0),
        summary=parsed.get("summary", ""),
        details=parsed.get("details", []),
        suggestions=parsed.get("suggestions", []),
    )


async def analyze_counter_strafe(config: LLMConfig, data: ParsedDemoData) -> AnalysisSection:
    """Run counter-strafe analysis via LLM."""
    if not data.kills:
        return AnalysisSection(
            section_type="counter_strafe",
            score=0,
            summary="Insufficient data for counter-strafe analysis.",
            suggestions=["Play more rounds to generate analysis data."],
        )

    # Compute metrics
    speeds_at_kill = [k.attacker_speed for k in data.kills if k.attacker_speed > 0]
    avg_speed = sum(speeds_at_kill) / len(speeds_at_kill) if speeds_at_kill else 0
    stationary = sum(1 for s in speeds_at_kill if s < 10)
    moving = sum(1 for s in speeds_at_kill if s > 50)
    total = len(speeds_at_kill) if speeds_at_kill else 1

    prompt = COUNTER_STRAFE_PROMPT.format(
        kill_velocity_data=_format_kill_velocity(data.kills),
        tick_interval=64,
        velocity_data=_format_velocities(data.velocities),
        avg_speed_at_kill=avg_speed,
        stationary_kills=stationary,
        stationary_pct=stationary / total,
        moving_kills=moving,
        moving_pct=moving / total,
        total_kills=len(data.kills),
    )

    raw = await call_llm(config, prompt)
    parsed = _parse_llm_json(raw)

    return AnalysisSection(
        section_type="counter_strafe",
        score=parsed.get("score", 0),
        summary=parsed.get("summary", ""),
        details=parsed.get("details", []),
        suggestions=parsed.get("suggestions", []),
    )


async def analyze_overall(
    config: LLMConfig,
    aim: AnalysisSection,
    counter_strafe: AnalysisSection,
) -> AnalysisSection:
    """Run overall analysis combining individual sections."""
    prompt = OVERALL_PROMPT.format(
        aim_analysis=json.dumps(aim.to_dict(), indent=2),
        counter_strafe_analysis=json.dumps(counter_strafe.to_dict(), indent=2),
        positioning_analysis="Not available in demo stage",
        utility_analysis="Not available in demo stage",
    )

    raw = await call_llm(config, prompt)
    parsed = _parse_llm_json(raw)

    return AnalysisSection(
        section_type="overall",
        overall_score=parsed.get("overall_score", 0),
        summary=parsed.get("summary", ""),
        strengths=parsed.get("strengths", []),
        weaknesses=parsed.get("weaknesses", []),
        priority_improvements=parsed.get("priority_improvements", []),
        practice_routine=parsed.get("practice_routine", []),
    )


async def run_full_analysis(
    config: LLMConfig,
    data: ParsedDemoData,
) -> CoachReport:
    """Run the full coaching analysis pipeline.

    Runs aim and counter-strafe analyses in parallel, then combines
    with an overall assessment.

    Args:
        config: LLM API configuration.
        data: Parsed demo data.

    Returns:
        Complete CoachReport.
    """
    import asyncio

    report = CoachReport(
        player_name=data.player_name,
        map_name=data.map_name,
        total_kills=data.player_stats.total_kills if data.player_stats else 0,
        total_deaths=data.player_stats.total_deaths if data.player_stats else 0,
        kd_ratio=data.player_stats.kd_ratio if data.player_stats else 0.0,
        headshot_rate=data.player_stats.headshot_rate if data.player_stats else 0.0,
    )

    # Run aim and counter-strafe in parallel
    aim_result, cs_result = await asyncio.gather(
        analyze_aim(config, data),
        analyze_counter_strafe(config, data),
    )

    report.aim = aim_result
    report.counter_strafe = cs_result

    # Run overall analysis
    report.overall = await analyze_overall(config, aim_result, cs_result)

    return report
