"""
CS2 AI Coach - FastAPI Backend

Endpoints:
  GET  /              - Serve frontend
  POST /api/upload    - Upload .dem file, return file_id
  POST /api/analyze   - Run LLM analysis on uploaded demo
  POST /api/config    - Save user API configuration
  GET  /api/config    - Load user API configuration
  GET  /api/health    - Health check

Run with:
    python -m backend.main
    # or
    uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

import json
import logging
import tempfile
import shutil
import uuid
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

from .demo_parser import parse_demo, ParsedDemoData
from .llm_analyzer import LLMConfig, run_full_analysis, CoachReport

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="CS2 AI Coach",
    description="AI-powered CS2 demo analysis and coaching",
    version="0.1.0",
)

# CORS - allow frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory storage for demo sessions
# file_id -> ParsedDemoData
_demo_storage: dict[str, ParsedDemoData] = {}
# Temp directories for uploaded files (keep during session)
_temp_dirs: dict[str, Path] = {}

# User's LLM config (in-memory for demo)
_llm_config: Optional[LLMConfig] = None


# ── Request/Response Models ────────────────────────────────────────

class ConfigRequest(BaseModel):
    """User API configuration."""
    apiKey: str = ""
    baseUrl: str = "https://api.openai.com/v1"
    modelId: str = "gpt-4o-mini"


class ConfigResponse(BaseModel):
    """Config response."""
    apiKey: str = ""
    baseUrl: str = "https://api.openai.com/v1"
    modelId: str = "gpt-4o-mini"


class UploadResponse(BaseModel):
    """Upload result with file_id."""
    file_id: str
    filename: str


class AnalyzeRequest(BaseModel):
    """Analysis request."""
    file_id: str
    config: Optional[ConfigRequest] = None


class AnalyzeResponse(BaseModel):
    """Analysis result - matches frontend expected format."""
    player_name: str
    match_info: dict
    match_stats: dict
    overall: dict
    aim: dict
    counterStrafe: dict
    positioning: dict
    utility: dict
    tips: list[str]


# ── Endpoints ──────────────────────────────────────────────────────

@app.post("/api/config")
async def save_config(req: ConfigRequest):
    """Save user's LLM API configuration."""
    global _llm_config

    if not req.apiKey:
        raise HTTPException(status_code=400, detail="API key is required")

    _llm_config = LLMConfig(
        api_key=req.apiKey,
        base_url=req.baseUrl,
        model_id=req.modelId,
    )

    logger.info("Config saved: model=%s, base_url=%s", req.modelId, req.baseUrl)

    return {"success": True, "message": f"Configuration saved. Model: {req.modelId}"}


@app.get("/api/config", response_model=ConfigResponse)
async def load_config():
    """Load user's LLM API configuration."""
    if _llm_config:
        return ConfigResponse(
            apiKey="***" if _llm_config.api_key else "",
            baseUrl=_llm_config.base_url,
            modelId=_llm_config.model_id,
        )
    return ConfigResponse()


@app.post("/api/upload", response_model=UploadResponse)
async def upload_demo(file: UploadFile = File(...)):
    """Upload a .dem file and parse it.

    Returns a file_id that can be used to trigger analysis.
    """
    # Validate file extension
    if not file.filename or not file.filename.endswith(".dem"):
        raise HTTPException(status_code=400, detail="Only .dem files are accepted")

    # Generate unique file_id
    file_id = str(uuid.uuid4())[:8]

    # Save uploaded file to temp location
    tmp_dir = Path(tempfile.mkdtemp())
    tmp_file = tmp_dir / file.filename

    try:
        with open(tmp_file, "wb") as f:
            content = await file.read()
            f.write(content)

        logger.info("Uploaded file: %s (%d bytes), file_id=%s", file.filename, len(content), file_id)

        # Parse the demo
        parsed = parse_demo(tmp_file, tick_interval=64)

        # Store parsed data and temp dir
        _demo_storage[file_id] = parsed
        _temp_dirs[file_id] = tmp_dir

        return UploadResponse(file_id=file_id, filename=file.filename)

    except FileNotFoundError as e:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        logger.exception("Failed to parse demo")
        raise HTTPException(status_code=500, detail=f"Failed to parse demo: {str(e)}")


@app.post("/api/analyze", response_model=AnalyzeResponse)
async def analyze_demo(req: AnalyzeRequest):
    """Run LLM analysis on a previously uploaded demo.

    Returns structured coaching data matching the frontend format.
    """
    # Get parsed demo data
    parsed = _demo_storage.get(req.file_id)
    if parsed is None:
        raise HTTPException(
            status_code=400,
            detail="Invalid file_id. Please upload a .dem file first.",
        )

    # Use provided config or saved config
    config = _llm_config
    if req.config and req.config.apiKey:
        config = LLMConfig(
            api_key=req.config.apiKey,
            base_url=req.config.baseUrl,
            model_id=req.config.modelId,
        )

    if config is None:
        raise HTTPException(
            status_code=400,
            detail="No API config set. Please configure your LLM API key first.",
        )

    try:
        logger.info("Starting LLM analysis for player=%s, file_id=%s", parsed.player_name, req.file_id)
        report = await run_full_analysis(config, parsed)

        logger.info("Analysis complete. Overall score: %s",
                    report.overall.overall_score if report.overall else "N/A")

        # Convert to frontend-expected format
        stats = parsed.player_stats
        return AnalyzeResponse(
            player_name=report.player_name,
            match_info={
                "map": report.map_name,
                "tick_rate": parsed.tick_rate,
                "total_ticks": parsed.total_ticks,
            },
            match_stats={
                "kills": report.total_kills,
                "deaths": report.total_deaths,
                "assists": 0,  # Not tracked in demo parser
                "kd_ratio": round(report.kd_ratio, 2),
                "headshot_pct": round(report.headshot_rate * 100, 1),
                "adr": 0.0,  # Not tracked in demo parser
            },
            overall={
                "score": report.overall.overall_score if report.overall else 0,
                "description": report.overall.summary if report.overall else "",
            },
            aim={
                "score": report.aim.score if report.aim else 0,
                "description": report.aim.summary if report.aim else "",
            },
            counterStrafe={
                "score": report.counter_strafe.score if report.counter_strafe else 0,
                "description": report.counter_strafe.summary if report.counter_strafe else "",
            },
            positioning={
                "score": 0,
                "description": "Positioning analysis not available in demo stage.",
            },
            utility={
                "score": 0,
                "description": "Utility analysis not available in demo stage.",
            },
            tips=report.overall.practice_routine if report.overall and report.overall.practice_routine else [
                "Practice aim training for 15 minutes daily",
                "Focus on counter-strafing before every shot",
                "Record and review your demos regularly",
            ],
        )

    except Exception as e:
        logger.exception("LLM analysis failed")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "ok",
        "demos_loaded": len(_demo_storage),
        "config_set": _llm_config is not None,
    }


# ── Static File Serving ───────────────────────────────────────────

# Get the frontend directory path
frontend_dir = Path(__file__).parent.parent / "frontend"

# Serve static files (CSS, JS)
app.mount("/css", StaticFiles(directory=str(frontend_dir / "css")), name="css")
app.mount("/js", StaticFiles(directory=str(frontend_dir / "js")), name="js")


@app.get("/")
async def serve_frontend():
    """Serve the frontend index.html."""
    return FileResponse(str(frontend_dir / "index.html"))


# ── Entry Point ────────────────────────────────────────────────────

def main():
    """Run the FastAPI server."""
    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )


if __name__ == "__main__":
    main()
