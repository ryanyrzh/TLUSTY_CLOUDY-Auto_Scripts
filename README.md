# TLUSTY_CLOUDY-Auto_Scripts

Automated dark star simulation using TLUSTY and Cloudy, with multiprocessing.

## Getting TLUSTY and Cloudy

1. TLUSTY version 205, along with Synspec, is needed for this pipeline. They may be downloaded from [this repo](https://github.com/gabraganca/tlusty). Compile the source code following instructions in `/manuals/tlguide_pap1.pdf`.
2. Download Cloudy version C25 from the official [GitLab page](https://gitlab.nublado.org/cloudy/cloudy). [Compiling instructions](https://gitlab.nublado.org/cloudy/cloudy/-/wikis/CompilingCloudyNext).

## Setting up

1. Edit `paths.py` to match the paths to your TLUSTY executable, Cloudy executable, and Cloudy data folder.
2. Run `setup_dirs.py` to create the directories that are to be used to hold the outputs of the pipeline.

## Running the code

This pipeline can automatically compute the SEDs of dark stars in a mass range of $10^5$ to $10^7$ solar masses, formed via adiabatic contraction (AC) or capture. TLUSTY (+Synspec) creates an SED for the star, and Cloudy simulates a hydrogen nebula around it (default radius 100 pc).

1. Edit `input` so that the first line contains space-separated values of the log10 masses of the stars, and the second line contains space-separated values of the formation mechanism of each corresponding star. For example, the `input` file as-is will simulate 6 stars, the first of which is $10^5\;M_{\odot}$ and formed via capture, etc.

```
5 6 7 5 6 7
Capture Capture Capture AC AC AC
```

2. Run `tlusty+cloudy.py` for the whole pipeline, or `tlusty_only.py` for just the TLUSTY part.
3. The TLUSTY outputs (`.sed`, `.png`) can be found in `tlusty_runs/`, while the Cloudy outputs (`.con`, `.png`) can be found in `cloudy_runs/`.

If you have any questions or encounter any errors, email me (Ryan) at ryz@utexas.edu or Gunnar at ggasper@colgate.edu.
