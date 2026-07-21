''' This script is for creating the inputs necessary to run both tlusty and cloudy. It requires its own tlusty+cloudy input, which is just a text document with 2 lines. The top line are the masses, and the bottom are the type of dark star (AC or Capture). The index in each row should match for each star, so the first entry in both rows is the mass and type for the first star, etc. The code then works by takng the mass, and then finding the correct temp, logg, and radii for that mass. It does this through a linear interpolation code snippet that I got from Shafaat Mahmud. It takes the given mass, sees what it has to scale by to get that mass from a known mass, and then scales the rest of the values. And all the values have the log taken so the linear interpolation does work. After it gets the values, it makes the tlusty and cloudy inputs. '''

import numpy as np
from scipy.interpolate import interp1d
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
INPUT_FILE = _WORKSPACE / "input"
TLUSTY_INPUT = _WORKSPACE / "tlusty_runs" / "auto_input" / "input"
CLOUDY_INPUT = _WORKSPACE / "cloudy_runs" / "auto_input" / "input"

# extracts mass and type pairs from input fi;e
def read_input(filename):
    filename = INPUT_FILE if filename is None else filename
    with open(filename, 'r') as file:
        content = file.readlines()
    masses, types = content[0], content[1]

    masses = masses.split()
    masses[-1] = masses[-1].replace('\n', '')
    masses = list(map(float, masses))
    types = types.split()
    types[-1] = types[-1].replace('\n', '')
    types = list(map(str, types))

    return masses, types

# shortens removing existings inputs for later
def safe_remove(path):
    try:
        os.remove(path)
    except FileNotFoundError:
        pass

# creates the inputs for tlusty and cloudy
def write_inputs(m, t):
    masses = []
    temps = []
    loggs = []
    radii = []

    for mass, type in zip(m,t):
        # logic for AC stars
        if type == 'AC':
            # masses, radii, loggs, temps for 3 base stars
            Masses = np.log10(np.array([10**5, 10**6, 10**7]))#in terms of 10^5
            Radius = np.log10(np.array([5.83e+14, 9.12e+14, 1.45e+15]))
            Log_gs = np.log10(10**np.array([1.591, 2.202, 2.8]))
            Temperatures = np.log10(np.array([14000, 19000, 27000]))

            # interpolates between known values for any mass
            interpolation_mass_radii = interp1d(Masses, Radius, kind='linear', fill_value="extrapolate")
            interpolation_mass_g = interp1d(Masses, Log_gs, kind='linear', fill_value="extrapolate")
            interpolation_mass_temp = interp1d(Masses, Temperatures, kind='linear', fill_value="extrapolate")

            # gets values
            log_radii = interpolation_mass_radii(mass)
            log_g    = interpolation_mass_g(mass)
            log_temp = interpolation_mass_temp(mass)

            # appends values to list
            masses.append(mass)
            temps.append(10**log_temp)
            loggs.append(log_g)
            radii.append(10**log_radii)

        # logic for Capture stars
        if type == 'Capture':
            # masses and radii for base stars, interpolates
            Masses = np.log10(np.array([10**5, 10**6, 10**7]))
            Radius = np.log10(np.array([4.0392e13, 1.2716e+14, 4.0392e+14]))
            interpolation_mass_radii = interp1d(Masses, Radius, kind='linear', fill_value="extrapolate")

            # gets values
            log_radii = interpolation_mass_radii(mass)
            log_g     = np.log10((6.67e-8)*(1.988e33)*(10**mass)/((10**log_radii)**2))

            # appends values to list
            masses.append(mass)
            temps.append(51000)
            loggs.append((log_g))
            radii.append(10**log_radii)

    # removes any input files left over from previous runs
    safe_remove(TLUSTY_INPUT)
    safe_remove(CLOUDY_INPUT)

    # writes values to the tlusty input, two rows where first is temp, second is logg
    with open(TLUSTY_INPUT, 'w') as f:
        f.write(" ".join(str(int(round(float(t)))) for t in temps) + "\n")
        f.write(" ".join(f"{round(float(l), 6):.6f}" for l in loggs) + "\n")
        f.write(" ".join(str(int(round(float(m)))) for m in masses))

    # writes values to cloudy input, three rows where first is temp, second is logg, third is radii
    with open(CLOUDY_INPUT, 'w') as f:
        f.write(" ".join(str(int(round(float(t)))) for t in temps) + "\n")
        f.write(" ".join(f"{round(float(l), 6):.6f}" for l in loggs) + "\n")
        f.write(" ".join(str(int(round(float(r), -9))) for r in radii) + "\n")
        f.write(" ".join(str(int(round(float(m)))) for m in masses))

# function that reads the input and makes the real inputs
def run(input):
    masses, types = read_input(input)
    write_inputs(masses, types)

run("input")