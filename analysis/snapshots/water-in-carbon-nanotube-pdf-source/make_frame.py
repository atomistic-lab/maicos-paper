"""Last frames (t = 1000 ns) of the (7,7), (10,10) and (20,20) tubes.

Taken from raw_data/water-in-carbon-nanotube-pdf: whole water molecules wrapped into
the box by centre of mass, tube axis at the box centre in x, y. Written to
r<n>/snapshot.gro.
"""

import os
import sys

import MDAnalysis as mda

for n in sys.argv[1:] or ["7", "10", "20"]:
    run = f"../../../raw_data/water-in-carbon-nanotube-pdf/r{n}"
    u = mda.Universe(f"{run}/run.tpr", f"{run}/run.gro")
    L = u.dimensions[:3]
    u.atoms.unwrap(compound="fragments")
    cnt = u.select_atoms("resname CNT")
    u.atoms.translate(
        [
            L[0] / 2 - cnt.positions[:, 0].mean(),
            L[1] / 2 - cnt.positions[:, 1].mean(),
            0,
        ]
    )
    u.atoms.wrap(compound="residues", center="com")
    os.makedirs(f"r{n}", exist_ok=True)
    u.atoms.write(f"r{n}/snapshot.gro")
    print(f"r{n}: box {L}, {u.select_atoms('resname SOL').n_residues} waters")
