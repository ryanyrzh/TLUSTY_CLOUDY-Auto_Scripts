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

base_dir = Path.home()

# creates the inputs
subprocess.run([sys.executable, str(base_dir / "tlusty+cloudy" / "parameter_auto.py")])

# clears past tlusty outputs
subprocess.run(
    ["find", str(base_dir / "tlusty205/tlusty_runs/auto_output"), "-mindepth", "1", "-delete"],
    check=True
)

# clears past cloudy outputs
subprocess.run(
    ["find", str(base_dir / "c25.00/cloudy_runs/auto_output"), "-mindepth", "1", "-delete"],
    check=True
)

# clears past cloudy plots
subprocess.run(
    ["find", str(base_dir / "c25.00/cloudy_runs/plots"), "-mindepth", "1", "-delete"],
    check=True
)

# runs tlusty
subprocess.run([sys.executable, str(base_dir / "tlusty+cloudy" / "tlusty_auto.py")])

# runs cloudy
subprocess.run([sys.executable, str(base_dir / "tlusty+cloudy" / "cloudy_auto.py")])