''' This script does all the processing for running Tlusty. It takes the inputs, either manually created or from the parameter_auto script. It then creates the input files needed to run tlusty, in which theres a three step process for each star. Each run happens within its own folder. After they are all done, the outputs get sent to the output folder for collection, and they're also graphed. '''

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
ctx = mp.get_context("fork")

# sets environment variable needed for tlusty, set manually as "export $TLUSTY=~/tlusty205"
os.environ["TLUSTY"] = os.path.expanduser("~/tlusty205")

# constants
sigma_sb = 5.670374419e-5
c_cm_s    = 3e10

# setting up filepaths
BASE     = Path.home() / "tlusty205"
RUNS = BASE / "tlusty_runs" / "auto"
OUT  = BASE / "tlusty_runs" / "auto_output"
RTLUSTY  = BASE / "RTlusty"
INPUT  =  BASE / "tlusty_runs" / "auto_input"
PLOTS = BASE / "tlusty_runs" / "plots"

# template for the input files needed by tlusty
INPUT_TEMPLATE = Template("""\
$Teff $logg       ! TEFF, GRAV
$lte $ltgray      ! LTE, LTGRAY
'$p' ! general optional parameters
*-----------------------------------------------------------------
* frequencies
1500      ! NFREAD
*-----------------------------------------------------------------
* data for atoms
*
 8                 ! NATOMS
* mode abn modpf
2   1   0
2   0.083333   0
0   0   0
0   0   0
0   0   0
0   0   0
0   0   0
0   0   0
*-----------------------------------------------------------------
* data for ions
*
*iat    iz   nlevs  ilast ilvlin  nonstd typion  filei
*
   1     0     9      0    $ilm   0    ' H 1' './data/h1.dat'
   1     1     1      1      0      0    ' H 2' ' '
   2     0    14      0    $ilm   0    'He 1' './data/he1.dat'
   2     1    14      0    $ilm   0    'He 2' './data/he2.dat'
   2     2     1      1      0      0    'He 3' ' '
   0     0     0     -1      0      0    '    ' ' '
*
* end
""")

def make_inputs(Teff: float, logg: float, mass: float):
    # makes a folder with the auto folder where this run will live
    run_dir = RUNS / f"{Teff}_{logg}_{mass}"
    run_dir.mkdir(parents=True, exist_ok=True)
    STEPS = {
        '1.5': ('T', 'T', '100', ''),
        '2.5': ('F', 'F', '100', BASE / 'tlusty_runs' / 'params.p'),
        '3.5': ('F', 'F', '0', BASE / 'tlusty_runs' / 'params.p'),
    }
    # creates the three files for each step in a tlusty run
    for suffix, (lte_flag, ltgray_flag, ilvlin_val, params) in STEPS.items():
        # adjusting parameters based on inputs
        if suffix == '2.5' and Teff < 12000:
            params = ''
        if suffix == '3.5' and Teff < 12000:
            params = BASE / 'tlusty_runs' / 'coolp.p'
        content = INPUT_TEMPLATE.substitute(
            Teff=Teff,
            logg=logg,
            lte=lte_flag,
            ltgray=ltgray_flag,
            ilm=ilvlin_val,
            p=params
        )
        file_path = run_dir / suffix
        file_path.write_text(content)


def process(T, g, m):
    # changes directory to the correct folder, then runs the three commands consecutively
    workdir = RUNS / f'{T}_{g}_{m}'
    cmd1 = [RTLUSTY, "1"]
    cmd2 = [RTLUSTY, "2", "1"]
    cmd3 = [RTLUSTY, "3", "2"]
    for step, args in enumerate([( "1", ), ("2","1"), ("3","2")], start=1):
        subprocess.run([RTLUSTY, *args], cwd=workdir, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # moves final output file and deletes the temporary folder
    shutil.move(RUNS / f'{T}_{g}_{m}/3.13', OUT / f'{T}_{g}_{m}.sed')
    shutil.rmtree(RUNS / f'{T}_{g}_{m}')

# packages the input maker and processer together
def create(T, g, m):
    run_dir = RUNS / f"{T}_{g}_{m}"
    if run_dir.exists():
        return
    make_inputs(T, g, m)
    process(T, g, m)

def graph():
    # manipulates outputs to be graphed, changes frequency to wavlength and into sci. not.
    def load_and_compute(path):
        with open(path,'r') as f:
            lines = [l.replace('D','e') for l in f]
        with tempfile.NamedTemporaryFile('w+', delete=False) as t:
            t.writelines(lines)
            tmp = t.name
        data = np.loadtxt(tmp, usecols=(0,1))
        hz, Hn = data[:,0], data[:,1]
        lam = c_cm_s / hz
        # multiplies by 4pi because tlusty gives output in eddington flux, which divides by 4pi for some reason
        F = Hn * (c_cm_s / lam**2) * 4 * math.pi
        return lam, F

    # pairs each run with its effective T and log(g)
    file_paths, temps, loggs, masses = [], [], [], []
    for item in os.listdir(OUT):
        if item == '.DS_Store':
            continue
        temps.append(float((item.split('_'))[0]))
        loggs.append(float((item.split('_'))[1]))
        masses.append((((item.split('_'))[2]).split('.se'))[0])
        full_path = os.path.join(OUT, item)
        if os.path.isfile(full_path):
            file_paths.append(full_path)

    # orders each output by increasing temp
    data = list(zip(temps, loggs, masses, file_paths))
    data.sort(key=lambda x: (x[0], x[2]))
    temps, loggs, masses, file_paths = zip(*data)

    # plots all the files
    for i, (p, T, g, m) in enumerate(zip(file_paths, temps, loggs, masses)):
        plt.figure(figsize=(8,6))
        lam, F = load_and_compute(p)
        style = '-'             
        plt.loglog(lam, F, linestyle=style, label=f'T={T}K log g={g}')
        # integrates the flux and compares to the stefan-boltzman to check if correct
        integ = np.trapezoid(F, x=lam)
        print(f'T={T} log g={g} → ∫F dλ={integ:.3e} σT⁴={sigma_sb*T**4:.3e}')
        plt.xlabel('Wavelength λ (cm)')
        plt.ylabel('Flux (erg s⁻¹ cm⁻² cm⁻¹)')
        type = 'AC'
        if T == 51000:
            type = 'Capture'
        plt.title(f'1e{m} {type} Dark Star')
        plt.grid(True, which='both', ls='--')
        # saves plots to folder
        plt.savefig(PLOTS / f"{T}_{g}_{m}.png", dpi=300, bbox_inches="tight")
        plt.close()

def read_input(filename):
    # grabs the input file and reads the temps and log(g)s
    filename = os.path.join(INPUT, filename)
    with open(filename, 'r') as file:
        content = file.readlines()
    temps, loggs, masses = content[0], content[1], content[2]

    # cleans up the temps and log(g)s
    temps = list(map(float, temps.split()))
    loggs = list(map(float, loggs.split()))
    masses = list(map(float, masses.split()))
                
    return temps, loggs, masses

# all the functions together
def run(input_file):
    Teff, logg, mass = read_input(input_file)
    #Teff, logg = do_Cap(Teffc, loggc)
    data = list(zip(Teff, logg, mass))
    # multithreads the computing, change the processes= to the number of cores you have
    n = mp.cpu_count()
    with ctx.Pool(processes=n) as pool:
        pool.starmap(create, data)
    graph()

run("input")

