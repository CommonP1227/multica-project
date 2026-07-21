# CS2 AI Coach

AI-powered CS2 demo analysis and coaching application.

## Architecture

```
cs2-ai-coach/
├── backend/
│   ├── main.py           # FastAPI server (entry point)
│   ├── demo_parser.py    # Wraps cs2_replay_analyzer for simplified data extraction
│   ├── llm_analyzer.py   # LLM analysis via OpenAI-compatible API
│   ├── prompts.py        # Prompt templates for each analysis dimension
│   └── __init__.py
├── frontend/             # Frontend (see frontend branch)
├── requirements.txt
└── README.md
```

## Quick Start

### 1. Install Dependencies

```bash
cd cs2-ai-coach
pip install -r requirements.txt
```

### 2. Start the Backend

```bash
# From the cs2-ai-coach directory
python -m backend.main

# Or with uvicorn directly
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

The server starts at `http://localhost:8000`.

### 3. API Endpoints

#### Health Check
```bash
curl http://localhost:8000/api/health
```

#### Configure LLM API
```bash
curl -X POST http://localhost:8000/api/config \
  -H "Content-Type: application/json" \
  -d '{
    "api_key": "your-api-key",
    "base_url": "https://api.openai.com/v1",
    "model_id": "gpt-4o-mini"
  }'
```

#### Upload Demo
```bash
curl -X POST http://localhost:8000/api/upload \
  -F "file=@match.dem"
```

#### Run Analysis
```bash
curl -X POST http://localhost:8000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{"player_name": "optional-player-name"}'
```

### 4. API Response Format

#### Upload Response
```json
{
  "success": true,
  "message": "Demo parsed successfully. Map: de_dust2",
  "summary": {
    "map": "de_dust2",
    "tick_rate": 64.0,
    "total_ticks": 64000,
    "player_name": "Player1",
    "kills": 25,
    "view_angle_samples": 1000,
    "velocity_samples": 1000,
    "player_stats": {
      "total_kills": 25,
      "total_deaths": 15,
      "kd_ratio": 1.67,
      "headshot_rate": 0.48
    }
  }
}
```

#### Analysis Response
```json
{
  "success": true,
  "report": {
    "player_name": "Player1",
    "map_name": "de_dust2",
    "aim": {
      "section_type": "aim",
      "score": 7,
      "summary": "Good crosshair placement but spray control needs work.",
      "details": [...],
      "suggestions": [...]
    },
    "counter_strafe": {
      "section_type": "counter_strafe",
      "score": 5,
      "summary": "Counter-strafing is inconsistent.",
      "details": [...],
      "suggestions": [...]
    },
    "overall": {
      "section_type": "overall",
      "overall_score": 6,
      "summary": "...",
      "strengths": [...],
      "weaknesses": [...],
      "priority_improvements": [...],
      "practice_routine": [...]
    }
  }
}
```

## LLM Configuration

The backend supports any OpenAI-compatible API:

| Provider | base_url | Example model_id |
|----------|----------|-----------------|
| OpenAI | `https://api.openai.com/v1` | `gpt-4o-mini` |
| DeepSeek | `https://api.deepseek.com/v1` | `deepseek-chat` |
| Moonshot | `https://api.moonshot.cn/v1` | `moonshot-v1-8k` |
| Local (Ollama) | `http://localhost:11434/v1` | `llama3` |

## Analysis Dimensions

1. **Aim Analysis** - Crosshair placement, flick accuracy, spray control, reaction speed, headshot consistency
2. **Counter-Strafe Analysis** - Stop-shoot discipline, timing, movement accuracy trade-off, jiggle peek technique
3. **Overall Assessment** - Combined analysis with strengths, weaknesses, priority improvements, and practice routine

## Known Limitations (Demo Stage)

- In-memory storage only (no database, no persistence between restarts)
- Single player analysis per upload
- Positioning and utility analysis not yet integrated into LLM prompts
- No user authentication
