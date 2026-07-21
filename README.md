# CS2 Replay Analyzer

CS2 demo file data extraction module for AI coaching analysis.

Parses `.dem` files using [demoparser2](https://github.com/LaihoE/demoparser2) and outputs standardized JSON data for downstream analysis.

## Features

- **Tick-level player data**: position (X/Y/Z), view angles (pitch/yaw), velocity, duck amount, health, armor, equipment
- **Kill events**: attacker/victim, weapon, headshot, wallbang, no-scope, through-smoke, flash assist
- **Grenade events**: thrower, grenade type, throw position, detonation position
- **Economy snapshots**: balance, total cash spent, equipment value
- **Match metadata**: map, tick rate, playback ticks/frames
- **CLI interface**: `python -m cs2_replay_analyzer` with flexible options

## Installation

```bash
pip install -r requirements.txt
```

Dependencies: `demoparser2>=0.40.0`, `pandas>=2.0.0`

## Usage

### CLI

```bash
# Full parse, output JSON to stdout
python -m cs2_replay_analyzer match.dem

# Sample every 64 ticks (~1 snapshot/sec for 64-tick demos)
python -m cs2_replay_analyzer match.dem --tick-interval 64

# Save to file
python -m cs2_replay_analyzer match.dem --output result.json

# Summary only
python -m cs2_replay_analyzer match.dem --summary

# Filter by player Steam IDs
python -m cs2_replay_analyzer match.dem --players 76561198012345678

# List available events/fields
python -m cs2_replay_analyzer match.dem --list-events
python -m cs2_replay_analyzer match.dem --list-fields
```

### Python API

```python
from cs2_replay_analyzer.parser import CS2DemoParser

parser = CS2DemoParser("match.dem")
result = parser.parse(tick_interval=64)

# Access structured data
print(f"Map: {result.match_info.map_name}")
print(f"Kills: {len(result.kills)}")
print(f"Tick data points: {len(result.player_ticks)}")

# Export JSON
json_str = result.to_json()
with open("output.json", "w") as f:
    f.write(json_str)

# Get summary
print(result.summary())
```

### JSON Output Format

```json
{
  "match_info": {
    "map_name": "de_dust2",
    "tick_rate": 64.0,
    "playback_ticks": 64000
  },
  "player_ticks": [
    {
      "tick": 0,
      "steamid": 76561198012345678,
      "player_name": "Player1",
      "position": {"x": 100.0, "y": 200.0, "z": 0.0},
      "view_angle": {"pitch": 0.0, "yaw": 90.0},
      "velocity": 250.0,
      "duck_amount": 0.0,
      "health": 100,
      "armor": 100,
      "team": "CT",
      "is_alive": true,
      "has_helmet": true,
      "has_defuser": false
    }
  ],
  "kills": [
    {
      "tick": 500,
      "attacker_steamid": 111,
      "attacker_name": "Attacker",
      "victim_steamid": 222,
      "victim_name": "Victim",
      "weapon": "ak47",
      "headshot": true,
      "penetrated": false
    }
  ],
  "grenades": [
    {
      "tick": 300,
      "thrower_steamid": 111,
      "thrower_name": "Player",
      "grenade_type": "smokegrenade",
      "throw_position": {"x": 100.0, "y": 200.0, "z": 0.0},
      "detonation_position": {"x": 150.0, "y": 250.0, "z": 0.0}
    }
  ],
  "economy": [
    {
      "tick": 0,
      "steamid": 111,
      "player_name": "Player",
      "balance": 4500,
      "total_cash_spent": 15000,
      "equipment_value": 4700,
      "team": "CT"
    }
  ]
}
```

## Testing

```bash
# Run unit tests
pytest tests/ -v

# Run integration tests (requires a real .dem file)
CS2_DEMO_PATH=/path/to/match.dem pytest tests/ -v
```

## Project Structure

```
cs2_replay_analyzer/
├── __init__.py          # Package metadata
├── __main__.py          # CLI entry point
├── cli.py               # CLI implementation
├── models.py            # Data models (dataclasses)
├── parser.py            # Main parser (wraps demoparser2)
└── extractors/
    ├── __init__.py
    ├── ticks.py          # Tick-level player data
    ├── events.py         # Kill & grenade events
    └── economy.py        # Economy snapshots
```
