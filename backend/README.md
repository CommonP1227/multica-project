# CS2 AI Coach - Backend API

Flask-based API server that bridges the frontend with the CS2 demo parser (Agent A's `cs2_replay_analyzer`).

## Quick Start

```bash
# From project root
pip install -r requirements.txt
python backend/api_server.py

# Or use the startup script
chmod +x backend/start.sh
./backend/start.sh
```

The server starts at `http://localhost:5000` and serves both the API and the frontend.

## API Endpoints

### `POST /api/upload`
Upload a `.dem` file.

**Request:** `multipart/form-data` with `file` field

**Response:**
```json
{
  "file_id": "a1b2c3d4",
  "filename": "match.dem",
  "size": 12345678,
  "message": "File uploaded successfully"
}
```

### `POST /api/analyze`
Analyze an uploaded demo file.

**Request JSON:**
```json
{
  "file_id": "a1b2c3d4",
  "config": {
    "apiKey": "sk-...",
    "baseUrl": "https://api.openai.com/v1",
    "modelId": "gpt-4"
  }
}
```

The `config` field is optional. Without it, the built-in deterministic coaching engine is used.

**Response JSON:**
```json
{
  "player_name": "Player1",
  "match_info": { "map": "de_dust2", "tick_rate": 64, "total_ticks": 64000 },
  "match_stats": { "kills": 18, "deaths": 14, "assists": 3, "kd_ratio": 1.29, "headshot_pct": 55.6, "adr": 78.5 },
  "overall": { "score": 65, "description": "..." },
  "aim": { "score": 62, "description": "..." },
  "counterStrafe": { "score": 58, "description": "..." },
  "positioning": { "score": 70, "description": "..." },
  "utility": { "score": 45, "description": "..." },
  "tips": ["...", "..."]
}
```

All scores are 0-100 integers.

### `GET /api/config`
Load saved LLM configuration.

### `POST /api/config`
Save LLM configuration.

**Request JSON:** `{ "apiKey": "...", "baseUrl": "...", "modelId": "..." }`

## Architecture

```
Frontend (browser)
    │
    ├── POST /api/upload  →  Saves .dem file, returns file_id
    ├── POST /api/analyze →  cs2_replay_analyzer → stats → coaching feedback
    └── POST /api/config  →  Persists LLM config
```

The analyze pipeline:
1. Parse `.dem` with `CS2DemoParser` (Agent A's code)
2. Extract per-player stats (kills, deaths, headshots, etc.)
3. Generate coaching feedback via deterministic engine (always works)
4. If LLM is configured, optionally re-analyse for richer prose

## Testing

```bash
# Test with curl
curl -F "file=@match.dem" http://localhost:5000/api/upload
curl -X POST http://localhost:5000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{"file_id": "<from-upload>"}'
```
