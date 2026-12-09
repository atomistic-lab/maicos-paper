"""Last production frame (t = 1000 ns) of raw_data/water-droplet-in-oil.

Prepared like the old snapshot: molecules whole, droplet centred in the box, molecules
wrapped by centre of mass.
"""

import MDAnalysis as mda
import numpy as np

RUN = "../../../raw_data/water-droplet-in-oil/R2.5nm"
u = mda.Universe(f"{RUN}/run.tpr", f"{RUN}/run.gro")
L = u.dimensions[:3]

u.atoms.unwrap(compound="fragments")
water = u.select_atoms("resname SOL")

# droplet centre via the circular mean of the oxygens
# (robust if the droplet crosses the box edge)
theta = 2 * np.pi * water.select_atoms("name OW").positions / L
centre = (
    L
    * (np.arctan2(-np.sin(theta).mean(0), -np.cos(theta).mean(0)) + np.pi)
    / (2 * np.pi)
)
u.atoms.translate(L / 2 - centre)
u.atoms.wrap(compound="residues", center="com")
u.atoms.translate(L / 2 - water.center_of_mass())  # exact centring after wrapping

r = np.linalg.norm(water.select_atoms("name OW").positions - L / 2, axis=1)
print(f"box {L}, water COM {water.center_of_mass()}")
print(f"OW distance from centre: max {r.max():.1f} A, beyond 35 A: {(r > 35).sum()}")
u.atoms.write("snapshot.gro")
