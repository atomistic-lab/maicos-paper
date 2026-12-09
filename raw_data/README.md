## Raw data folder

Simulation setup of all systems. `<system>/run.ipynb` builds the system, writes the
GROMACS inputs from the templates in `templates/` (with the helpers in `util.py`), runs
all steps, and makes the calibration figures of the supplementary material
(`<system>/calibration/`).

The GROMACS inputs of every simulation are part of the repository: each simulation folder
(`<system>/<run>/` and `<system>/calibration/<run>/`) holds the start structure
`input.gro`, the topology `topol.top`, the index groups `index.ndx` and the mdp file of
each step, whose header names the structure and checkpoint the step starts from. With
these files, `gmx grompp` reproduces the run inputs (`.tpr`) of the simulations, apart
from the random seed of the thermostat (`ld-seed = -1`).

The trajectories are not part of the repository. Some analyses read a repaired
trajectory, `pbc.xtc`, with the molecules made whole across the periodic boundaries; see
"Reproduce the data" in the main README.
