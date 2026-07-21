"""
Counter-strafing analysis prompts for CS2 replay data.

Analyzes counter-strafing quality and shooting timing from parsed demo data.
Outputs structured JSON.
"""

from __future__ import annotations

from typing import Any

# System prompt for counter-strafing analysis
COUNTERSTRAFE_SYSTEM_PROMPT = """You are an expert CS2 movement coach and data analyst.
You specialize in analyzing counter-strafing mechanics and shooting timing
from player demo data.

Counter-strafing is the technique of pressing the opposite movement key to
quickly stop before shooting, ensuring first bullet accuracy. Poor counter-strafing
results in inaccurate shots while still moving.

Your analysis must be:
1. Data-driven - base conclusions on velocity and timing data
2. Specific - cite exact timing windows and velocity thresholds
3. Actionable - provide concrete drills and practice routines
4. Contextual - consider weapon type and engagement distance

You MUST respond with valid JSON matching the requested schema exactly.
Do not include any text outside the JSON object."""


class CounterStrafePrompts:
    """Prompts for counter-strafing analysis dimensions."""

    @staticmethod
    def quality_prompt(
        player_name: str,
        tick_data: list[dict[str, Any]],
        kills: list[dict[str, Any]],
    ) -> str:
        """Generate prompt for counter-strafing quality analysis.

        Analyzes how quickly and accurately the player stops before shooting.

        Args:
            player_name: Name of the player being analyzed.
            tick_data: List of tick-level player state dicts.
            kills: List of kill event dicts.

        Returns:
            Formatted prompt string.
        """
        # Extract movement data around kills
        kill_ticks = set()
        for kill in kills:
            if kill.get("attacker_name") == player_name:
                kill_ticks.add(kill.get("tick"))

        # Build velocity timeline around kills
        velocity_data = []
        for tick in tick_data:
            if tick.get("player_name") == player_name:
                t = tick.get("tick", 0)
                # Check if near a kill event (within 32 ticks = ~0.5s)
                near_kill = any(abs(t - kt) < 32 for kt in kill_ticks)
                if near_kill or len(velocity_data) < 200:
                    velocity_data.append({
                        "tick": t,
                        "velocity": tick.get("velocity", 0),
                        "duck": tick.get("duck_amount", 0),
                        "moving": tick.get("velocity", 0) > 30,
                    })

        return f"""Analyze counter-strafing quality for player "{player_name}".

## Movement Data ({len(velocity_data)} data points)
Velocity samples around engagement moments:
{velocity_data[:150]}

## Analysis Tasks

1. **Stop Time Analysis**: How quickly does the player reach zero velocity?
   - Analyze velocity transitions from moving to stopped
   - Calculate average time to stop (in ms)

2. **Counter-Strafe Accuracy**: How accurately does the player counter-strafe?
   - Over-correction rate (velocity goes negative then positive)
   - Under-correction rate (still moving when shooting)

3. **Consistency**: How consistent is the counter-strafing?
   - Variance in stop times
   - Performance across different movement directions

4. **Direction-Specific Analysis**: Does the player counter-strafe better in certain directions?
   - A-D (left-right) vs W-S (forward-backward)

## Required JSON Output Schema
```json
{{
  "average_stop_time_ms": <average time to reach zero velocity in ms>,
  "consistency_score": <0-100, how consistent>,
  "over_counter_strafe_rate": <0-100, % over-corrected>,
  "under_counter_strafe_rate": <0-100, % under-corrected>,
  "by_direction": {{
    "left": <0-100 quality score>,
    "right": <0-100 quality score>,
    "forward": <0-100 quality score>,
    "backward": <0-100 quality score>
  }},
  "suggestions": [
    "<specific counter-strafe drill 1>",
    "<specific counter-strafe drill 2>"
  ]
}}
```

Respond with ONLY the JSON object, no markdown formatting."""

    @staticmethod
    def timing_prompt(
        player_name: str,
        tick_data: list[dict[str, Any]],
        kills: list[dict[str, Any]],
    ) -> str:
        """Generate prompt for shooting timing analysis.

        Analyzes whether the player shoots at the right time (after stopping).

        Args:
            player_name: Name of the player being analyzed.
            tick_data: List of tick-level player state dicts.
            kills: List of kill event dicts.

        Returns:
            Formatted prompt string.
        """
        # Build engagement timing data
        engagements = []
        for kill in kills[:30]:
            if kill.get("attacker_name") == player_name:
                engagements.append({
                    "tick": kill.get("tick"),
                    "weapon": kill.get("weapon"),
                    "headshot": kill.get("headshot"),
                    # Velocity at kill tick would be ideal but we estimate
                })

        return f"""Analyze shooting timing for player "{player_name}".

## Engagement Data ({len(engagements)} engagements)
{engagements}

## Tick Data Context
Movement and aim data available for analysis.

## Analysis Tasks

1. **Shoot-Before-Stop Rate**: How often does the player shoot while still moving?
   - Estimate % of shots fired before fully stopped
   - Consider weapon type (SMGs more forgiving than rifles)

2. **Timing Precision**: How well-timed are the shots after stopping?
   - Ideal: shoot immediately upon reaching zero velocity
   - Too early: inaccurate shot
   - Too late: wasted time, enemy can peek

3. **Burst Discipline**: Does the player control burst length appropriately?
   - Tap firing for long range
   - Bursting for medium range
   - Spraying for close range

4. **Weapon-Appropriate Timing**: Does timing match weapon characteristics?
   - AWP: must be perfectly still
   - AK-47: first 3 bullets accurate while standing
   - SMGs: more forgiving, can shoot while moving

## Required JSON Output Schema
```json
{{
  "shoot_before_stop_rate": <0-100, % of shots fired before fully stopped>,
  "average_timing_error_ms": <average ms between stop and first shot>,
  "burst_discipline_score": <0-100, burst control quality>,
  "tap_vs_spray_appropriateness": <0-100, correct weapon usage>,
  "suggestions": [
    "<specific timing drill 1>",
    "<specific timing drill 2>"
  ]
}}
```

Respond with ONLY the JSON object, no markdown formatting."""

    @staticmethod
    def combined_counterstrafe_prompt(
        player_name: str,
        tick_data: list[dict[str, Any]],
        kills: list[dict[str, Any]],
    ) -> str:
        """Generate a single prompt for comprehensive counter-strafing analysis.

        Combines quality and timing analysis into one prompt for efficiency.

        Args:
            player_name: Name of the player being analyzed.
            tick_data: List of tick-level player state dicts.
            kills: List of kill event dicts.

        Returns:
            Formatted prompt string for combined analysis.
        """
        # Prepare movement data
        player_ticks = [t for t in tick_data if t.get("player_name") == player_name][:300]
        player_kills = [k for k in kills if k.get("attacker_name") == player_name][:30]

        velocity_timeline = []
        for tick in player_ticks[:100]:
            velocity_timeline.append({
                "t": tick.get("tick"),
                "v": tick.get("velocity", 0),
                "d": tick.get("duck_amount", 0),
            })

        kill_info = []
        for kill in player_kills:
            kill_info.append({
                "t": kill.get("tick"),
                "w": kill.get("weapon"),
                "hs": kill.get("headshot"),
            })

        return f"""Perform a comprehensive counter-strafing analysis for "{player_name}".

## Data Summary
- Total ticks analyzed: {len(player_ticks)}
- Total kills: {len(player_kills)}

## Velocity Timeline (tick, velocity, duck_amount)
{velocity_timeline}

## Kill Events
{kill_info}

## Analyze ALL of the following:

### 1. Counter-Strafe Quality
- Average time to reach zero velocity
- Over/under-correction rates
- Consistency across directions
- Direction-specific performance

### 2. Shooting Timing
- Shoot-before-stop rate
- Timing precision (ms between stop and shot)
- Burst discipline
- Weapon-appropriate timing

## Required JSON Output Schema
```json
{{
  "quality": {{
    "average_stop_time_ms": <number>,
    "consistency_score": <0-100>,
    "over_counter_strafe_rate": <0-100>,
    "under_counter_strafe_rate": <0-100>,
    "by_direction": {{
      "left": <0-100>,
      "right": <0-100>,
      "forward": <0-100>,
      "backward": <0-100>
    }},
    "suggestions": ["<drill suggestion>"]
  }},
  "timing": {{
    "shoot_before_stop_rate": <0-100>,
    "average_timing_error_ms": <number>,
    "burst_discipline_score": <0-100>,
    "tap_vs_spray_appropriateness": <0-100>,
    "suggestions": ["<drill suggestion>"]
  }},
  "overall_score": <0-100 weighted average>,
  "key_strengths": ["<strength 1>", "<strength 2>"],
  "key_weaknesses": ["<weakness 1>", "<weakness 2>"],
  "priority_improvements": ["<top priority 1>", "<top priority 2>"]
}}
```

Respond with ONLY the JSON object, no markdown formatting."""
