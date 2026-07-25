'''
Run Cloudy with TLUSTY outputs and plot.
'''

import tempfile
import subprocess
import os
import shutil
import math
from pathlib import Path
from string import Template
import multiprocessing as mp
import numpy as np
import matplotlib.pyplot as plt
ctx = mp.get_context("fork")

from paths import CLOUDY_EXE, CLOUDY_DATA
from constants import *

_TLUSTY_RUNS = Path(__file__).resolve().parent / "tlusty_runs"
TLUSTY_OUTS = _TLUSTY_RUNS / "auto_output"

_CLOUDY_RUNS = Path(__file__).resolve().parent / "cloudy_runs"
RUNS = _CLOUDY_RUNS / "auto"
SED_MAKER = _CLOUDY_RUNS / "auto_sed_maker"
INPUT = _CLOUDY_RUNS / "auto_input"
OUTPUT = _CLOUDY_RUNS / "auto_output"
PLOTS = _CLOUDY_RUNS / "plots"

INPUT_FILE = Path(__file__).resolve().parent / "input"

def get_params():
    '''
    Get DS parameters in preparation for sed making.
    '''
    try:
        shutil.rmtree(SED_MAKER) # TODO: redo logic
    except Exception:
        pass
    shutil.copytree(TLUSTY_OUTS, SED_MAKER)
    
    # Generate output file paths and extract parameters
    outputs, temps, loggs, masses = [], [], [], []
    for item in os.listdir(SED_MAKER):
        if not item.endswith('.sed'):  # skip junk files/folders
            continue
        try:
            temp = float(item.split('_')[0])
            logg = float(item.split('_')[1])
            mass = float(item.split('_')[2].split('.se')[0])
        except (IndexError, ValueError):
            continue
        temps.append(temp)
        loggs.append(logg)
        masses.append(mass)
        full_path = Path(SED_MAKER) / item
        if full_path.is_file():
            outputs.append(full_path)
    
    # Retrieve parameters from input file
    input_path = os.path.join(INPUT, "input")
    with open(input_path, 'r') as file:
        content = file.readlines()
    temps2 = [float(x) for x in content[0].split()]
    loggs2 = [float(x) for x in content[1].split()]
    radii  = [float(x) for x in content[2].split()]
    masses2 = [float(x) for x in content[3].split()]
    
    def make_key(t, g, m):
        '''
        Conform to the naming convention of the input file.
        '''
        return f"{t:.1f}_{g:.6f}_{m:.1f}"

    lookupo = {make_key(t, g, m): o for t, g, m, o in zip(temps, loggs, masses, outputs)}
    lookupm = {make_key(t, g, m): m for t, g, m in zip(temps, loggs, masses)}
    ctemps, cloggs, cmasses, coutputs, cradii = [], [], [], [], []
    
    for t, g, r, m in zip(temps2, loggs2, radii, masses2):
        key = make_key(t, g, m)
        ctemps.append(t)
        cloggs.append(g)
        cradii.append(r)
        coutputs.append(lookupo[key])
        cmasses.append(lookupm[key])
        
    
    return ctemps, cloggs, coutputs, cradii, cmasses
    
def create_runfolder_and_sed(outputs):
    for output in outputs:
        run_folder = Path(RUNS / f"{output.stem}")
        run_folder.mkdir(exist_ok=True)
        sed_path = run_folder / f"{output.stem}.sed"

        # Format tlusty output sed to be used for cloudy input
        seen = set()
        first = True
        frequencies, fluxes = [], []
        # Open tlusty input and sed output
        with open(output) as fin, open(sed_path, 'w') as fout:
            for line in fin:
                cols = line.split()
                # Ignore lines that aren't data
                if len(cols) < 2:
                    continue
                # Display in scientific notation
                f_str = cols[0].replace('D','e')
                fl_str = cols[1].replace('D','e')
                try:
                    freq = float(f_str)
                    flux = float(fl_str)
                except ValueError:
                    continue
                nu = freq
                nu_key = f"{nu:.6e}"
                # Skip repeated frequencies from tlusty output, which cloudy doesn't like
                if nu_key in seen:
                    continue
                if flux <= 0:
                    continue
                seen.add(nu_key)
                frequencies.append(nu)
                fluxes.append(flux)
                # Add cloudy keywords
                if first:
                    fout.write(f"{nu_key} {nu*flux:.6e} nuFnu extrapolate units Hz\n")
                    first = False
                else:
                    fout.write(f"{nu_key} {nu*flux:.6e}\n")
    # Clean up temp folders
    shutil.rmtree(SED_MAKER) 

def get_types():
    '''
    Parse input file for DS masses and types.
    '''
    with open(INPUT_FILE, 'r') as file:
        content = file.readlines()
    masses, types = content[0], content[1]

    masses = masses.split()
    masses[-1] = masses[-1].replace('\n', '')
    masses = list(map(float, masses))
    types = types.split()
    types[-1] = types[-1].replace('\n', '')
    types = list(map(str, types))
    
    return types
    
def load_and_compute(path, temp, mass):
    '''
    Compute wavelength and flux from tlusty output sed.
    '''
    path = RUNS / f"{path.stem}" / f"{path.stem}.sed"
    with open(path, 'r') as f:
        corrected = [line.replace('D', 'e') for line in f]
    with tempfile.NamedTemporaryFile('w+', delete=False) as tmp:
        tmp.writelines(corrected)
        tmp_path = tmp.name

    data = np.loadtxt(tmp_path, usecols=(0,1))
    nu = data[:,0]
    lam = SPEED_OF_LIGHT / nu
    nuH_nu = data[:,1]
    H_nu = nuH_nu / nu
    # 4pi factor is because tlusty outputs Eddington flux
    if abs(51000-temp) < 1:
        flux = H_nu * (SPEED_OF_LIGHT / lam**2) * 4 * math.pi / (1e7/mass)
    else:
        flux = H_nu * (SPEED_OF_LIGHT / lam**2) * 4 * math.pi
    return lam, flux

INPUT_TEMPLATE = Template("""\
title typical input stream
table SED $sed
luminosity total $L
sphere
radius $r
stop radius 20.48935055
hden $hden
abundances primordial no grains
iterate to convergence
set nFnu diffuse outward
save continuum ".con" units centimeter
""")

def get_hden(lam, F, r):
    '''
    Calculate the hydrogen density of the nebula based on the stromgren radius.

    :param lam: Wavelength
    :param F: Flux
    :param r: Radius
    '''
    nu = SPEED_OF_LIGHT / lam * PLANCK_CONSTANT
    
    Fnu = F * lam**2 / SPEED_OF_LIGHT
    Lnu = 4 * np.pi * r**2 * Fnu

    order = np.argsort(nu)        
    nu  = nu[order]
    Lnu = Lnu[order]
    
    mask = nu >= NU0
    nu_cut = nu[mask]
    Lnu_cut = Lnu[mask]

    integrand = Lnu_cut / (PLANCK_CONSTANT * nu_cut)
    Q_H = np.trapezoid(integrand, nu_cut)
    
    hden = np.sqrt((3*Q_H) / (4 * np.pi * ALPHA * RSTROM**3))
    log_hden = np.log10(hden)
    return log_hden

def create_input(outputs, radii, temps, masses, types):
    '''
    Generate input files for Cloudy.
    '''
    masses = [10 ** m for m in masses] # TODO: use numpy? (project-wide)
    for output, radius, temp, mass in zip(outputs, radii, temps, masses):
        lam, F = load_and_compute(output, temp, mass)
        bol_flux = np.trapezoid(F, x=lam)
        log_r = np.log10(radius)
        log_L = np.log10(4 * math.pi * radius**2 * bol_flux)
        run_folder = Path(RUNS) / output.stem
        sed = f"\"{output.stem}.sed\""
        
        hden = get_hden(lam, F, radius) 

        # Generate input file
        input_text = INPUT_TEMPLATE.substitute(
            sed=sed,
            L=log_L,
            r=log_r,
            hden=hden,
        )
        
        input_file = run_folder / f"{output.stem}.in"
        with open(input_file, "w") as f:
            f.write(input_text)

def process(output):
    '''
    Run Cloudy.
    '''
    workdir = RUNS / f"{output.stem}"
    # Search for .sed
    env = os.environ.copy()
    data_path = env.get("CLOUDY_DATA_PATH", str(CLOUDY_DATA))
    env["CLOUDY_DATA_PATH"] = f"{workdir.resolve()}{os.pathsep}{data_path}"
    subprocess.run([CLOUDY_EXE, f"{output.stem}.in"], cwd=workdir, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
    # Move output to output dir and delete temporary folder
    shutil.move(workdir / f"{output.stem}.con", OUTPUT / f"{output.stem}.con")
    shutil.rmtree(workdir)

# Grab output data from cloudy files
def parse_file(fp, start=0, end=None):
    # For numerical entries
    def get_num(p, idx):
        try:
            return float(p[idx].replace('D', 'e'))
        except (IndexError, ValueError):
            return 0.0
    # For atom species
    def get_str(p, idx):
        try:
            return p[idx]
        except IndexError:
            return ""

    # Parse out wavelengths, incident flux, emitted flux, and the emission line's atom and ion
    wl, inc, em, atom, number = [], [], [], [], []
    with open(fp) as f:
        content = f.read().split("###########################")
        # Get the last non-empty chunk
        for chunk in reversed(content):
            chunk = chunk.strip()
            if chunk:
                lines = chunk.splitlines()
                break
        else:
            lines = []

    for i, line in enumerate(lines):
        if i < start or (end is not None and i >= end):
            continue
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        p = line.split()
        wl.append(get_num(p, 0))
        inc.append(get_num(p, 1))
        em.append(get_num(p, 4))
        atom.append(get_str(p, 9))
        number.append(get_num(p, 10))

    return (
        np.array(wl),
        np.array(inc),
        np.array(em),
        np.array(atom, dtype=str),
        np.array(number),
    )

def graph(output, temp, logg, mass, type):
    '''
    Parse cloudy output and plot.
    '''
    file_path = OUTPUT / f"{output.stem}.con" 
    wl, inc, em, atom, number = parse_file(file_path)

    inc = inc / wl
    em = em / wl
    
    # TODO: make these dynamic
    xlim = (5e-7, 5e-2)
    ylim = (1e17, 1e50)
    x = wl
    xlabel = 'Wavelength (cm)'
    ylabel = 'Luminosity (erg/s)'

    fig, ax = plt.subplots(figsize=(6, 4.5))
    ax.plot(x, em, '-', lw=0.8, zorder=1, label='Emission')
    ax.plot(x, inc, '--', lw=1.2, zorder=2, label='Incident Flux')
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.set_xscale('log')
    ax.set_yscale('log')
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.grid(True, which='both', ls='--')
    ax.set_title(f"1e{mass} {type}")
    ax.legend(fontsize='small')
    plt.tight_layout()
    plt.savefig(PLOTS / f"{output.stem}.png", dpi=300, bbox_inches="tight")
    plt.close()


def run():
    temps, loggs, outputs, radii, masses = get_params()
    types = get_types()
    create_runfolder_and_sed(outputs)
    create_input(outputs, radii, temps, masses, types)

    n = mp.cpu_count()
    with ctx.Pool(processes=n) as pool:
        pool.map(process, outputs)
    for output, temp, logg, mass, type in zip(outputs, temps, loggs, masses, types):
        graph(output, temp, logg, mass, type)


run()