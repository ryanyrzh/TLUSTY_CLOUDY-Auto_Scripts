''' This script just runs all the commands for a full run through. I got tired of copy-pasting all these commands one after another, so I put this together. '''

import numpy as np
import matplotlib.pyplot as plt
import tempfile
import subprocess
import sys
import os
import shutil
import math
from pathlib import Path
from string import Template
import multiprocessing as mp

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