"""pytest configuration."""

import sys
from pathlib import Path

PROJ_DIR = Path(__file__).resolve().parent.parent

if str(PROJ_DIR) not in sys.path:
    sys.path.insert(0, str(PROJ_DIR))
