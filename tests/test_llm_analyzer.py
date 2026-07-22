"""
Tests for the LLM analysis module.

All tests use mocked LLM API calls — no real API key needed.

Run with: pytest tests/test_llm_analyzer.py -v
"""

import json
from unittest.mock import AsyncMock, patch, MagicMock

import pytest
import httpx

from backend.llm_analyzer import (
    LLMConfig, AnalysisSection, CoachReport,
    call_llm, _parse_llm_json, _format_kill_data, _format_view_angles,
    _format_velocities, _format_kill_velocity,
    analyze_aim, analyze_counter_strafe, analyze_overall, run_full_analysis,
)
from backend.demo_parser import (
    ParsedDemoData, SimplifiedKill, SimplifiedViewAngle,
    SimplifiedVelocity, PlayerStats,
)


# ── Fixtures ───────────────────────────────────────────────────────

@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def llm_config():
    return LLMConfig(api_key="sk-test", base_url="http://fake-api.test/v1", model_id="test-model")


@pytest.fixture
def sample_parsed_data():
    """ParsedDemoData with enough data for analysis."""
    data = ParsedDemoData(
        map_name="de_dust2",
        tick_rate=64.0,
        total_ticks=6400,
        player_name="TestPlayer",
        kills=[
            SimplifiedKill(tick=100, attacker_name="TestPlayer", victim_name="Enemy1",
                           weapon="ak47", headshot=True, attacker_speed=5.0),
            SimplifiedKill(tick=200, attacker_name="TestPlayer", victim_name="Enemy2",
                           weapon="m4a1", headshot=False, attacker_speed=150.0),
            SimplifiedKill(tick=300, attacker_name="Enemy1", victim_name="TestPlayer",
                           weapon="deagle", headshot=True, attacker_speed=0.0),
        ],
        view_angles=[
            SimplifiedViewAngle(tick=100, player_name="TestPlayer", pitch=-5.0, yaw=90.0),
            SimplifiedViewAngle(tick=200, player_name="TestPlayer", pitch=-3.0, yaw=95.0),
        ],
        velocities=[
            SimplifiedVelocity(tick=100, player_name="TestPlayer", speed=5.0),
            SimplifiedVelocity(tick=200, player_name="TestPlayer", speed=150.0),
        ],
        player_stats=PlayerStats(
            player_name="TestPlayer", total_kills=2, total_deaths=1,
            headshot_kills=1, kd_ratio=2.0, headshot_rate=0.5,
        ),
    )
    return data


# ── Data Model Tests ───────────────────────────────────────────────

class TestAnalysisSection:
    """Test AnalysisSection dataclass."""

    def test_defaults(self):
        s = AnalysisSection(section_type="aim")
        assert s.score == 0
        assert s.summary == ""
        assert s.details == []
        assert s.suggestions == []
        assert s.overall_score is None
        assert s.strengths == []

    def test_to_dict(self):
        s = AnalysisSection(section_type="aim", score=8, summary="Good")
        d = s.to_dict()
        assert d["section_type"] == "aim"
        assert d["score"] == 8


class TestCoachReport:
    """Test CoachReport dataclass."""

    def test_defaults(self):
        r = CoachReport()
        assert r.player_name == ""
        assert r.aim is None
        assert r.total_kills == 0

    def test_to_json(self):
        r = CoachReport(player_name="Test", total_kills=5)
        j = r.to_json()
        parsed = json.loads(j)
        assert parsed["player_name"] == "Test"


# ── LLM Config Tests ──────────────────────────────────────────────

class TestLLMConfig:
    """Test LLMConfig dataclass."""

    def test_defaults(self):
        c = LLMConfig(api_key="sk-test")
        assert c.base_url == "https://api.openai.com/v1"
        assert c.model_id == "gpt-4o-mini"

    def test_custom_values(self):
        c = LLMConfig(api_key="sk-test", base_url="http://custom", model_id="claude-3")
        assert c.base_url == "http://custom"
        assert c.model_id == "claude-3"


# ── JSON Parsing Tests ─────────────────────────────────────────────

class TestParseLLMJson:
    """Test _parse_llm_json with various inputs."""

    def test_valid_json(self):
        raw = '{"score": 8, "summary": "Good"}'
        result = _parse_llm_json(raw)
        assert result["score"] == 8

    def test_json_with_surrounding_text(self):
        raw = 'Here is the analysis:\n{"score": 7, "summary": "OK"}\nDone.'
        result = _parse_llm_json(raw)
        assert result["score"] == 7

    def test_json_in_markdown_fence(self):
        raw = '```json\n{"score": 6, "summary": "Fair"}\n```'
        # _parse_llm_json looks for { } — the fences are stripped by call_llm first
        result = _parse_llm_json(raw)
        assert result["score"] == 6

    def test_invalid_json_returns_default(self):
        raw = "This is not JSON at all"
        result = _parse_llm_json(raw)
        assert result["score"] == 0
        assert "Failed" in result["summary"]

    def test_empty_string(self):
        result = _parse_llm_json("")
        assert result["score"] == 0


# ── Data Formatting Tests ──────────────────────────────────────────

class TestFormatFunctions:
    """Test data formatting helpers."""

    def test_format_kill_data(self):
        kills = [
            SimplifiedKill(tick=100, attacker_name="A", victim_name="B", weapon="ak47", headshot=True, attacker_speed=5.0),
            SimplifiedKill(tick=200, attacker_name="A", victim_name="C", weapon="m4a1", headshot=False, attacker_speed=0.0),
        ]
        result = _format_kill_data(kills)
        assert "Tick 100" in result
        assert "[HEADSHOT]" in result
        assert "speed: 5" in result

    def test_format_kill_data_empty(self):
        result = _format_kill_data([])
        assert "No kills" in result

    def test_format_view_angles(self):
        angles = [
            SimplifiedViewAngle(tick=100, player_name="P", pitch=-5.0, yaw=90.0),
        ]
        result = _format_view_angles(angles)
        assert "Tick 100" in result
        assert "pitch=-5.0" in result

    def test_format_view_angles_empty(self):
        result = _format_view_angles([])
        assert "No view angle" in result

    def test_format_velocities(self):
        velocities = [
            SimplifiedVelocity(tick=100, player_name="P", speed=250.0),
        ]
        result = _format_velocities(velocities)
        assert "speed=250.0" in result

    def test_format_velocities_empty(self):
        result = _format_velocities([])
        assert "No velocity" in result

    def test_format_kill_velocity(self):
        kills = [
            SimplifiedKill(tick=100, attacker_name="A", victim_name="B", weapon="ak47",
                           headshot=False, attacker_speed=5.0),
            SimplifiedKill(tick=200, attacker_name="A", victim_name="C", weapon="m4a1",
                           headshot=False, attacker_speed=150.0),
        ]
        result = _format_kill_velocity(kills)
        assert "[STOPPED]" in result
        assert "[MOVING]" in result

    def test_format_kill_velocity_empty(self):
        result = _format_kill_velocity([])
        assert "No kill data" in result


# ── call_llm Tests (mocked HTTP) ──────────────────────────────────

class TestCallLLM:
    """Test call_llm with mocked HTTP responses."""

    @pytest.mark.anyio
    async def test_call_llm_success(self, llm_config):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [{"message": {"content": '{"score": 8}'}}],
        }
        mock_response.raise_for_status = MagicMock()

        with patch("backend.llm_analyzer.httpx.AsyncClient") as MockClient:
            mock_client = AsyncMock()
            mock_client.post = AsyncMock(return_value=mock_response)
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            MockClient.return_value = mock_client

            result = await call_llm(llm_config, "test prompt")

        assert result == '{"score": 8}'

    @pytest.mark.anyio
    async def test_call_llm_strips_markdown_fence(self, llm_config):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [{"message": {"content": '```json\n{"score": 7}\n```'}}],
        }
        mock_response.raise_for_status = MagicMock()

        with patch("backend.llm_analyzer.httpx.AsyncClient") as MockClient:
            mock_client = AsyncMock()
            mock_client.post = AsyncMock(return_value=mock_response)
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            MockClient.return_value = mock_client

            result = await call_llm(llm_config, "test prompt")

        assert '{"score": 7}' in result
        assert "```" not in result

    @pytest.mark.anyio
    async def test_call_llm_empty_response_raises(self, llm_config):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [{"message": {"content": ""}}],
        }
        mock_response.raise_for_status = MagicMock()

        with patch("backend.llm_analyzer.httpx.AsyncClient") as MockClient:
            mock_client = AsyncMock()
            mock_client.post = AsyncMock(return_value=mock_response)
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            MockClient.return_value = mock_client

            with pytest.raises(ValueError, match="Empty response"):
                await call_llm(llm_config, "test prompt")


# ── Analysis Function Tests (mocked call_llm) ─────────────────────

class TestAnalyzeAim:
    """Test analyze_aim function."""

    @pytest.mark.anyio
    async def test_returns_section_with_data(self, llm_config, sample_parsed_data):
        mock_llm_response = json.dumps({
            "score": 8,
            "summary": "Good aim overall",
            "details": [{"dimension": "Crosshair Placement", "score": 7, "note": "OK"}],
            "suggestions": ["Practice flick shots"],
        })

        with patch("backend.llm_analyzer.call_llm", new_callable=AsyncMock, return_value=mock_llm_response):
            result = await analyze_aim(llm_config, sample_parsed_data)

        assert isinstance(result, AnalysisSection)
        assert result.section_type == "aim"
        assert result.score == 8
        assert result.summary == "Good aim overall"
        assert len(result.suggestions) == 1

    @pytest.mark.anyio
    async def test_no_kills_returns_zero_score(self, llm_config):
        data = ParsedDemoData(kills=[])
        result = await analyze_aim(llm_config, data)
        assert result.score == 0
        assert "Insufficient" in result.summary


class TestAnalyzeCounterStrafe:
    """Test analyze_counter_strafe function."""

    @pytest.mark.anyio
    async def test_returns_section_with_data(self, llm_config, sample_parsed_data):
        mock_llm_response = json.dumps({
            "score": 7,
            "summary": "Decent counter-strafing",
            "details": [],
            "suggestions": ["Stop before shooting more consistently"],
        })

        with patch("backend.llm_analyzer.call_llm", new_callable=AsyncMock, return_value=mock_llm_response):
            result = await analyze_counter_strafe(llm_config, sample_parsed_data)

        assert result.section_type == "counter_strafe"
        assert result.score == 7

    @pytest.mark.anyio
    async def test_no_kills_returns_zero_score(self, llm_config):
        data = ParsedDemoData(kills=[])
        result = await analyze_counter_strafe(llm_config, data)
        assert result.score == 0
        assert "Insufficient" in result.summary


class TestAnalyzeOverall:
    """Test analyze_overall function."""

    @pytest.mark.anyio
    async def test_returns_overall_section(self, llm_config):
        aim = AnalysisSection(section_type="aim", score=8, summary="Good aim")
        cs = AnalysisSection(section_type="counter_strafe", score=6, summary="Needs work")

        mock_llm_response = json.dumps({
            "overall_score": 7,
            "summary": "Solid player with room to improve",
            "strengths": ["Good aim"],
            "weaknesses": ["Counter-strafing"],
            "priority_improvements": [
                {"area": "Movement", "impact": "high", "action": "Practice counter-strafe"},
            ],
            "practice_routine": ["DM 20 min daily"],
        })

        with patch("backend.llm_analyzer.call_llm", new_callable=AsyncMock, return_value=mock_llm_response):
            result = await analyze_overall(llm_config, aim, cs)

        assert result.section_type == "overall"
        assert result.overall_score == 7
        assert len(result.strengths) == 1
        assert len(result.practice_routine) == 1


class TestRunFullAnalysis:
    """Test run_full_analysis pipeline."""

    @pytest.mark.anyio
    async def test_full_pipeline(self, llm_config, sample_parsed_data):
        """Full analysis should produce a complete CoachReport."""
        aim_response = json.dumps({
            "score": 8, "summary": "Good aim",
            "details": [], "suggestions": [],
        })
        cs_response = json.dumps({
            "score": 7, "summary": "Good CS",
            "details": [], "suggestions": [],
        })
        overall_response = json.dumps({
            "overall_score": 7, "summary": "Solid",
            "strengths": [], "weaknesses": [],
            "priority_improvements": [], "practice_routine": [],
        })

        call_count = 0
        responses = [aim_response, cs_response, overall_response]

        async def mock_call_llm(config, prompt, **kwargs):
            nonlocal call_count
            result = responses[call_count]
            call_count += 1
            return result

        with patch("backend.llm_analyzer.call_llm", side_effect=mock_call_llm):
            report = await run_full_analysis(llm_config, sample_parsed_data)

        assert isinstance(report, CoachReport)
        assert report.player_name == "TestPlayer"
        assert report.map_name == "de_dust2"
        assert report.total_kills == 2
        assert report.total_deaths == 1
        assert report.kd_ratio == 2.0
        assert report.headshot_rate == 0.5
        assert report.aim is not None
        assert report.counter_strafe is not None
        assert report.overall is not None

    @pytest.mark.anyio
    async def test_pipeline_with_no_stats(self, llm_config):
        """Pipeline should handle data with no player_stats."""
        data = ParsedDemoData(
            player_name="Empty", kills=[
                SimplifiedKill(tick=100, attacker_name="Empty", victim_name="E",
                               weapon="ak47", headshot=False),
            ],
        )

        aim_response = json.dumps({"score": 5, "summary": "OK", "details": [], "suggestions": []})
        cs_response = json.dumps({"score": 5, "summary": "OK", "details": [], "suggestions": []})
        overall_response = json.dumps({
            "overall_score": 5, "summary": "OK",
            "strengths": [], "weaknesses": [],
            "priority_improvements": [], "practice_routine": [],
        })

        call_count = 0
        responses = [aim_response, cs_response, overall_response]

        async def mock_call_llm(config, prompt, **kwargs):
            nonlocal call_count
            result = responses[call_count]
            call_count += 1
            return result

        with patch("backend.llm_analyzer.call_llm", side_effect=mock_call_llm):
            report = await run_full_analysis(llm_config, data)

        assert report.total_kills == 0
        assert report.kd_ratio == 0.0
