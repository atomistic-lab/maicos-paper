# MAICoS paper

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25020341.svg)](https://doi.org/10.5281/zenodo.25020341)

Sources, data and analysis code of the paper *MAICoS: A toolkit for the Molecular
Analysis of Interfacial and Confined Systems*: the LaTeX files of the main text and the
supplementary material (REVTeX 4.2), the simulation setup, the MAICoS analyses, their
output, and the code that makes the figures.

## Contents

| Folder            | Contents                                                                                       |
| ----------------- | ---------------------------------------------------------------------------------------------- |
| `manuscript/`     | Main text                                                                                      |
| `si/`             | Supplementary material                                                                         |
| `references/`     | Bibliography                                                                                   |
| `raw_data/`       | Simulation setup: `run.ipynb` and GROMACS inputs of every system, shared templates and helpers |
| `analysis/`       | MAICoS analyses (`<system>.ipynb`) and figures (`plot_<system>.ipynb`)                         |
| `processed_data/` | Output of the MAICoS analyses, read by the figure notebooks                                    |
| `scripts/`        | Script that bundles the sources for arXiv                                                      |

## Build the paper

The figures need the Python packages in `analysis/requirements.txt` and a LaTeX
installation (the figure labels are typeset with LaTeX).

```bash
pip install -r analysis/requirements.txt
make
```

builds the figures from `processed_data/`, the main text and the supplementary material.
`make figures`, `make main` and `make supplement` build only one of them. `make nomarks`
builds both documents without the review marks, `make arxiv` the upload bundle for arXiv
in `arxiv/`.

## Reproduce the data

The trajectories are not part of this repository. To redo the analysis from scratch:

1. **Run the simulations.** `raw_data/<system>/run.ipynb` builds the system, writes the
   GROMACS inputs and runs all steps. The simulations were run with GROMACS 2025.2; the
   notebooks also need the Python packages `ase`, `jinja2`, `pyedr` and `solvate`. If
   `gmx` is not on the `PATH`, set the environment variable `GMXRC` to the setup script of
   your GROMACS installation (`<prefix>/bin/GMXRC`), which the notebooks source before
   every `gmx` call. The GROMACS inputs of all simulations are also in the repository (see
   `raw_data/README.md`).
2. **Repair the trajectories.** The analyses of the lipid membrane (`EMD/`), the carbon
   nanotube (`r40-acc0/`) and the water droplet (`R2.5nm/`) read `pbc.xtc`: the
   production trajectory `run.xtc` with the molecules made whole across the periodic
   boundaries. In each of these folders, run

   ```bash
   echo 0 | gmx trjconv -s run.tpr -f run.xtc -o pbc.xtc -pbc mol
   ```

   All other analyses read the trajectories as written by GROMACS.
3. **Rerun the analyses.** With the environment variable `REPROCESS_DATA=1`, the analysis
   notebooks run MAICoS on the trajectories and overwrite the files in
   `processed_data/`, e.g.

   ```bash
   cd analysis
   REPROCESS_DATA=1 ipython -c "%run water-lipid-membrane.ipynb"
   ```

   Without it, they skip the analyses. The analyses run in parallel over frame ranges
   (`analysis/parallel_maicos.py`), with one worker per CPU.
4. **Make the figures** with `make figures`.

The processed data were analyzed with MAICoS 0.13.2.

## Reference

If you use MAICoS for your work, please read and cite our preprint.

This repository is archived on Zenodo under the DOI
[10.5281/zenodo.25020341](https://doi.org/10.5281/zenodo.25020341); please cite it if you use its data or code.

## License

The contents of this repository are licensed under the
[Creative Commons Attribution 4.0 International License](https://creativecommons.org/licenses/by/4.0/)
(CC BY 4.0, see `LICENSE`).
