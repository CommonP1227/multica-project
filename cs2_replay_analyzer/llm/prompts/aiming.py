"""
Aiming analysis prompts for CS2 replay data.

Analyzes crosshair placement, reaction time, and first bullet accuracy
from parsed demo data. Outputs structured JSON.
"""

from __future__ import annotations

from typing import Any

# System prompt for all aiming analysis tasks
AIMING_SYSTEM_PROMPT = """You are an expert CS2 (Counter-Strike 2) aim coach and data analyst.
You analyze player performance data extracted from demo files and provide
detailed, actionable feedback.

Your analysis must be:
1. Data-driven - base all conclusions on the provided metrics
2. Specific - cite exact numbers, tick ranges, and weapon types
3. Actionable - provide concrete practice recommendations
4. Comparative - benchmark against skill levels (Silver, Gold Nova, AK, DMG, Global, Pro)

You MUST respond with valid JSON matching the requested schema exactly.
Do not include any text outside the JSON object."""


class AimingPrompts:
    """Prompts for aiming analysis dimensions."""

    @staticmethod
    def crosshair_placement_prompt(
        player_name: str,
        tick_data: list[dict[str, Any]],
        kills: list[dict[str, Any]],
        map_name: str,
    ) -> str:
        """Generate prompt for crosshair placement analysis.

        Args:
            player_name: Name of the player being analyzed.
            tick_data: List of tick-level player state dicts.
            kills: List of kill event dicts.
            map_name: Map being played.

        Returns:
            Formatted prompt string.
        """
        # Extract relevant crosshair data points
        view_angles = []
        for tick in tick_data[:500]:  # Limit data points
            if tick.get("player_name") == player_name:
                view_angles.append({
                    "tick": tick.get("tick"),
                    "pitch": tick.get("view_angle", {}).get("pitch", 0),
                    "yaw": tick.get("view_angle", {}).get("yaw", 0),
                    "position": tick.get("position", {}),
                })

        kill_context = []
        for kill in kills[:50]:
            if kill.get("attacker_name") == player_name:
                kill_context.append({
                    "weapon": kill.get("weapon"),
                    "headshot": kill.get("headshot"),
                    "through_smoke": kill.get("through_smoke"),
                    "no_scope": kill.get("no_scope"),
                })

        return f"""Analyze crosshair placement for player "{player_name}" on {map_name}.

## Player Data (sample of {len(view_angles)} ticks)
View angle samples (pitch, yaw):
{view_angles[:100]}

## Kill Context ({len(kill_context)} kills analyzed)
{kill_context}

## Analysis Tasks

1. **Head Level Consistency**: How consistently does the player keep crosshair at head level?
   - Analyze pitch angle stability
   - Calculate estimated % of time at head level

2. **Pre-aim Quality**: How well does the player pre-aim common angles?
   - Analyze yaw changes before engagements
   - Check if crosshair is placed at common peek spots

3. **Crosshair Placement During Movement**: Does crosshair stay at head level while moving?
   - Analyze angle stability during velocity changes

## Required JSON Output Schema
```json
{{
  "score": <0-100 overall crosshair placement score>,
  "head_level_accuracy": <0-100, estimated % time at head level>,
  "pre_aim_quality": <0-100, pre-aim quality score>,
  "common_mistakes": [
    "<mistake 1 with specific data reference>",
    "<mistake 2>"
  ],
  "suggestions": [
    "<specific practice suggestion 1>",
    "<specific practice suggestion 2>"
  ]
}}
```

Respond with ONLY the JSON object, no markdown formatting."""

    @staticmethod
    def reaction_time_prompt(
        player_name: str,
        tick_data: list[dict[str, Any]],
        kills: list[dict[str, Any]],
    ) -> str:
        """Generate prompt for reaction time analysis.

        Args:
            player_name: Name of the player being analyzed.
            tick_data: List of tick-level player state dicts.
            kills: List of kill event dicts.

        Returns:
            Formatted prompt string.
        """
        # Build engagement timeline
        engagements = []
        for i, kill in enumerate(kills[:30]):
            if kill.get("attacker_name") == player_name:
                engagements.append({
                    "kill_index": i,
                    "weapon": kill.get("weapon"),
                    "headshot": kill.get("headshot"),
                    "tick": kill.get("tick"),
                })

        return f"""Analyze reaction time for player "{player_name}".

## Engagement Data ({len(engagements)} engagements)
{engagements}

## Tick Data Context
Player movement and aim data available for {len(tick_data)} ticks.

## Analysis Tasks

1. **Average Reaction Time**: Estimate reaction time from enemy appearance to first shot
   - Use tick data to identify engagement windows
   - Account for weapon fire rate limitations

2. **Reaction Consistency**: How consistent are the player's reactions?
   - Calculate variance in estimated reaction times
   - Identify patterns (better/worse in specific situations)

3. **Weapon-Specific Reactions**: Reaction time varies by weapon type
   - AWP vs rifle vs pistol reaction patterns
   - Holding angles vs pushing reactions

## Required JSON Output Schema
```json
{{
  "average_ms": <estimated average reaction time in ms>,
  "fastest_ms": <fastest estimated reaction>,
  "slowest_ms": <slowest estimated reaction>,
  "consistency_score": <0-100, how consistent>,
  "by_weapon": {{
    "<weapon_name>": <avg ms>,
    "AWP": <avg ms>,
    "AK-47": <avg ms>
  }},
  "suggestions": [
    "<specific reaction training suggestion 1>",
    "<specific reaction training suggestion 2>"
  ]
}}
```

Respond with ONLY the JSON object, no markdown formatting."""

    @staticmethod
    def first_bullet_accuracy_prompt(
        player_name: str,
        tick_data: list[dict[str, Any]],
        kills: list[dict[str, Any]],
    ) -> str:
        """Generate prompt for first bullet accuracy analysis.

        Args:
            player_name: Name of the player being analyzed.
            tick_data: List of tick-level player state dicts.
            kills: List of kill event dicts.

        Returns:
            Formatted prompt string.
        """
        # Build shot data
        shots = []
        for kill in kills[:30]:
            if kill.get("attacker_name") == player_name:
                shots.append({
                    "weapon": kill.get("weapon"),
                    "headshot": kill.get("headshot"),
                    "penetrated": kill.get("penetrated"),
                    "no_scope": kill.get("no_scope"),
                    "through_smoke": kill.get("through_smoke"),
                })

        return f"""Analyze first bullet accuracy for player "{player_name}".

## Shot Data ({len(shots)} confirmed hits)
{shots}

## Analysis Tasks

1. **First Bullet Accuracy**: What % of first shots hit the target?
   - Analyze headshot rate as proxy for first bullet accuracy
   - Consider weapon type (rifle vs AWP vs SMG)

2. **Accuracy by Distance**: How does accuracy change with distance?
   - Estimate engagement distances from position data
   - Short/medium/long range breakdown

3. **Spray Transfer**: How well does the player transfer sprays?
   - Multi-kill sequences analysis
   - Spray control consistency

## Required JSON Output Schema
```json
{{
  "overall_accuracy": <0-100 estimated first bullet accuracy>,
  "by_distance": {{
    "short_range": <0-100 accuracy>,
    "medium_range": <0-100 accuracy>,
    "long_range": <0-100 accuracy>
  }},
  "by_weapon": {{
    "<weapon_name>": <0-100 accuracy>,
    "AK-47": <accuracy>,
    "M4A4": <accuracy>
  }},
  "spray_transfer_rate": <0-100, successful spray transfers>,
  "suggestions": [
    "<specific accuracy training suggestion 1>",
    "<specific accuracy training suggestion 2>"
  ]
}}
```

Respond with ONLY the JSON object, no markdown formatting."""

    @staticmethod
    def combined_aiming_prompt(
        player_name: str,
        tick_data: list[dict[str, Any]],
        kills: list[dict[str, Any]],
        map_name: str,
    ) -> str:
        """Generate a single prompt for comprehensive aiming analysis.

        Combines all three sub-analyses into one prompt for efficiency.

        Args:
            player_name: Name of the player being analyzed.
            tick_data: List of tick-level player state dicts.
            kills: List of kill event dicts.
            map_name: Map being played.

        Returns:
            Formatted prompt string for combined analysis.
        """
        # Prepare data samples
        player_ticks = [t for t in tick_data if t.get("player_name") == player_name][:300]
        player_kills = [k for k in kills if k.get("attacker_name") == player_name][:30]

        view_sample = []
        for tick in player_ticks[:50]:
            view_sample.append({
                "t": tick.get("tick"),
                "p": tick.get("view_angle", {}).get("pitch", 0),
                "y": tick.get("view_angle", {}).get("yaw", 0),
                "v": tick.get("velocity", 0),
            })

        kill_sample = []
        for kill in player_kills:
            kill_sample.append({
                "w": kill.get("weapon"),
                "hs": kill.get("headshot"),
                "pen": kill.get("penetrated"),
                "smoke": kill.get("through_smoke"),
            })

        return f"""Perform a comprehensive aiming analysis for "{player_name}" on {map_name}.

## Data Summary
- Total ticks analyzed: {len(player_ticks)}
- Total kills: {len(player_kills)}

## View Angle Samples (pitch, yaw, velocity)
{view_sample}

## Kill Details
{kill_sample}

## Analyze ALL of the following:

### 1. Crosshair Placement
- Head level consistency (pitch stability)
- Pre-aim quality at common angles
- Crosshair placement during movement

### 2. Reaction Time
- Estimated average reaction time
- Consistency across engagements
- Weapon-specific patterns

### 3. First Bullet Accuracy
- Overall first bullet hit rate
- Accuracy by estimated distance
- Spray transfer success rate

## Required JSON Output Schema
```json
{{
  "crosshair_placement": {{
    "score": <0-100>,
    "head_level_accuracy": <0-100>,
    "pre_aim_quality": <0-100>,
    "common_mistakes": ["<mistake with data ref>"],
    "suggestions": ["<practice suggestion>"]
  }},
  "reaction_time": {{
    "average_ms": <number>,
    "fastest_ms": <number>,
    "slowest_ms": <number>,
    "consistency_score": <0-100>,
    "by_weapon": {{"<weapon>": <ms>}},
    "suggestions": ["<training suggestion>"]
  }},
  "first_bullet_accuracy": {{
    "overall_accuracy": <0-100>,
    "by_distance": {{"short_range": <0-100>, "medium_range": <0-100>, "long_range": <0-100>}},
    "by_weapon": {{"<weapon>": <0-100>}},
    "spray_transfer_rate": <0-100>,
    "suggestions": ["<training suggestion>"]
  }},
  "overall_score": <0-100 weighted average>,
  "key_strengths": ["<strength 1>", "<strength 2>"],
  "key_weaknesses": ["<weakness 1>", "<weakness 2>"],
  "priority_improvements": ["<top priority 1>", "<top priority 2>"]
}}
```

Respond with ONLY the JSON object, no markdown formatting."""
