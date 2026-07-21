"""
Main demo parser module.

Wraps demoparser2 to provide a unified interface for extracting
all relevant data from CS2 .dem files.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional, Sequence

from demoparser2 import DemoParser

from .models import (
    DemoAnalysisResult,
    MatchInfo,
)
from .extractors.ticks import TICK_PROPS, extract_tick_data
from .extractors.events import extract_kills, extract_grenades
from .extractors.economy import ECONOMY_PROPS, extract_economy

logger = logging.getLogger(__name__)


class CS2DemoParser:
    """High-level parser for CS2 demo files.

    Wraps demoparser2 and extracts structured data for coaching analysis.

    Usage:
        parser = CS2DemoParser("match.dem")
        result = parser.parse()
        print(result.to_json())
    """

    def __init__(self, demo_path: str | Path):
        """Initialize the parser with a .dem file path.

        Args:
            demo_path: Path to the .dem file.

        Raises:
            FileNotFoundError: If the demo file doesn't exist.
        """
        self.demo_path = Path(demo_path)
        if not self.demo_path.exists():
            raise FileNotFoundError(f"Demo file not found: {self.demo_path}")
        self._parser = DemoParser(str(self.demo_path))

    def get_header(self) -> dict:
        """Parse the demo header and return raw metadata."""
        return self._parser.parse_header()

    def list_available_events(self) -> list[str]:
        """List all game events available in this demo."""
        return self._parser.list_game_events()

    def list_available_fields(self) -> list[str]:
        """List all player fields/props available in this demo."""
        return self._parser.list_updated_fields()

    def parse(
        self,
        tick_interval: Optional[int] = None,
        sample_ticks: Optional[Sequence[int]] = None,
        player_steamids: Optional[Sequence[int]] = None,
    ) -> DemoAnalysisResult:
        """Parse the demo and extract all data.

        Args:
            tick_interval: If set, sample every N-th tick to reduce data volume.
                For a 64-tick demo, tick_interval=64 gives ~1 snapshot per second.
            sample_ticks: Explicit list of ticks to parse. Overrides tick_interval.
            player_steamids: If set, only extract data for these players.

        Returns:
            DemoAnalysisResult with all extracted data.
        """
        result = DemoAnalysisResult()

        # 1. Parse header / match info
        result.match_info = self._parse_match_info()
        logger.info("Match: %s, tick_rate=%.1f, ticks=%d",
                     result.match_info.map_name,
                     result.match_info.tick_rate,
                     result.match_info.playback_ticks)

        # 2. Determine which ticks to sample
        ticks_to_parse = sample_ticks
        if ticks_to_parse is None and tick_interval and result.match_info.playback_ticks > 0:
            ticks_to_parse = list(range(0, result.match_info.playback_ticks, tick_interval))

        # 3. Extract tick-level player data
        logger.info("Extracting tick data...")
        try:
            tick_df = self._parser.parse_ticks(
                wanted_props=TICK_PROPS,
                players=player_steamids,
                ticks=ticks_to_parse,
            )
            result.player_ticks = extract_tick_data(tick_df)
            logger.info("Extracted %d tick data points", len(result.player_ticks))
        except Exception as e:
            logger.warning("Failed to extract tick data: %s", e)

        # 4. Extract economy data (same tick sampling)
        logger.info("Extracting economy data...")
        try:
            econ_df = self._parser.parse_ticks(
                wanted_props=ECONOMY_PROPS,
                players=player_steamids,
                ticks=ticks_to_parse,
            )
            result.economy = extract_economy(econ_df)
            logger.info("Extracted %d economy snapshots", len(result.economy))
        except Exception as e:
            logger.warning("Failed to extract economy data: %s", e)

        # 5. Extract kill events
        logger.info("Extracting kill events...")
        try:
            kill_df = self._parser.parse_event("player_death")
            result.kills = extract_kills(kill_df)
            logger.info("Extracted %d kills", len(result.kills))
        except Exception as e:
            logger.warning("Failed to extract kill events: %s", e)

        # 6. Extract grenade events
        logger.info("Extracting grenade events...")
        try:
            grenade_df = self._parser.parse_grenades()
            result.grenades = extract_grenades(grenade_df)
            logger.info("Extracted %d grenade events", len(result.grenades))
        except Exception as e:
            logger.warning("Failed to extract grenade events: %s", e)

        return result

    def _parse_match_info(self) -> MatchInfo:
        """Extract match metadata from the demo header."""
        try:
            header = self._parser.parse_header()
            return MatchInfo(
                map_name=header.get("map_name", ""),
                server_name=header.get("server_name", ""),
                demo_version=header.get("demo_version", ""),
                tick_rate=float(header.get("tick_rate", 0)),
                playback_ticks=int(header.get("playback_ticks", 0)),
                playback_frames=int(header.get("playback_frames", 0)),
            )
        except Exception as e:
            logger.warning("Failed to parse header: %s", e)
            return MatchInfo()
