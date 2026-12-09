"""Utility functions supporting the generation of the figures."""

import os
import pathlib
from typing import Tuple

import matplotlib.transforms as mtransforms
import numpy as np
from maicos import __version__ as maicos_version
from MDAnalysis import __version__ as mda_version
from mpltex.acs import _params as acs_params
from mpltex.general import MPLdecorator

ROOT = os.path.realpath(os.path.dirname(__file__))
TO_KGM3 = 1.66054e-27 * 1e30

# Maximum width of two-column figures in AIP journals (6.69 in)
TEXTWIDTH = 17.0  # cm

print(f"Numpy version: {np.__version__}")
print(f"MAICoS version: {maicos_version}")
print(f"MDAnalysis version: {mda_version}")
print(f"Textwidth set to: {TEXTWIDTH} cm")

CM_TO_INCH = 1 / 2.54

# Shared square panel side (inches) used by every application figure so that all
# figures end up with the same panel size and overall height. It is set by the
# most horizontally constrained figure (the spherical droplet), whose axis labels
# require the largest total horizontal padding (1.8 in). This yields the smallest
# square that fits every figure; the width freed in the less constrained figures
# is absorbed into their inter-panel gaps instead of growing the panels.
FIGSIZE = (TEXTWIDTH * CM_TO_INCH - 1.8) / 3

# Style of all application figures: that of mpltex.acs_decorator, but with the fonts of
# the manuscript (Computer Modern). The mpltex default typesets math in sans-serif with
# upright Euler Greek letters, so that symbols such as rho_m or epsilon_z in the figures
# would differ from those in the text and captions.
figure_style = MPLdecorator(
    {
        **acs_params,
        "font.family": "serif",
        "font.serif": ["Computer Modern Roman"],
        "text.latex.preamble": r"\usepackage{siunitx}\sisetup{detect-all}",
    }
)

# Creating the figure folders in main and si
for folder in ["si", "main"]:
    path = os.path.join(ROOT, "..", folder, "figures")
    try:
        os.mkdir(path)
    except OSError:
        pass


def data_directories(project_name: str) -> Tuple[pathlib.Path, pathlib.Path]:
    """Return raw and processed data data_directories for the given project_name."""
    raw = os.path.join(ROOT, "..", "raw_data", project_name)
    processed = os.path.join(ROOT, "..", "processed_data", project_name)

    return pathlib.Path(raw), pathlib.Path(processed)


def reprocess_data(reprocess: bool = False) -> bool:
    """Function to set if raw data should be reprocessd.

    Checks if env variable `REPROCESS_DATA` exists. If yes takes this
    values otherwise the `reprocess` value is taken.
    """
    try:
        return os.environ["REPROCESS_DATA"]
    except KeyError:
        return reprocess


def add_subplotlabels(fig, ax, labels, loc="left"):
    """Add a label to each axis of a figure, in its upper left or upper right corner."""
    assert len(ax) == len(labels)
    x, dx = (0.0, 5) if loc == "left" else (1.0, -5)

    for i, subplotlabel in enumerate(labels):
        trans = mtransforms.ScaledTranslation(dx / 72, -5 / 72, fig.dpi_scale_trans)
        ax[i].text(
            x,
            1.0,
            f"({subplotlabel})",
            transform=ax[i].transAxes + trans,
            ha=loc,
            va="top",
            bbox=dict(facecolor="white", alpha=0.8, edgecolor="none", pad=3.0),
        )
