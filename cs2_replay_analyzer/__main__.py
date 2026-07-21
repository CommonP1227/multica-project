"""Allow running as `python -m cs2_replay_analyzer`."""

import sys
from .cli import main

sys.exit(main())
