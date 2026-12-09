"""Run MAICoS analyses in parallel over frame ranges (MAICoS >= 0.13.1).

Each worker process builds the analyses itself (``build`` returns a list of analysis
objects on its own Universe), runs them over one contiguous frame range with a single
pass through the trajectory (:class:`maicos.core.AnalysisCollection`), and returns
their statistics (:class:`maicos.lib.util.MomentAccumulator`). The statistics of all
ranges are merged exactly, with means, variances and covariances combined as in Chan
et al., into the analyses of the first range, which are then concluded once. The
result is the same as a serial run over all frames (up to rounding).

Usage, e.g. in an analysis notebook::

    def build():
        u = mda.Universe("run.tpr", "pbc.xtc")
        water = u.select_atoms("resname SOL")
        return [DensityCylinder(water, output="density.dat")]

    analyses = run_parallel(build, n_workers=32)
    for ana in analyses:
        ana.save()

The workers are forked, so ``build`` may be any function (also one defined in a
notebook); it is called once per worker and once in the parent.
"""

import multiprocessing
import os

import numpy as np
from maicos.core import AnalysisCollection

_BUILD = None  # the build function, inherited by the forked workers

# default number of workers: the CPUs of the Slurm job, else all CPUs of the machine
N_WORKERS = int(os.environ.get("SLURM_CPUS_PER_TASK", os.cpu_count()))


def _frame_range(build, start, stop, step):
    """Indices of the frames analysed (start/stop/step as in MDAnalysis)."""
    n_frames = build()[0]._universe.trajectory.n_frames
    return np.arange(n_frames)[slice(start, stop, step)]


def _run_range(frames, step):
    """Run the analyses of _BUILD over frames[0] .. frames[-1] (worker)."""
    analyses = _BUILD()
    for ana in analyses:
        ana.concfreq = 0  # no intermediate output files from the workers
    AnalysisCollection(*analyses).run(
        start=int(frames[0]), stop=int(frames[-1]) + 1, step=step
    )
    return [
        (
            ana.moments,
            ana._index,
            {key: getattr(ana, key) for key in ("timeseries", "frames", "times")},
        )
        for ana in analyses
    ]


def _merge(acc, other):
    """Merge the statistics of the MomentAccumulator other into acc (in place)."""
    pop = other.pop
    var = {
        key: other.M2[key] / np.where(pop[key] > 0, pop[key], 1) for key in other.means
    }
    cov = {}
    for pair_key, comoment in other.C.items():
        key_i, key_j = pair_key
        n = np.minimum(other.pop[key_i], other.pop[key_j])
        cov[pair_key] = comoment / np.where(n > 0, n, 1)
    acc.update(other.means, pop, var, cov)


def run_parallel(build, start=None, stop=None, step=None, n_workers=None):
    """Run the analyses returned by build() over the frames start:stop:step.

    The parent runs the first frame range itself (so its analyses hold all the state of
    a normal run), the workers the others; their statistics are then merged into the
    parent's analyses, which are concluded again. Returns the parent's analyses (call
    their save() as usual).
    """
    global _BUILD
    _BUILD = build
    n_workers = n_workers or N_WORKERS
    step = step or 1
    frames = _frame_range(build, start, stop, step)
    ranges = [r for r in np.array_split(frames, n_workers) if len(r)]

    with multiprocessing.get_context("fork").Pool(max(1, len(ranges) - 1)) as pool:
        pending = pool.starmap_async(_run_range, [(r, step) for r in ranges[1:]])
        analyses = build()
        concfreq = [ana.concfreq for ana in analyses]
        for ana in analyses:
            ana.concfreq = 0
        AnalysisCollection(*analyses).run(
            start=int(ranges[0][0]), stop=int(ranges[0][-1]) + 1, step=step
        )
        parts = pending.get()

    for i, ana in enumerate(analyses):
        for moments, n_frames, arrays in (part[i] for part in parts):
            _merge(ana.moments, moments)
            ana._index += n_frames
            ana.n_frames += n_frames
            for key, values in arrays.items():
                setattr(ana, key, np.concatenate([getattr(ana, key), values]))
        ana._call_conclude()
        ana.concfreq = concfreq[i]
    return analyses
