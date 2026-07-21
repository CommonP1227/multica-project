"""
CS2 AI Coach - FastAPI Backend

Endpoints:
  POST /api/upload  - Upload .dem file, return parsed data summary
  POST /api/analyze - Run LLM analysis on parsed data
  POST /api/config  - Save user API configuration (in-memory for demo)

Run with:
    python backend/main.py
    # or
    uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

import json
import logging
import tempfile
import shutil
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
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
    allow_origins=["*"],  # In production, restrict to frontend domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory storage for demo session (demo-stage, no database)
_current_demo: Optional[ParsedDemoData] = None
_llm_config: Optional[LLMConfig] = None


# ── Request/Response Models ────────────────────────────────────────

class ConfigRequest(BaseModel):
    """User API configuration."""
    api_key: str
    base_url: str = "https://api.openai.com/v1"
    model_id: str = "gpt-4o-mini"


class ConfigResponse(BaseModel):
    """Config save confirmation."""
    success: bool
    message: str


class UploadResponse(BaseModel):
    """Upload result with parsed data summary."""
    success: bool
    message: str
    summary: Optional[dict] = None
    player_name: Optional[str] = None
    map_name: Optional[str] = None


class AnalyzeRequest(BaseModel):
    """Analysis request with optional player focus."""
    player_name: Optional[str] = None


class AnalyzeResponse(BaseModel):
    """Analysis result."""
    success: bool
    message: str
    report: Optional[dict] = None


# ── Endpoints ──────────────────────────────────────────────────────

@app.post("/api/config", response_model=ConfigResponse)
async def save_config(req: ConfigRequest):
    """Save user's LLM API configuration.

    Stores in memory for the current session (demo-stage).
    """
    global _llm_config

    if not req.api_key:
        raise HTTPException(status_code=400, detail="API key is required")

    _llm_config = LLMConfig(
        api_key=req.api_key,
        base_url=req.base_url,
        model_id=req.model_id,
    )

    logger.info("Config saved: model=%s, base_url=%s", req.model_id, req.base_url)

    return ConfigResponse(
        success=True,
        message=f"Configuration saved. Model: {req.model_id}",
    )


@app.post("/api/upload", response_model=UploadResponse)
async def upload_demo(file: UploadFile = File(...)):
    """Upload a .dem file and parse it.

    Returns a summary of the parsed data including match info,
    player stats, and data point counts.
    """
    global _current_demo

    # Validate file extension
    if not file.filename or not file.filename.endswith(".dem"):
        raise HTTPException(status_code=400, detail="Only .dem files are accepted")

    # Save uploaded file to temp location
    tmp_dir = Path(tempfile.mkdtemp())
    tmp_file = tmp_dir / file.filename

    try:
        with open(tmp_file, "wb") as f:
            content = await file.read()
            f.write(content)

        logger.info("Uploaded file: %s (%d bytes)", file.filename, len(content))

        # Parse the demo
        _current_demo = parse_demo(tmp_file, tick_interval=64)

        summary = {
            "map": _current_demo.map_name,
            "tick_rate": _current_demo.tick_rate,
            "total_ticks": _current_demo.total_ticks,
            "player_name": _current_demo.player_name,
            "kills": len(_current_demo.kills),
            "view_angle_samples": len(_current_demo.view_angles),
            "velocity_samples": len(_current_demo.velocities),
            "economy_snapshots": len(_current_demo.economy),
            "grenades": len(_current_demo.grenades),
        }

        if _current_demo.player_stats:
            stats = _current_demo.player_stats
            summary["player_stats"] = {
                "total_kills": stats.total_kills,
                "total_deaths": stats.total_deaths,
                "kd_ratio": round(stats.kd_ratio, 2),
                "headshot_rate": round(stats.headshot_rate, 3),
            }

        logger.info(
            "Demo parsed: map=%s, player=%s, kills=%d",
            _current_demo.map_name,
            _current_demo.player_name,
            len(_current_demo.kills),
        )

        return UploadResponse(
            success=True,
            message=f"Demo parsed successfully. Map: {_current_demo.map_name}",
            summary=summary,
            player_name=_current_demo.player_name,
            map_name=_current_demo.map_name,
        )

    except FileNotFoundError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Failed to parse demo")
        raise HTTPException(status_code=500, detail=f"Failed to parse demo: {str(e)}")
    finally:
        # Cleanup temp files
        shutil.rmtree(tmp_dir, ignore_errors=True)


@app.post("/api/analyze", response_model=AnalyzeResponse)
async def analyze_demo(req: AnalyzeRequest = AnalyzeRequest()):
    """Run LLM analysis on the previously uploaded demo.

    Requires:
    1. A demo has been uploaded via /api/upload
    2. API config has been set via /api/config

    Returns a structured coaching report with aim analysis,
    counter-strafe analysis, and overall assessment.
    """
    global _current_demo

    if _current_demo is None:
        raise HTTPException(
            status_code=400,
            detail="No demo uploaded. Please upload a .dem file first.",
        )

    if _llm_config is None:
        raise HTTPException(
            status_code=400,
            detail="No API config set. Please configure your LLM API key first.",
        )

    # Re-parse with specific player if requested
    data = _current_demo
    if req.player_name and req.player_name != _current_demo.player_name:
        # Would need to re-parse with different player focus
        # For demo stage, we use the already-parsed data
        logger.info("Player focus request: %s (using cached data)", req.player_name)

    try:
        logger.info("Starting LLM analysis for player=%s", data.player_name)
        report = await run_full_analysis(_llm_config, data)

        logger.info("Analysis complete. Overall score: %s", report.overall.overall_score if report.overall else "N/A")

        return AnalyzeResponse(
            success=True,
            message="Analysis complete",
            report=report.to_dict(),
        )

    except Exception as e:
        logger.exception("LLM analysis failed")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "ok",
        "demo_loaded": _current_demo is not None,
        "config_set": _llm_config is not None,
    }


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
