"""Last frame (t = 1000 ns) of the equilibrium run r40-acc0.

Taken from raw_data/water-in-carbon-nanotube, with whole water molecules wrapped into
the box by centre of mass. The (40,40) box is 51.65 A long; N_IMAGES periodic images
are stacked along the tube axis.
"""

import sys

import MDAnalysis as mda

N_IMAGES = int(sys.argv[1]) if len(sys.argv) > 1 else 3
RUN = "../../../raw_data/water-in-carbon-nanotube/r40-acc0"
u = mda.Universe(f"{RUN}/run.tpr", f"{RUN}/run.gro")
L = u.dimensions[:3].copy()

u.atoms.unwrap(compound="fragments")
u.atoms.wrap(compound="residues", center="com")

images = []
for i in range(N_IMAGES):
    image = mda.Merge(u.atoms)
    image.atoms.translate([0, 0, i * L[2]])
    images.append(image.atoms)
s = mda.Merge(*images)
s.dimensions = [L[0], L[1], N_IMAGES * L[2], 90, 90, 90]
print(f"box {s.dimensions[:3]}, {s.select_atoms('resname SOL').n_residues} waters")
s.atoms.write("snapshot.gro")
