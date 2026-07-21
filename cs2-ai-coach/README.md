# CS2 AI Coach

AI-powered CS2 demo analysis and coaching tool. Upload your `.dem` files and get detailed feedback on your gameplay.

## Features

- **Demo Parsing**: Parse CS2 `.dem` files to extract player data
- **AI Analysis**: Get coaching feedback on aim, counter-strafing, positioning, and utility usage
- **Web Interface**: User-friendly frontend for uploading and viewing results
- **LLM Integration**: Uses OpenAI-compatible APIs for intelligent analysis

## Project Structure

```
cs2-ai-coach/
├── backend/
│   ├── main.py           # FastAPI main server
│   ├── demo_parser.py    # Demo parsing wrapper
│   ├── llm_analyzer.py   # LLM analysis module
│   └── prompts.py        # LLM prompt templates
├── frontend/
│   ├── index.html        # Main page
│   ├── css/style.css     # Styles
│   └── js/
│       ├── app.js        # Main controller
│       ├── config.js     # Config management
│       ├── upload.js     # Upload component
│       └── results.js    # Results display
├── cs2_replay_analyzer/  # Demo parsing library
├── requirements.txt      # Python dependencies
├── start.sh              # Linux/macOS start script
├── start.bat             # Windows start script
└── README.md
```

## Quick Start

### Prerequisites

- Python 3.9+
- An OpenAI-compatible API key (for LLM analysis)

### Linux / macOS

```bash
cd cs2-ai-coach
chmod +x start.sh
./start.sh
```

### Windows

```cmd
cd cs2-ai-coach
start.bat
```

### Manual Start

```bash
cd cs2-ai-coach

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # Linux/macOS
# or: venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Start server
python -m backend.main
```

## Usage

1. Open http://localhost:8000 in your browser
2. Enter your LLM API configuration (API key, base URL, model ID)
3. Upload a `.dem` file
4. Click "Analyze" to get AI-powered coaching feedback

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Serve frontend |
| POST | `/api/upload` | Upload .dem file |
| POST | `/api/analyze` | Run analysis |
| POST | `/api/config` | Save config |
| GET | `/api/config` | Load config |
| GET | `/api/health` | Health check |

## Configuration

The LLM configuration is stored in-memory for the demo stage. Supported settings:

- **API Key**: Your OpenAI-compatible API key
- **Base URL**: API endpoint (default: `https://api.openai.com/v1`)
- **Model ID**: Model to use (default: `gpt-4o-mini`)

## Limitations (Demo Stage)

- In-memory storage (no database)
- Single-player analysis per upload
- Positioning and utility analysis not fully implemented
- No persistent session storage

## Development

```bash
# Run with auto-reload
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000

# View API docs
open http://localhost:8000/docs
```

## License

This project is for demonstration purposes.
