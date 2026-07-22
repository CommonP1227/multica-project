"""
Tests for CS2 AI Coach FastAPI backend endpoints.

Run with: pytest tests/test_backend_api.py -v
"""

import io
from unittest.mock import AsyncMock, patch, MagicMock

import pytest
from httpx import AsyncClient, ASGITransport

from backend.main import app


# ── Helpers ────────────────────────────────────────────────────────

@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client():
    """Async test client for the FastAPI app."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


def _make_dummy_dem_bytes() -> bytes:
    """Return minimal bytes that look like a .dem file."""
    return b"HL2DEMO\x00" + b"\x00" * 256


def _make_mock_parsed():
    """Create a mock ParsedDemoData object."""
    mock_parsed = MagicMock()
    mock_parsed.player_name = "TestPlayer"
    mock_parsed.map_name = "de_dust2"
    mock_parsed.tick_rate = 64.0
    mock_parsed.total_ticks = 6400
    mock_parsed.kills = []
    mock_parsed.view_angles = []
    mock_parsed.velocities = []
    mock_parsed.economy = []
    mock_parsed.grenades = []
    mock_parsed.player_stats = MagicMock(
        total_kills=5, total_deaths=3, headshot_rate=0.6,
        kd_ratio=1.67, headshot_kills=3, player_name="TestPlayer",
    )
    return mock_parsed


def _make_mock_report():
    """Create a mock CoachReport object."""
    mock_report = MagicMock()
    mock_report.player_name = "TestPlayer"
    mock_report.map_name = "de_mirage"
    mock_report.total_kills = 10
    mock_report.total_deaths = 5
    mock_report.kd_ratio = 2.0
    mock_report.headshot_rate = 0.7
    mock_report.aim = MagicMock(score=8, summary="Good aim")
    mock_report.counter_strafe = MagicMock(score=7, summary="Decent counter-strafe")
    mock_report.overall = MagicMock(
        overall_score=7, summary="Solid player",
        practice_routine=["Practice flick shots", "DM for 20 min"],
    )
    return mock_report


# ── Health Endpoint ────────────────────────────────────────────────

class TestHealthEndpoint:
    """GET /api/health"""

    @pytest.mark.anyio
    async def test_health_returns_200(self, client: AsyncClient):
        resp = await client.get("/api/health")
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "ok"
        assert "demos_loaded" in body
        assert "config_set" in body


# ── Config Endpoints ───────────────────────────────────────────────

class TestConfigEndpoints:
    """POST /api/config and GET /api/config"""

    @pytest.mark.anyio
    async def test_save_config_success(self, client: AsyncClient):
        resp = await client.post("/api/config", json={
            "apiKey": "sk-test-123",
            "baseUrl": "https://api.example.com/v1",
            "modelId": "gpt-4o",
        })
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        assert "gpt-4o" in body["message"]

    @pytest.mark.anyio
    async def test_save_config_no_api_key_rejected(self, client: AsyncClient):
        resp = await client.post("/api/config", json={
            "apiKey": "",
            "baseUrl": "https://api.example.com/v1",
            "modelId": "gpt-4o",
        })
        assert resp.status_code == 400

    @pytest.mark.anyio
    async def test_load_config_after_save(self, client: AsyncClient):
        # Save first
        await client.post("/api/config", json={
            "apiKey": "sk-test-456",
            "baseUrl": "https://custom.api.com/v1",
            "modelId": "claude-3",
        })
        # Load
        resp = await client.get("/api/config")
        assert resp.status_code == 200
        body = resp.json()
        assert body["apiKey"] == "***"
        assert body["baseUrl"] == "https://custom.api.com/v1"
        assert body["modelId"] == "claude-3"

    @pytest.mark.anyio
    async def test_load_config_default_when_none_set(self, client: AsyncClient):
        import backend.main as m
        m._llm_config = None

        resp = await client.get("/api/config")
        assert resp.status_code == 200
        body = resp.json()
        assert body["apiKey"] == ""
        assert body["baseUrl"] == "https://api.openai.com/v1"


# ── Upload Endpoint ────────────────────────────────────────────────

class TestUploadEndpoint:
    """POST /api/upload"""

    @pytest.mark.anyio
    async def test_upload_valid_dem_file(self, client: AsyncClient):
        """Upload a .dem file should succeed with mocked parser."""
        dummy_bytes = _make_dummy_dem_bytes()
        mock_parsed = _make_mock_parsed()

        with patch("backend.main.parse_demo", return_value=mock_parsed):
            resp = await client.post(
                "/api/upload",
                files={"file": ("test_match.dem", io.BytesIO(dummy_bytes), "application/octet-stream")},
            )

        assert resp.status_code == 200
        body = resp.json()
        assert "file_id" in body
        assert body["filename"] == "test_match.dem"

    @pytest.mark.anyio
    async def test_upload_non_dem_file_rejected(self, client: AsyncClient):
        """Uploading a non-.dem file should return 400."""
        resp = await client.post(
            "/api/upload",
            files={"file": ("readme.txt", io.BytesIO(b"hello"), "text/plain")},
        )
        assert resp.status_code == 400
        assert ".dem" in resp.json()["detail"]

    @pytest.mark.anyio
    async def test_upload_parser_exception_returns_500(self, client: AsyncClient):
        """If parse_demo raises, the endpoint should return 500."""
        dummy_bytes = _make_dummy_dem_bytes()

        with patch("backend.main.parse_demo", side_effect=RuntimeError("corrupt demo")):
            resp = await client.post(
                "/api/upload",
                files={"file": ("bad.dem", io.BytesIO(dummy_bytes), "application/octet-stream")},
            )

        assert resp.status_code == 500
        assert "corrupt demo" in resp.json()["detail"]

    @pytest.mark.anyio
    async def test_upload_empty_file(self, client: AsyncClient):
        """Uploading an empty .dem file should still reach the parser."""
        with patch("backend.main.parse_demo", side_effect=RuntimeError("empty file")):
            resp = await client.post(
                "/api/upload",
                files={"file": ("empty.dem", io.BytesIO(b""), "application/octet-stream")},
            )
        # Parser error -> 500
        assert resp.status_code == 500


# ── Analyze Endpoint ───────────────────────────────────────────────

class TestAnalyzeEndpoint:
    """POST /api/analyze"""

    @pytest.fixture(autouse=True)
    def _seed_demo_storage(self):
        """Insert a mock parsed demo into the in-memory store."""
        import backend.main as m
        mock_parsed = _make_mock_parsed()
        m._demo_storage["abc123"] = mock_parsed
        yield
        m._demo_storage.pop("abc123", None)

    @pytest.mark.anyio
    async def test_analyze_without_config_returns_400(self, client: AsyncClient):
        """Analysis without any LLM config should fail with 400."""
        import backend.main as m
        m._llm_config = None

        resp = await client.post("/api/analyze", json={"file_id": "abc123"})
        assert resp.status_code == 400
        assert "config" in resp.json()["detail"].lower()

    @pytest.mark.anyio
    async def test_analyze_invalid_file_id_returns_400(self, client: AsyncClient):
        """Using a file_id that doesn't exist should return 400."""
        import backend.main as m
        m._llm_config = MagicMock(api_key="sk-test", base_url="http://x", model_id="m")

        resp = await client.post("/api/analyze", json={"file_id": "nonexistent"})
        assert resp.status_code == 400
        assert "file_id" in resp.json()["detail"].lower()

    @pytest.mark.anyio
    async def test_analyze_success_with_mocked_llm(self, client: AsyncClient):
        """Full analysis flow with mocked LLM should return structured response."""
        import backend.main as m
        m._llm_config = MagicMock(api_key="sk-test", base_url="http://x", model_id="m")
        mock_report = _make_mock_report()

        with patch("backend.main.run_full_analysis", new_callable=AsyncMock, return_value=mock_report):
            resp = await client.post("/api/analyze", json={"file_id": "abc123"})

        assert resp.status_code == 200
        body = resp.json()
        assert body["player_name"] == "TestPlayer"
        assert body["aim"]["score"] == 8
        assert body["counterStrafe"]["score"] == 7
        assert body["overall"]["score"] == 7
        assert len(body["tips"]) == 2

    @pytest.mark.anyio
    async def test_analyze_with_inline_config(self, client: AsyncClient):
        """Config provided inline in the request body should override saved config."""
        import backend.main as m
        m._llm_config = None  # No saved config

        mock_report = _make_mock_report()
        mock_report.overall.overall_score = 5
        mock_report.overall.summary = "Average"
        mock_report.overall.practice_routine = []

        with patch("backend.main.run_full_analysis", new_callable=AsyncMock, return_value=mock_report):
            resp = await client.post("/api/analyze", json={
                "file_id": "abc123",
                "config": {
                    "apiKey": "sk-inline",
                    "baseUrl": "http://custom",
                    "modelId": "custom-model",
                },
            })

        assert resp.status_code == 200
        body = resp.json()
        assert body["overall"]["score"] == 5

    @pytest.mark.anyio
    async def test_analyze_llm_exception_returns_500(self, client: AsyncClient):
        """If LLM analysis raises, the endpoint should return 500."""
        import backend.main as m
        m._llm_config = MagicMock(api_key="sk-test", base_url="http://x", model_id="m")

        with patch("backend.main.run_full_analysis", new_callable=AsyncMock, side_effect=RuntimeError("LLM timeout")):
            resp = await client.post("/api/analyze", json={"file_id": "abc123"})

        assert resp.status_code == 500
        assert "LLM timeout" in resp.json()["detail"]

    @pytest.mark.anyio
    async def test_analyze_response_structure(self, client: AsyncClient):
        """Verify the response has all required fields matching frontend format."""
        import backend.main as m
        m._llm_config = MagicMock(api_key="sk-test", base_url="http://x", model_id="m")
        mock_report = _make_mock_report()

        with patch("backend.main.run_full_analysis", new_callable=AsyncMock, return_value=mock_report):
            resp = await client.post("/api/analyze", json={"file_id": "abc123"})

        body = resp.json()
        required_keys = [
            "player_name", "match_info", "match_stats",
            "overall", "aim", "counterStrafe", "positioning", "utility", "tips",
        ]
        for key in required_keys:
            assert key in body, f"Missing key: {key}"

        # match_info sub-fields
        assert "map" in body["match_info"]
        assert "tick_rate" in body["match_info"]

        # match_stats sub-fields
        assert "kills" in body["match_stats"]
        assert "deaths" in body["match_stats"]
        assert "kd_ratio" in body["match_stats"]
