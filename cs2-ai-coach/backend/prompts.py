"""
Prompt templates for CS2 AI Coach LLM analysis.

Each prompt takes parsed demo data and produces structured JSON output
with score, summary, details, and suggestions.
"""

AIM_ANALYSIS_PROMPT = """You are a CS2 (Counter-Strike 2) professional aim coach. Analyze the following kill and view angle data from a player's demo and provide detailed aim analysis.

## Input Data

### Kill Events (recent {kill_count} kills)
{kill_data}

### View Angle Samples (pitch/yaw over time, sampled every {tick_interval} ticks)
{view_angle_data}

### Player Stats
- Total kills: {total_kills}
- Headshot rate: {headshot_rate:.1%}
- Total deaths: {total_deaths}
- K/D ratio: {kd_ratio:.2f}

## Analysis Dimensions

Evaluate the player's aim across these dimensions:
1. **Crosshair Placement** - Is the crosshair at head level? Does it track common angles?
2. **Flick Accuracy** - How well does the player snap to targets?
3. **Spray Control** - Are kills from spray or tap? How consistent?
4. **Reaction Speed** - Based on view angle changes near kill ticks
5. **Headshot Consistency** - Headshot rate and patterns

## Output Format

You MUST respond with valid JSON only, no markdown fences, no extra text:

{{
  "score": <1-10>,
  "summary": "<2-3 sentence overall assessment>",
  "details": [
    {{"dimension": "Crosshair Placement", "score": <1-10>, "note": "<brief observation>"}},
    {{"dimension": "Flick Accuracy", "score": <1-10>, "note": "<brief observation>"}},
    {{"dimension": "Spray Control", "score": <1-10>, "note": "<brief observation>"}},
    {{"dimension": "Reaction Speed", "score": <1-10>, "note": "<brief observation>"}},
    {{"dimension": "Headshot Consistency", "score": <1-10>, "note": "<brief observation>"}}
  ],
  "suggestions": [
    "<specific actionable improvement tip 1>",
    "<specific actionable improvement tip 2>",
    "<specific actionable improvement tip 3>"
  ]
}}"""

COUNTER_STRAFE_PROMPT = """You are a CS2 movement coach specializing in counter-strafing technique. Analyze the following velocity and shooting data to evaluate the player's counter-strafing ability.

## Input Data

### Kill Events with Velocity Context
{kill_velocity_data}

### Velocity Samples (speed over time, sampled every {tick_interval} ticks)
{velocity_data}

### Key Metrics
- Average speed at kill: {avg_speed_at_kill:.1f} units/s
- Kills while stationary (speed < 10): {stationary_kills} ({stationary_pct:.1%})
- Kills while moving (speed > 50): {moving_kills} ({moving_pct:.1%})
- Total kills analyzed: {total_kills}

## Analysis Dimensions

Evaluate counter-strafing across:
1. **Stop-Shoot Discipline** - Does the player stop before shooting?
2. **Counter-Strafe Timing** - How quickly do they decelerate?
3. **Movement Accuracy Trade-off** - Accuracy vs mobility balance
4. **Jiggle Peek Technique** - Quick peek and counter-strafe patterns
5. **Consistency** - Is the technique applied consistently?

## Output Format

You MUST respond with valid JSON only, no markdown fences, no extra text:

{{
  "score": <1-10>,
  "summary": "<2-3 sentence overall assessment>",
  "details": [
    {{"dimension": "Stop-Shoot Discipline", "score": <1-10>, "note": "<brief observation>"}},
    {{"dimension": "Counter-Strafe Timing", "score": <1-10>, "note": "<brief observation>"}},
    {{"dimension": "Movement Accuracy Trade-off", "score": <1-10>, "note": "<brief observation>"}},
    {{"dimension": "Jiggle Peek Technique", "score": <1-10>, "note": "<brief observation>"}},
    {{"dimension": "Consistency", "score": <1-10>, "note": "<brief observation>"}}
  ],
  "suggestions": [
    "<specific actionable improvement tip 1>",
    "<specific actionable improvement tip 2>",
    "<specific actionable improvement tip 3>"
  ]
}}"""

POSITIONING_PROMPT = """You are a CS2 tactical coach. Analyze the player's positioning and game sense based on the following data.

## Input Data

### Position Samples (X, Y, Z over time)
{position_data}

### Death Events
{death_data}

### Economy Snapshots
{economy_data}

### Key Metrics
- Total rounds played: {total_rounds}
- Average survival time: {avg_survival_ticks} ticks
- Trades received: {trade_kills}
- Deaths from behind: {deaths_from_behind}

## Analysis Dimensions

1. **Angle Holding** - Does the player use good angles?
2. **Rotation Timing** - When and how do they rotate?
3. **Trade Positioning** - Are they positioned to trade teammates?
4. **Economy Awareness** - Do buys match the team economy?
5. **Map Control** - Understanding of map control principles

## Output Format

You MUST respond with valid JSON only, no markdown fences, no extra text:

{{
  "score": <1-10>,
  "summary": "<2-3 sentence overall assessment>",
  "details": [
    {{"dimension": "Angle Holding", "score": <1-10>, "note": "<brief observation>"}},
    {{"dimension": "Rotation Timing", "score": <1-10>, "note": "<brief observation>"}},
    {{"dimension": "Trade Positioning", "score": <1-10>, "note": "<brief observation>"}},
    {{"dimension": "Economy Awareness", "score": <1-10>, "note": "<brief observation>"}},
    {{"dimension": "Map Control", "score": <1-10>, "note": "<brief observation>"}}
  ],
  "suggestions": [
    "<specific actionable improvement tip 1>",
    "<specific actionable improvement tip 2>",
    "<specific actionable improvement tip 3>"
  ]
}}"""

UTILITY_PROMPT = """You are a CS2 utility usage coach. Analyze the player's grenade usage from the following data.

## Input Data

### Grenade Events
{grenade_data}

### Key Metrics
- Total grenades thrown: {total_grenades}
- Smokes: {smoke_count}
- Flashes: {flash_count}
- HE grenades: {he_count}
- Molotovs/Incendiaries: {molotov_count}

## Analysis Dimensions

1. **Smoke Placement** - Are smokes placed effectively?
2. **Flash Usage** - Pop flashes vs self-flashes
3. **Molotov Timing** - Area denial effectiveness
4. **HE Value** - Damage per grenade
5. **Utility Economy** - Buying patterns and usage rate

## Output Format

You MUST respond with valid JSON only, no markdown fences, no extra text:

{{
  "score": <1-10>,
  "summary": "<2-3 sentence overall assessment>",
  "details": [
    {{"dimension": "Smoke Placement", "score": <1-10>, "note": "<brief observation>"}},
    {{"dimension": "Flash Usage", "score": <1-10>, "note": "<brief observation>"}},
    {{"dimension": "Molotov Timing", "score": <1-10>, "note": "<brief observation>"}},
    {{"dimension": "HE Value", "score": <1-10>, "note": "<brief observation>"}},
    {{"dimension": "Utility Economy", "score": <1-10>, "note": "<brief observation>"}}
  ],
  "suggestions": [
    "<specific actionable improvement tip 1>",
    "<specific actionable improvement tip 2>",
    "<specific actionable improvement tip 3>"
  ]
}}"""

OVERALL_PROMPT = """You are a CS2 head coach providing a comprehensive performance review. Based on the individual analysis results below, provide an overall assessment.

## Individual Analyses

### Aim Analysis
{aim_analysis}

### Counter-Strafe Analysis
{counter_strafe_analysis}

### Positioning Analysis (if available)
{positioning_analysis}

### Utility Analysis (if available)
{utility_analysis}

## Output Format

You MUST respond with valid JSON only, no markdown fences, no extra text:

{{
  "overall_score": <1-10>,
  "summary": "<3-5 sentence comprehensive assessment>",
  "strengths": ["<strength 1>", "<strength 2>"],
  "weaknesses": ["<weakness 1>", "<weakness 2>"],
  "priority_improvements": [
    {{"area": "<area>", "impact": "high|medium|low", "action": "<specific action>"}},
    {{"area": "<area>", "impact": "high|medium|low", "action": "<specific action>"}},
    {{"area": "<area>", "impact": "high|medium|low", "action": "<specific action>"}}
  ],
  "practice_routine": [
    "<daily practice item 1>",
    "<daily practice item 2>",
    "<daily practice item 3>"
  ]
}}"""
