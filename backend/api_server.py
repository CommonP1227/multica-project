"""
CS2 AI Coach Backend API

Flask-based API server that bridges the frontend with Agent A's CS2 demo parser.
Provides endpoints for file upload, demo analysis, and configuration management.

Endpoints:
    POST /api/upload   - Upload a .dem file, returns upload metadata
    POST /api/analyze  - Analyze an uploaded demo, returns coaching feedback
    POST /api/config   - Save LLM configuration
    GET  /api/config   - Load saved LLM configuration
"""

from __future__ import annotations

import json
import logging
import os
import sys
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from flask import Flask, jsonify, request, send_from_directory

# Ensure project root is on the Python path so cs2_replay_analyzer is importable
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

# Agent A's parser
from cs2_replay_analyzer.parser import CS2DemoParser
from cs2_replay_analyzer.models import DemoAnalysisResult, KillEvent

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------
app = Flask(__name__, static_folder="../frontend", static_url_path="")

UPLOAD_DIR = Path(__file__).parent / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

# In-memory store for uploaded file metadata (demo-only; not production)
_uploads: dict[str, dict] = {}

# LLM configuration store (persisted to a JSON file for demo continuity)
CONFIG_PATH = Path(__file__).parent / "llm_config.json"


# ---------------------------------------------------------------------------
# Stat helpers – deterministic analysis from parsed demo data
# ---------------------------------------------------------------------------

def _safe_div(a: float, b: float, default: float = 0.0) -> float:
    return a / b if b else default


@dataclass
class PlayerStats:
    """Aggregated per-player statistics derived from demo data."""
    steamid: int = 0
    name: str = ""
    team: str = ""
    kills: int = 0
    deaths: int = 0
    assists: int = 0
    headshot_kills: int = 0
    wallbang_kills: int = 0
    no_scope_kills: int = 0
    through_smoke_kills: int = 0
    # Derived
    kd_ratio: float = 0.0
    headshot_pct: float = 0.0
    adr: float = 0.0  # Approximated from kill data


def _extract_player_stats(result: DemoAnalysisResult) -> dict[int, PlayerStats]:
    """Build per-player stats from the parsed result."""
    stats: dict[int, PlayerStats] = {}

    # Initialise from tick data (names, teams)
    seen: set[int] = set()
    for tick in result.player_ticks:
        if tick.steamid not in seen:
            seen.add(tick.steamid)
            s = PlayerStats(steamid=tick.steamid, name=tick.player_name, team=tick.team)
            stats[tick.steamid] = s

    # Count kills / deaths
    for kill in result.kills:
        # Attacker
        att = stats.setdefault(kill.attacker_steamid, PlayerStats(steamid=kill.attacker_steamid, name=kill.attacker_name))
        att.kills += 1
        if kill.headshot:
            att.headshot_kills += 1
        if kill.penetrated:
            att.wallbang_kills += 1
        if kill.no_scope:
            att.no_scope_kills += 1
        if kill.through_smoke:
            att.through_smoke_kills += 1

        # Victim
        vic = stats.setdefault(kill.victim_steamid, PlayerStats(steamid=kill.victim_steamid, name=kill.victim_name))
        vic.deaths += 1

        # Assister (if recorded)
        if kill.assister_steamid:
            ast = stats.setdefault(kill.assister_steamid, PlayerStats(steamid=kill.assister_steamid))
            ast.assists += 1

    # Compute derived fields
    for s in stats.values():
        s.kd_ratio = round(_safe_div(s.kills, s.deaths), 2)
        s.headshot_pct = round(_safe_div(s.headshot_kills, s.kills) * 100, 1)
        # Rough ADR approximation: 100 damage per kill (ignoring chip damage)
        # In a real system we'd track damage events; for the demo this is sufficient
        s.adr = round(_safe_div(s.kills * 100, max(s.deaths, 1)), 1)

    return stats


def _pick_target_player(stats: dict[int, PlayerStats], steamid: Optional[int] = None) -> PlayerStats:
    """Select the player to coach.  Prefer the requested steamid, otherwise the
    player with the most kills."""
    if steamid and steamid in stats:
        return stats[steamid]
    # Fall back to highest fragger
    return max(stats.values(), key=lambda s: s.kills) if stats else PlayerStats()


# ---------------------------------------------------------------------------
# Deterministic coaching engine – produces structured feedback from stats
# ---------------------------------------------------------------------------

def _clamp(v: float, lo: float = 0, hi: float = 100) -> float:
    return max(lo, min(hi, v))


def _generate_coaching(result: DemoAnalysisResult, player: PlayerStats, stats: dict[int, PlayerStats]) -> dict:
    """Generate structured coaching feedback from parsed demo data.

    This deterministic engine computes scores on a 0-100 scale and produces
    actionable coaching advice.  When an LLM is configured, the frontend can
    optionally re-analyse for richer prose; this function always works offline.
    """
    match = result.match_info
    total_rounds = max(1, player.kills + player.deaths)  # rough proxy

    # ---- Aim score (0-100) ----
    #   headshot_pct is the primary signal; K/D ratio is secondary.
    hs = player.headshot_pct
    aim_score = int(_clamp(hs * 0.7 + min(player.kd_ratio * 10, 30)))

    if aim_score >= 80:
        aim_desc = (
            f"Excellent aim! {player.headshot_pct}% headshot rate with a {player.kd_ratio} K/D ratio. "
            "Your crosshair placement and flick accuracy are well above average.\n\n"
            "Recommendation: Maintain your warm-up routine. Consider practicing tracking drills "
            "to further improve consistency."
        )
    elif aim_score >= 60:
        aim_desc = (
            f"Solid aim foundation. {player.headshot_pct}% headshot rate with a {player.kd_ratio} K/D ratio. "
            "There's room for improvement in first-bullet accuracy.\n\n"
            "Recommendation: Spend 15 minutes daily on aim training maps (e.g., Aim Botz). "
            "Focus on micro-adjustments and crosshair placement at head level."
        )
    elif aim_score >= 40:
        aim_desc = (
            f"Aim needs work. {player.headshot_pct}% headshot rate with a {player.kd_ratio} K/D ratio. "
            "Crosshair placement is often below head level.\n\n"
            "Recommendation: Practice counter-strafe + tap shooting. Use workshop maps like "
            "Aim Botz and training_aim_csgo2 to build muscle memory."
        )
    else:
        aim_desc = (
            f"Aim is a critical area for improvement. {player.headshot_pct}% headshot rate "
            f"with a {player.kd_ratio} K/D ratio.\n\n"
            "Recommendation: Start with basic crosshair placement drills. Keep your crosshair "
            "at head level and pre-aim common angles. Practice 20 minutes daily."
        )

    # ---- Counter-Strafe score ----
    #   We approximate counter-strafe quality from the ratio of clean kills
    #   (no wallbang, no smoke) which indicates proper peeking mechanics.
    clean_kills = player.kills - player.wallbang_kills - player.through_smoke_kills
    cs_quality = _safe_div(clean_kills, player.kills) * 100
    cs_score = int(_clamp(cs_quality * 0.6 + aim_score * 0.2 + 10))

    if cs_score >= 80:
        cs_desc = (
            "Your movement mechanics are excellent. You consistently stop before shooting, "
            "which maximises first-bullet accuracy.\n\n"
            "Recommendation: Keep practising in deathmatch to maintain this skill level."
        )
    elif cs_score >= 60:
        cs_desc = (
            "Good counter-strafing habits. Most shots are taken from a stationary position, "
            "but there's occasional movement inaccuracy.\n\n"
            "Recommendation: In deathmatch, consciously tap the opposite movement key before "
            "every shot. This will reinforce the muscle memory."
        )
    elif cs_score >= 40:
        cs_desc = (
            "Counter-strafing is inconsistent. Many shots are fired while still moving, "
            "leading to accuracy penalties.\n\n"
            "Recommendation: Practice the A-D-A-D counter-strafe rhythm. Use the command "
            "'cl_showpos 1' to verify you're at velocity 0 before shooting."
        )
    else:
        cs_desc = (
            "Counter-strafing needs significant improvement. Shooting while moving severely "
            "reduces accuracy.\n\n"
            "Recommendation: Start with slow, deliberate practice. Press the opposite movement "
            "key, wait for velocity to reach 0, then shoot. Gradually increase speed."
        )

    # ---- Positioning / Game Sense score ----
    #   We use death count relative to kills and through-smoke deaths as signals.
    death_ratio = _safe_div(player.deaths, player.kills + player.deaths) * 100
    pos_score = int(_clamp(100 - death_ratio * 1.2 + player.wallbang_kills * 3))

    if pos_score >= 80:
        pos_desc = (
            "Excellent positioning. You consistently take favourable engagements and "
            "use cover effectively.\n\n"
            "Recommendation: Study professional demos to learn advanced positioning "
            "techniques for your main maps."
        )
    elif pos_score >= 60:
        pos_desc = (
            "Good understanding of common angles and positions. Occasional over-peeking "
            "leads to avoidable deaths.\n\n"
            "Recommendation: Practice jiggle-peeking to gather information without "
            "committing. Use utility to create safe space."
        )
    elif pos_score >= 40:
        pos_desc = (
            "Positioning needs improvement. Frequent deaths suggest exposure to multiple "
            "angles simultaneously.\n\n"
            "Recommendation: Focus on isolating 1v1 fights. Use cover to limit the "
            "number of enemies you're exposed to at once."
        )
    else:
        pos_desc = (
            "Positioning is a critical weakness. Deaths often come from being caught "
            "in the open or over-peeking.\n\n"
            "Recommendation: Play more conservatively. Stick to cover, use utility "
            "before peeking, and always have an escape route planned."
        )

    # ---- Utility / Grenade score ----
    nades = len(result.grenades)
    nade_per_round = _safe_div(nades, total_rounds)
    util_score = int(_clamp(nade_per_round * 80 + player.kills * 0.5))

    if util_score >= 80:
        util_desc = (
            f"Excellent utility usage! {nades} grenades thrown across the match. "
            "You're making good use of smokes, flashes, and molotovs.\n\n"
            "Recommendation: Learn advanced lineups for your main maps to gain "
            "even more value from each grenade."
        )
    elif util_score >= 60:
        util_desc = (
            f"Good utility usage. {nades} grenades thrown. You're using grenades "
            "effectively but there's room for more coordinated usage.\n\n"
            "Recommendation: Learn 2-3 smoke lineups per map site. Practice "
            "pop-flash techniques for entry fragging."
        )
    elif util_score >= 40:
        util_desc = (
            f"Utility usage is below average. {nades} grenades thrown. You may be "
            "dying with unused grenades.\n\n"
            "Recommendation: Make it a habit to use all grenades before dying. "
            "Learn basic smoke and flash lineups for common sites."
        )
    else:
        util_desc = (
            f"Minimal utility usage detected. {nades} grenades thrown. Grenades are "
            "a powerful tool that's being underutilised.\n\n"
            "Recommendation: Start by learning one smoke and one flash per site "
            "on your main map. Use them every round to build the habit."
        )

    # ---- Overall score (weighted average) ----
    overall = int(aim_score * 0.35 + cs_score * 0.25 + pos_score * 0.25 + util_score * 0.15)

    if overall >= 80:
        overall_desc = (
            f"Excellent performance on {match.map_name}! You demonstrated strong fundamentals "
            f"across aim, movement, and positioning. {player.kills} kills with a {player.kd_ratio} K/D "
            f"and {player.headshot_pct}% headshot rate.\n\n"
            "Focus on refining your already strong skills and learning advanced techniques "
            "to reach the next level."
        )
    elif overall >= 60:
        overall_desc = (
            f"Solid performance on {match.map_name}. {player.kills} kills with a {player.kd_ratio} K/D "
            f"and {player.headshot_pct}% headshot rate. You have a good foundation to build on.\n\n"
            "Focus on your weakest areas (see individual sections above) for the "
            "most impactful improvement."
        )
    elif overall >= 40:
        overall_desc = (
            f"Average performance on {match.map_name}. {player.kills} kills with a {player.kd_ratio} K/D "
            f"and {player.headshot_pct}% headshot rate. Several areas need attention.\n\n"
            "Prioritise aim training and counter-strafe practice for the fastest improvement."
        )
    else:
        overall_desc = (
            f"Below average performance on {match.map_name}. {player.kills} kills with a {player.kd_ratio} K/D "
            f"and {player.headshot_pct}% headshot rate.\n\n"
            "Don't be discouraged! Focus on the basics: crosshair placement, "
            "counter-strafing, and positioning. Consistent practice will yield results."
        )

    # ---- Tips ----
    tips = []
    if aim_score < 70:
        tips.append("Practice aim training for 15 minutes daily on workshop maps")
    if cs_score < 70:
        tips.append("Focus on counter-strafing before every shot in deathmatch")
    if util_score < 70:
        tips.append("Learn at least 3 smoke lineups for your most played maps")
    if pos_score < 70:
        tips.append("Record and review your demos to identify positioning mistakes")
    tips.append("Communicate utility usage with teammates for coordinated executes")
    if player.headshot_pct < 50:
        tips.append("Practice crosshair placement at head level on pre-fire maps")

    return {
        "player_name": player.name,
        "match_info": {
            "map": match.map_name,
            "tick_rate": match.tick_rate,
            "total_ticks": match.playback_ticks,
        },
        "match_stats": {
            "kills": player.kills,
            "deaths": player.deaths,
            "assists": player.assists,
            "kd_ratio": player.kd_ratio,
            "headshot_pct": player.headshot_pct,
            "adr": player.adr,
        },
        "overall": {
            "score": overall,
            "description": overall_desc,
        },
        "aim": {
            "score": aim_score,
            "description": aim_desc,
        },
        "counterStrafe": {
            "score": cs_score,
            "description": cs_desc,
        },
        "positioning": {
            "score": pos_score,
            "description": pos_desc,
        },
        "utility": {
            "score": util_score,
            "description": util_desc,
        },
        "tips": tips,
    }


# ---------------------------------------------------------------------------
# Optional: LLM-powered analysis (when user provides API key)
# ---------------------------------------------------------------------------

def _try_llm_analysis(result: DemoAnalysisResult, player: PlayerStats, config: dict) -> Optional[dict]:
    """Attempt LLM-based analysis. Returns None if not configured or on failure."""
    try:
        import httpx
    except ImportError:
        logger.info("httpx not installed; skipping LLM analysis")
        return None

    api_key = config.get("apiKey", "")
    base_url = config.get("baseUrl", "")
    model_id = config.get("modelId", "")

    if not all([api_key, base_url, model_id]):
        return None

    # Build a summary prompt from the parsed data
    match = result.match_info
    summary = result.summary()

    system_prompt = (
        "You are a professional CS2 coach. Analyze the following match data and provide "
        "coaching feedback. Respond in JSON format with these keys: "
        "overall (object with score 0-100 and description), "
        "aim (object with score 0-100 and description), "
        "counterStrafe (object with score 0-100 and description), "
        "positioning (object with score 0-100 and description), "
        "utility (object with score 0-100 and description), "
        "tips (array of strings). "
        "All scores should be 0-100 integers. Descriptions should be coaching-style feedback "
        "with specific, actionable recommendations. Respond in the same language as the user."
    )

    user_prompt = (
        f"Match: {match.map_name}, {summary['total_ticks']} ticks, {summary['tick_rate']} tick rate\n"
        f"Player: {player.name} (Steam ID: {player.steamid})\n"
        f"Kills: {player.kills}, Deaths: {player.deaths}, Assists: {player.assists}\n"
        f"K/D: {player.kd_ratio}, Headshot%: {player.headshot_pct}%\n"
        f"Wallbang kills: {player.wallbang_kills}, Smoke kills: {player.through_smoke_kills}\n"
        f"Grenades thrown: {len(result.grenades)}\n"
        f"Total players in match: {len(_extract_player_stats(result))}"
    )

    # Ensure base_url doesn't end with /v1 or /chat/completions
    clean_url = base_url.rstrip("/")
    if clean_url.endswith("/v1"):
        clean_url = clean_url[:-3]
    endpoint = f"{clean_url}/v1/chat/completions"

    try:
        with httpx.Client(timeout=60) as client:
            resp = client.post(
                endpoint,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": model_id,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "temperature": 0.7,
                    "response_format": {"type": "json_object"},
                },
            )
            resp.raise_for_status()
            data = resp.json()
            content = data["choices"][0]["message"]["content"]
            parsed = json.loads(content)

            # Validate basic structure
            for key in ("overall", "aim", "counterStrafe", "positioning", "utility", "tips"):
                if key not in parsed:
                    logger.warning("LLM response missing key: %s", key)
                    return None

            # Inject match stats if LLM didn't include them
            parsed.setdefault("match_stats", {
                "kills": player.kills,
                "deaths": player.deaths,
                "assists": player.assists,
                "kd_ratio": player.kd_ratio,
                "headshot_pct": player.headshot_pct,
                "adr": player.adr,
            })
            parsed.setdefault("player_name", player.name)
            parsed.setdefault("match_info", {
                "map": match.map_name,
                "tick_rate": match.tick_rate,
                "total_ticks": match.playback_ticks,
            })

            logger.info("LLM analysis completed successfully")
            return parsed
    except Exception as e:
        logger.warning("LLM analysis failed: %s", e)
        return None


# ---------------------------------------------------------------------------
# API Routes
# ---------------------------------------------------------------------------

@app.route("/")
def serve_index():
    """Serve the frontend index.html."""
    return send_from_directory(app.static_folder, "index.html")


@app.route("/<path:path>")
def serve_static(path):
    """Serve static frontend files."""
    return send_from_directory(app.static_folder, path)


@app.route("/api/upload", methods=["POST"])
def api_upload():
    """Upload a .dem file.

    Expects multipart/form-data with a 'file' field.
    Returns upload metadata including a file_id for subsequent analysis.
    """
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files["file"]
    if not file.filename:
        return jsonify({"error": "No file selected"}), 400

    if not file.filename.lower().endswith(".dem"):
        return jsonify({"error": "Invalid file format. Only .dem files are accepted."}), 400

    # Generate unique file ID and save
    file_id = str(uuid.uuid4())[:8]
    save_path = UPLOAD_DIR / f"{file_id}.dem"

    try:
        file.save(str(save_path))
    except Exception as e:
        logger.error("Failed to save uploaded file: %s", e)
        return jsonify({"error": "Failed to save file"}), 500

    file_size = save_path.stat().st_size
    _uploads[file_id] = {
        "file_id": file_id,
        "filename": file.filename,
        "path": str(save_path),
        "size": file_size,
    }

    logger.info("Uploaded: %s (%s, %d bytes)", file.filename, file_id, file_size)

    return jsonify({
        "file_id": file_id,
        "filename": file.filename,
        "size": file_size,
        "message": "File uploaded successfully",
    })


@app.route("/api/analyze", methods=["POST"])
def api_analyze():
    """Analyze an uploaded demo file.

    Request JSON:
        file_id: str     - ID from /api/upload
        config: object   - LLM configuration (apiKey, baseUrl, modelId)
        player_steamid: int (optional) - Steam ID of player to analyse

    Returns structured coaching feedback.
    """
    data = request.get_json(silent=True) or {}
    file_id = data.get("file_id")
    config = data.get("config", {})
    player_steamid = data.get("player_steamid")

    if not file_id:
        return jsonify({"error": "file_id is required"}), 400

    upload = _uploads.get(file_id)
    if not upload:
        return jsonify({"error": "File not found. Please upload again."}), 404

    demo_path = Path(upload["path"])
    if not demo_path.exists():
        return jsonify({"error": "Demo file no longer exists on server"}), 404

    # Parse the demo using Agent A's parser
    logger.info("Parsing demo: %s", upload["filename"])
    try:
        parser = CS2DemoParser(demo_path)
        # Use tick_interval to keep data volume manageable for the demo
        result = parser.parse(tick_interval=64)
    except Exception as e:
        logger.error("Failed to parse demo: %s", e)
        return jsonify({"error": f"Failed to parse demo file: {str(e)}"}), 500

    logger.info("Parsed: %s", result.summary())

    # Extract player stats
    stats = _extract_player_stats(result)
    if not stats:
        return jsonify({"error": "No player data found in demo"}), 400

    target = _pick_target_player(stats, player_steamid)
    logger.info("Analysing player: %s (%d)", target.name, target.steamid)

    # Try LLM analysis first; fall back to deterministic
    coaching = _try_llm_analysis(result, target, config)
    if coaching is None:
        logger.info("Using deterministic coaching engine")
        coaching = _generate_coaching(result, target, stats)

    return jsonify(coaching)


@app.route("/api/config", methods=["GET"])
def api_get_config():
    """Load saved LLM configuration."""
    if CONFIG_PATH.exists():
        try:
            return jsonify(json.loads(CONFIG_PATH.read_text()))
        except Exception:
            pass
    return jsonify({"apiKey": "", "baseUrl": "https://api.openai.com/v1", "modelId": "gpt-4"})


@app.route("/api/config", methods=["POST"])
def api_save_config():
    """Save LLM configuration.

    Request JSON: { apiKey, baseUrl, modelId }
    """
    data = request.get_json(silent=True) or {}
    config = {
        "apiKey": data.get("apiKey", ""),
        "baseUrl": data.get("baseUrl", ""),
        "modelId": data.get("modelId", ""),
    }
    CONFIG_PATH.write_text(json.dumps(config, indent=2))
    logger.info("Configuration saved")
    return jsonify({"message": "Configuration saved successfully"})


# ---------------------------------------------------------------------------
# Error handlers
# ---------------------------------------------------------------------------

@app.errorhandler(413)
def too_large(e):
    return jsonify({"error": "File too large. Maximum size is 500MB."}), 413


@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": "Not found"}), 404


@app.errorhandler(500)
def internal_error(e):
    return jsonify({"error": "Internal server error"}), 500


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="CS2 AI Coach Backend")
    parser.add_argument("--port", type=int, default=5000, help="Server port")
    parser.add_argument("--host", type=str, default="0.0.0.0", help="Server host")
    parser.add_argument("--debug", action="store_true", help="Enable debug mode")
    args = parser.parse_args()

    logger.info("Starting CS2 AI Coach Backend on %s:%d", args.host, args.port)
    app.run(host=args.host, port=args.port, debug=args.debug)
