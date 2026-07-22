"""
Pytest configuration for CS2 AI Coach tests.

Adds the cs2-ai-coach directory to sys.path so `backend.*` imports work,
and the project root so `cs2_replay_analyzer.*` imports work.
"""

import sys
from pathlib import Path

# Project root (contains cs2_replay_analyzer/)
PROJECT_ROOT = Path(__file__).parent.parent.resolve()
sys.path.insert(0, str(PROJECT_ROOT))

# cs2-ai-coach dir (contains backend/)
BACKEND_ROOT = PROJECT_ROOT / "cs2-ai-coach"
sys.path.insert(0, str(BACKEND_ROOT))
