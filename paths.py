"""
Paths to TLUSTY and Cloudy installs.
"""

from pathlib import Path

# TLUSTY install root (contains RTlusty)
TLUSTY_DIR = Path.home() / "tlusty"

# Cloudy paths
CLOUDY_ROOT = Path.home() / "cloudy-master"
CLOUDY_EXE = CLOUDY_ROOT / "source" / "cloudy.exe"
CLOUDY_DATA = CLOUDY_ROOT / "data"
