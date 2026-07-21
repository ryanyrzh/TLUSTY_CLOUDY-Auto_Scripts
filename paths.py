"""
Paths to TLUSTY and Cloudy installs.
"""

from pathlib import Path

# TLUSTY install root (contains RTlusty)
TLUSTY_DIR = Path.home() / "tlusty"

# Cloudy executable and data directory
CLOUDY_EXE = Path.home() / "cloudy" / "c25.00" / "source" / "sys_llvm" / "cloudy.exe"
CLOUDY_DATA = Path.home() / "cloudy" / "c25.00" / "data"
