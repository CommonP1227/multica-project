# CS2 Replay Analyzer

CS2 demo file analyzer with LLM-powered coaching feedback.

## Features

- **Demo Parsing**: Extract player data from `.dem` files using demoparser2
- **Aiming Analysis**: Crosshair placement, reaction time, first bullet accuracy
- **Counter-Strafing Analysis**: Counter-strafe quality, shooting timing
- **Structured Reports**: JSON output with scores, suggestions, and training priorities

## Installation

```bash
pip install -e .
```

## Configuration

Set your LLM API credentials via environment variables:

```bash
export CS2_LLM_API_KEY="sk-your-api-key"
export CS2_LLM_BASE_URL="https://api.openai.com/v1"
export CS2_LLM_MODEL_ID="gpt-4o"
```

Or create a config file at `~/.cs2_coach/llm_config.json`:

```json
{
  "api_key": "sk-your-api-key",
  "base_url": "https://api.openai.com/v1",
  "model_id": "gpt-4o",
  "max_tokens": 4096,
  "temperature": 0.3
}
```

## Usage

### CLI (Demo Parsing)

```bash
# Parse a demo file
python -m cs2_replay_analyzer match.dem

# With sampling interval
python -m cs2_replay_analyzer match.dem --tick-interval 64

# Save to file
python -m cs2_replay_analyzer match.dem --output result.json
```

### Python API (LLM Analysis)

```python
from cs2_replay_analyzer.llm import LLMConfig, CS2Analyzer

# Configure LLM
config = LLMConfig.from_env()  # Or LLMConfig(api_key="...", ...)

# Create analyzer
analyzer = CS2Analyzer(config)

# demo_data is from CS2DemoParser output
report = analyzer.analyze(demo_data, player_name="Player1")

# Access results
print(report.aiming.overall_score)
print(report.counter_strafe.overall_score)
print(report.executive_summary)
print(report.to_json())
```

### Analysis Report Structure

```json
{
  "player_name": "Player1",
  "match_map": "de_dust2",
  "analysis_version": "1.0",
  "overall_score": 72.2,
  "executive_summary": "Good crosshair placement. Needs improvement: reaction time.",
  "training_priorities": ["Practice reaction drills", "Counter-strafe consistency"],
  "aiming": {
    "crosshair_placement": {
      "score": 80.0,
      "head_level_accuracy": 75.0,
      "pre_aim_quality": 70.0,
      "common_mistakes": ["Crosshair slightly below head level"],
      "suggestions": ["Practice keeping crosshair at head level"]
    },
    "reaction_time": {
      "average_ms": 250.0,
      "fastest_ms": 200.0,
      "slowest_ms": 320.0,
      "consistency_score": 70.0,
      "by_weapon": {"ak47": 240.0},
      "suggestions": ["Practice reaction time drills"]
    },
    "first_bullet_accuracy": {
      "overall_accuracy": 65.0,
      "by_distance": {"short_range": 75.0, "medium_range": 60.0, "long_range": 45.0},
      "by_weapon": {"ak47": 55.0},
      "spray_transfer_rate": 40.0,
      "suggestions": ["Practice on workshop maps"]
    },
    "overall_score": 75.0,
    "key_strengths": ["Good crosshair placement"],
    "key_weaknesses": ["Reaction time could be faster"],
    "priority_improvements": ["Practice reaction drills"]
  },
  "counter_strafe": {
    "quality": {
      "average_stop_time_ms": 45.0,
      "consistency_score": 70.0,
      "over_counter_strafe_rate": 10.0,
      "under_counter_strafe_rate": 15.0,
      "by_direction": {"left": 75.0, "right": 65.0},
      "suggestions": ["Practice counter-strafing drills"]
    },
    "timing": {
      "shoot_before_stop_rate": 12.0,
      "average_timing_error_ms": 20.0,
      "burst_discipline_score": 65.0,
      "tap_vs_spray_appropriateness": 70.0,
      "suggestions": ["Practice timing drills"]
    },
    "overall_score": 68.0,
    "key_strengths": ["Good timing"],
    "key_weaknesses": ["Inconsistent counter-strafe"],
    "priority_improvements": ["Practice counter-strafe consistency"]
  }
}
```

## Running Tests

```bash
python -m pytest tests/ -v
```

## Project Structure

```
cs2_replay_analyzer/
├── __init__.py
├── __main__.py          # CLI entry point
├── cli.py               # CLI implementation
├── models.py            # Demo data models
├── parser.py            # Demo file parser (demoparser2)
├── extractors/          # Data extraction modules
│   ├── ticks.py
│   ├── events.py
│   └── economy.py
└── llm/                 # LLM analysis module
    ├── __init__.py
    ├── client.py        # Unified LLM API client
    ├── config.py        # Configuration management
    ├── models.py        # Analysis output models
    ├── analyzer.py      # Main analysis orchestrator
    └── prompts/         # Prompt engineering
        ├── __init__.py
        ├── aiming.py    # Aiming analysis prompts
        └── counterstrafe.py  # Counter-strafing prompts
```
