'''
Full run through of tlusty+cloudy.
'''

import subprocess
import sys
from pathlib import Path

_WORKSPACE = Path(__file__).resolve().parent

# creates the inputs
subprocess.run([sys.executable, str(_WORKSPACE / "parameter_auto.py")])

# clears past tlusty outputs
subprocess.run(
    ["find", str(_WORKSPACE / "tlusty_runs" / "auto_output"), "-mindepth", "1", "-delete"],
    check=True
)

# clears past cloudy outputs
subprocess.run(
    ["find", str(_WORKSPACE / "cloudy_runs" / "auto_output"), "-mindepth", "1", "-delete"],
    check=True
)

# clears past cloudy plots
subprocess.run(
    ["find", str(_WORKSPACE / "cloudy_runs" / "plots"), "-mindepth", "1", "-delete"],
    check=True
)

# runs tlusty
subprocess.run([sys.executable, str(_WORKSPACE / "tlusty_auto.py")])

# runs cloudy
subprocess.run([sys.executable, str(_WORKSPACE / "cloudy_auto.py")])