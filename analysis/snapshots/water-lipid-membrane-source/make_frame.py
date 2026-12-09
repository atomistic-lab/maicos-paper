"""Last frame (t = 1000 ns) of the equilibrium run of raw_data/water-lipid-membrane.

EMD run at 330 K, prepared like the old snapshot: water slab in the middle of the box,
the bilayer split across the periodic boundary in z, molecules whole and wrapped by
centre of mass.
"""

import MDAnalysis as mda
import numpy as np

RUN = "../../../raw_data/water-lipid-membrane/EMD"
u = mda.Universe(f"{RUN}/run.tpr", f"{RUN}/run.gro")
L = u.dimensions[:3]

u.atoms.unwrap(compound="fragments")
water = u.select_atoms("resname SOL")

# water slab centre in z via the circular mean of the oxygens
# (the slab crosses the box edge)
theta = 2 * np.pi * water.select_atoms("name OW").positions[:, 2] / L[2]
zc = (
    L[2]
    * (np.arctan2(-np.sin(theta).mean(), -np.cos(theta).mean()) + np.pi)
    / (2 * np.pi)
)
u.atoms.translate([0, 0, L[2] / 2 - zc])
u.atoms.wrap(compound="residues", center="com")

z = water.select_atoms("name OW").positions[:, 2]
p = u.select_atoms("name P8").positions[:, 2]
print(f"box {L}")
z5, z95 = np.percentile(z, [5, 95])
print(f"water OW z: 5-95 % {z5:.1f}-{z95:.1f} A (centre {L[2] / 2:.1f})")
lower, upper = p[p < L[2] / 2].mean(), p[p > L[2] / 2].mean()
print(f"P8 z: lower leaflet {lower:.1f}, upper {upper:.1f} A")
u.atoms.write("snapshot.gro")
