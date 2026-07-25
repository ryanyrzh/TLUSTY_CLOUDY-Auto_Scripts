''' Creates inputs and runs the tlusty auto script. '''

import subprocess
import sys
from pathlib import Path

_WORKSPACE = Path(__file__).resolve().parent

# create inputs
subprocess.run([sys.executable, str(_WORKSPACE / "parameter_auto.py")])

# Clear past tlusty outputs
subprocess.run(
    ["find", str(_WORKSPACE / "tlusty_runs" / "auto_output"), "-mindepth", "1", "-delete"],
    check=True
)

# Run tlusty
subprocess.run([sys.executable, str(_WORKSPACE / "tlusty_auto.py")])
