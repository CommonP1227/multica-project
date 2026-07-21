# CS2 AI Coach

An AI-powered CS2 coaching tool that analyzes `.dem` replay files and provides detailed feedback on aim, counter-strafing, positioning, and utility usage.

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Start the backend server (serves both API and frontend)
python backend/api_server.py

# Open in browser
# http://localhost:5000
```

Or use the startup script:
```bash
./backend/start.sh
```

## Architecture

```
┌─────────────────────────────────────────────────────┐
│  Browser (frontend/)                                │
│  index.html + js/app.js + js/results.js             │
│                                                     │
│  Upload .dem → POST /api/upload → POST /api/analyze │
│                                       ↓             │
│                              Show coaching feedback  │
└────────────────────────┬────────────────────────────┘
                         │ HTTP
┌────────────────────────▼────────────────────────────┐
│  Flask API (backend/api_server.py)                  │
│                                                     │
│  /api/upload   → Save file, return file_id          │
│  /api/analyze  → Parse demo → Stats → Coaching      │
│  /api/config   → Manage LLM configuration           │
└────────────────────────┬────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────┐
│  CS2 Demo Parser (cs2_replay_analyzer/)             │
│                                                     │
│  demoparser2 → tick data, kills, grenades, economy  │
└─────────────────────────────────────────────────────┘
```

## Project Structure

```
├── backend/
│   ├── api_server.py     # Flask API server
│   ├── uploads/          # Temporary .dem file storage
│   ├── start.sh          # Startup script
│   └── README.md         # API documentation
├── frontend/
│   ├── index.html        # Main page
│   ├── css/style.css     # Dark theme styles
│   └── js/
│       ├── app.js        # Main controller (API integration)
│       ├── config.js     # LLM config persistence
│       ├── upload.js     # File upload with drag-and-drop
│       └── results.js    # Results display (100-point scoring)
├── cs2_replay_analyzer/  # Demo parser (Agent A's code)
│   ├── parser.py         # Main parser (wraps demoparser2)
│   ├── models.py         # Data models
│   └── extractors/       # Tick, event, economy extractors
├── tests/                # Unit tests
├── requirements.txt      # Python dependencies
└── pyproject.toml        # Package config
```

## Features

### Frontend
- Dark gaming-themed UI with drag-and-drop file upload
- Real-time analysis progress with loading states
- 0-100 point scoring system with color-coded indicators
- Match overview card (K/D, headshot %, ADR)
- Collapsible coaching sections per skill area
- Toast notifications for success/error feedback
- LLM configuration panel (optional)
- Graceful fallback to mock data when backend is offline

### Backend
- File upload with .dem validation
- Demo parsing via Agent A's `cs2_replay_analyzer`
- Deterministic coaching engine (works without LLM)
- Optional LLM-powered analysis for richer feedback
- Per-player stats extraction (kills, deaths, headshots, K/D, ADR)

### Analysis Dimensions
- **Aim** – Crosshair placement, headshot accuracy, spray control
- **Counter-Strafe** – Movement mechanics, first-bullet accuracy
- **Positioning** – Angle holding, peeking discipline, cover usage
- **Utility** – Grenade usage, lineup knowledge, coordination

## Testing

```bash
# Run unit tests
pytest tests/ -v

# Test with curl
curl -F "file=@match.dem" http://localhost:5000/api/upload
curl -X POST http://localhost:5000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{"file_id": "<from-upload>"}'
```

## CLI Usage (Demo Parser)

```bash
# Full parse
python -m cs2_replay_analyzer match.dem

# Summary only
python -m cs2_replay_analyzer match.dem --summary

# Filter by player
python -m cs2_replay_analyzer match.dem --players 76561198012345678
```

## Dependencies

- `demoparser2>=0.40.0` – CS2 demo file parser
- `pandas>=2.0.0` – Data processing
- `flask>=3.0.0` – Backend API server
- `httpx>=0.25.0` – HTTP client (for optional LLM integration)
