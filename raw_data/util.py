"""Helpers for the run.ipynb notebooks of all systems: the Jinja templates, and mdp files,
grompp, mdrun and energies (pyedr) of a simulation folder (System).

A notebook in raw_data/<system>/ imports it with

    sys.path.insert(0, str(pathlib.Path("..").resolve()))
    import util
"""

import os
import pathlib
import re
import shlex
import signal
import subprocess
import time

import ase.build
import jinja2
import matplotlib.pyplot as plt
import MDAnalysis as mda
import numpy as np
import pyedr

# Shared templates next to this file (topology/, mdp/)
TEMPLATES = pathlib.Path(__file__).resolve().parent / "templates"

# GROMACS (the simulations ran with 2025.2, CUDA build): setup script sourced before gmx, taken
# from the environment variable GMXRC (e.g. <prefix>/bin/GMXRC; unset: gmx is on the PATH), and
# further mdrun options: one thread-MPI rank, so the run stays on one GPU; no pinning, as other
# runs share the node
GMXRC = os.environ.get("GMXRC")
MDRUN_FLAGS = "-ntmpi 1 -ntomp 8 -pin off"

# Sections of the mdp files (templates mdp/<section>.mdp), after the header
EM_SECTIONS = ["run_control", "constraints", "output_control", "neighbor_searching", "electrostatics", "vdw"]
MD_SECTIONS = [
    "run_control",
    "constraints",
    "comm_removal",
    "output_control",
    "neighbor_searching",
    "electrostatics",
    "vdw",
    "temperature_coupling",
    "pressure_coupling",
    "velocities",
]


def environment(templates=TEMPLATES):
    """Jinja environment for the templates in the folder templates."""
    return jinja2.Environment(
        loader=jinja2.FileSystemLoader(templates),
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
        undefined=jinja2.StrictUndefined,
    )


def universe_from_ase(atoms, resname, atoms_per_residue=1):
    """MDAnalysis Universe (Å) of ASE atoms: atom names and types are the chemical symbols, and
    every atoms_per_residue consecutive atoms form one residue resname."""
    n = len(atoms)
    n_residues = n // atoms_per_residue
    u = mda.Universe.empty(n, n_residues=n_residues, atom_resindex=np.arange(n) // atoms_per_residue, trajectory=True)
    u.add_TopologyAttr("names", atoms.get_chemical_symbols())
    u.add_TopologyAttr("types", atoms.get_chemical_symbols())
    u.add_TopologyAttr("masses", atoms.get_masses())
    u.add_TopologyAttr("resnames", [resname] * n_residues)
    u.add_TopologyAttr("resids", np.arange(1, n_residues + 1))
    u.atoms.positions = atoms.positions
    u.dimensions = [*atoms.cell.lengths(), *atoms.cell.angles()]
    return u


def graphene_sheet(z=0.0, nx=18, ny=10, a=0.246):
    """Rectangular graphene sheet at height z (nm), built with ASE: nx x ny rectangular cells
    (a x sqrt(3) a, 4 carbon atoms) of the graphene lattice with lattice constant a (nm), zigzag
    direction along x; by default 720 atoms in 4.428 x 4.26084 nm. MDAnalysis Universe (Å), one
    residue GRA per atom."""
    cell = ase.build.make_supercell(ase.build.graphene(a=10 * a), [[1, 0, 0], [1, 2, 0], [0, 0, 1]])
    sheet = cell.repeat((nx, ny, 1))
    sheet.translate([0, 0, 10 * z])
    return universe_from_ase(sheet, "GRA")


def nanotube_radius(n, m, bond=0.142):
    """Radius (nm) of the carbon centres of an (n, m) carbon nanotube with C–C bond length bond (nm)."""
    return np.sqrt(3) * bond * np.sqrt(n**2 + n * m + m**2) / (2 * np.pi)


def carbon_nanotube(n, m, cells, side, bond=0.142):
    """(n, m) carbon nanotube of cells unit cells along z, built with ASE (C–C bond length bond, nm),
    with its axis in the middle of a square box of side side (nm); the box height is the tube length
    (a periodic tube). MDAnalysis Universe (Å), one residue CNT per atom."""
    tube = ase.build.nanotube(n, m, length=cells, bond=10 * bond)
    tube.positions[:, :2] -= tube.positions[:, :2].mean(axis=0)
    tube.translate([5 * side, 5 * side, 0])
    tube.set_cell([10 * side, 10 * side, tube.cell[2, 2]])
    tube.wrap()  # ASE puts some atoms at z = L instead of 0
    return universe_from_ase(tube, "CNT")


def stack(universe, n=2):
    """n copies of universe (rectangular box) stacked along z (box height n times as large), in this
    order. Residues split across the periodic boundary (as in frames of a trajectory) are made whole
    first, by the minimum image to their first atom, so that no residue spans a copy."""
    box = universe.dimensions[:3]
    positions = universe.atoms.positions.astype(np.float64)
    first = np.array([residue.atoms[0].index for residue in universe.residues])[universe.atoms.resindices]
    positions -= box * np.round((positions - positions[first]) / box)
    stacked = mda.Merge(*[universe.atoms] * n)
    lz = box[2]
    stacked.atoms.positions = np.concatenate([positions + [0, 0, k * lz] for k in range(n)])
    stacked.dimensions = [*universe.dimensions[:2], n * lz, *universe.dimensions[3:]]
    stacked.residues.resids = np.arange(1, stacked.residues.n_residues + 1)
    return stacked


def mean(x, n_blocks=10):
    """Mean of x and its standard error from n_blocks block averages."""
    blocks = [b.mean() for b in np.array_split(np.asarray(x), min(n_blocks, len(x)))]
    return np.mean(x), np.std(blocks, ddof=1) / np.sqrt(len(blocks))


class System:
    """One simulation folder: mdp files, grompp, mdrun and the energies of its steps.

    folder: the simulation folder; gmxrc: GROMACS setup script to source first, or None if gmx is
    on the PATH; mdrun_flags: further mdrun options. Both default to GMXRC and MDRUN_FLAGS above.
    md_flags: mdrun options for the MD steps only, not the minimisations (e.g. "-bonded gpu",
    which needs a dynamical integrator).
    """

    def __init__(self, folder, gmxrc=GMXRC, mdrun_flags=MDRUN_FLAGS, md_flags=""):
        self.folder = pathlib.Path(folder)
        self.gmxrc = gmxrc
        self.mdrun_flags = shlex.split(mdrun_flags)
        self.md_flags = shlex.split(md_flags)

    def command(self, args):
        """Shell command that runs gmx with args (exec: the process becomes gmx)."""
        gmx = f"exec gmx -quiet {shlex.join(args)}"
        return f"source {shlex.quote(str(self.gmxrc))} && {gmx}" if self.gmxrc else gmx

    def gmx(self, *args):
        """Run gmx with args in the folder and return its output (stdout and stderr)."""
        result = subprocess.run(
            self.command(args), shell=True, executable="/bin/bash", cwd=self.folder, capture_output=True, text=True
        )
        if result.returncode != 0:
            raise RuntimeError(f"gmx {shlex.join(args)} failed in {self.folder}:\n{result.stderr[-3000:]}")
        return result.stdout + result.stderr

    def write_inputs(self, universe, topology, groups=None):
        """Write the start structure input.gro (from the MDAnalysis universe), the topology
        topol.top (text) and index.ndx (System, one group per residue name and the groups name ->
        MDAnalysis selection), unless input.gro exists."""
        self.folder.mkdir(parents=True, exist_ok=True)
        if (self.folder / "input.gro").exists():
            print(f"{self.folder.name}: input.gro exists, not touched")
            return
        universe.atoms.write(str(self.folder / "input.gro"))
        (self.folder / "topol.top").write_text(topology)
        u = mda.Universe(str(self.folder / "input.gro"))
        with mda.selections.gromacs.SelectionWriter(str(self.folder / "index.ndx")) as ndx:
            ndx.write(u.atoms, name="System")
            for resname in dict.fromkeys(u.residues.resnames):
                ndx.write(u.select_atoms(f"resname {resname}"), name=resname)
            for name, selection in (groups or {}).items():
                ndx.write(u.select_atoms(selection), name=name)
        print(f"{self.folder.name}: input.gro, topol.top, index.ndx")

    def write_mdp(self, env, name, sections, **parameters):
        """Write name.mdp from the header and the section templates (of the Jinja environment
        env), rendered with parameters. Nothing is written if name.tpr exists."""
        if (self.folder / f"{name}.tpr").exists():
            return
        text = "".join(env.get_template(f"mdp/{s}.mdp").render(**parameters) for s in ["header", *sections])
        (self.folder / f"{name}.mdp").write_text(text.rstrip("\n") + "\n")

    def extend(self, name, ns):
        """Extend step name by ns (its tpr); running it again continues from its checkpoint."""
        self.gmx("convert-tpr", "-s", f"{name}.tpr", "-extend", str(1000 * ns), "-o", f"{name}.tpr")
        print(f"{self.folder.name} {name}: extended by {ns} ns")

    def grompp(self, name, start, checkpoint=None, reference=None):
        """grompp name.mdp (once: an existing name.tpr is kept), with the start structure start
        and, optionally, the checkpoint of the previous step and the reference positions of
        position restraints (grompp -r)."""
        if (self.folder / f"{name}.tpr").exists():
            print(f"{self.folder.name} {name}: {name}.tpr exists, not touched")
            return
        args = ["grompp", "-f", f"{name}.mdp", "-c", start, "-p", "topol.top", "-n", "index.ndx"]
        args += ["-o", name, "-po", f"{name}_mdout"] + (["-t", checkpoint] if checkpoint else [])
        args += ["-r", reference] if reference else []
        # warnings and notes: from their first line up to the next empty line
        messages, block = [], False
        for line in self.gmx(*args).splitlines():
            block = line.startswith(("WARNING", "NOTE")) or (block and line != "")
            if block:
                messages.append(line.strip())
        print(f"{self.folder.name} {name}: {name}.tpr", *messages)

    def minimisation(self, name):
        """Whether step name is an energy minimisation (integrator steep in name.mdp)."""
        return re.search(r"^\s*integrator\s*=\s*steep", (self.folder / f"{name}.mdp").read_text(), re.M) is not None

    def finished(self, name):
        """Whether step name is complete: a minimisation has written name.gro, an MD run has a
        checkpoint at the nsteps of its tpr."""
        if not (self.folder / f"{name}.tpr").exists():
            return False
        tpr = self.gmx("dump", "-s", f"{name}.tpr")
        if re.search(r"^\s*integrator\s*=\s*steep", tpr, re.M):
            return (self.folder / f"{name}.gro").exists()
        if not (self.folder / f"{name}.cpt").exists():
            return False
        nsteps = re.search(r"^\s*nsteps\s*=\s*(\d+)", tpr, re.M).group(1)
        step = re.search(r"^\s*step\s*=\s*(\d+)", self.gmx("dump", "-cp", f"{name}.cpt"), re.M)
        return step is not None and step.group(1) == nsteps

    def progress(self, name):
        """Progress of a running step from the end of its log file: simulated time, or the step of
        a minimisation."""
        log = self.folder / f"{name}.log"
        if not log.exists():
            return "starting"
        with open(log, "rb") as f:
            f.seek(max(0, log.stat().st_size - 20000))
            lines = f.read().decode(errors="ignore").splitlines()
        minimisation = self.minimisation(name)
        for i in range(len(lines) - 2, -1, -1):
            if lines[i].split() == ["Step", "Time"]:
                step, t = lines[i + 1].split()[:2]
                return f"step {step}" if minimisation else f"{float(t) / 1000:g} ns"
        return "started"

    def run(self, name):
        """Run step name with gmx mdrun and wait for it (mdrun output: name.out). An interrupted
        run continues from name.cpt, a finished step is skipped. Interrupting the cell stops
        mdrun, which then writes a checkpoint."""
        if self.finished(name):
            print(f"{self.folder.name} {name}: finished")
            return
        args = ["mdrun", "-deffnm", name, *self.mdrun_flags, *([] if self.minimisation(name) else self.md_flags)]
        if (self.folder / f"{name}.cpt").exists():
            args += ["-cpi", f"{name}.cpt"]
        with open(self.folder / f"{name}.out", "a") as out:
            mdrun = subprocess.Popen(
                self.command(args), shell=True, executable="/bin/bash", cwd=self.folder, stdout=out, stderr=out
            )
            try:
                while mdrun.poll() is None:
                    print(f"{self.folder.name} {name}: {self.progress(name)}", end="     \r", flush=True)
                    for _ in range(15):  # progress every 15 s, end within 1 s
                        if mdrun.poll() is not None:
                            break
                        time.sleep(1)
            except KeyboardInterrupt:
                mdrun.send_signal(signal.SIGINT)  # mdrun stops at the next step and checkpoints
                mdrun.wait()
                raise
        print()
        if not self.finished(name):
            raise RuntimeError(f"{self.folder.name} {name} did not finish, see {self.folder / name}.out and .log")
        speed = re.findall(r"^Performance:\s+(\S+)", (self.folder / f"{name}.log").read_text(), re.M)
        print(f"{self.folder.name} {name}: finished" + (f" ({speed[-1]} ns/day)" if speed else ""))

    def energy(self, name):
        """Energy terms of step name (pyedr): term -> array; "Time" in ps."""
        return pyedr.edr_to_dict(str(self.folder / f"{name}.edr"))

    def plot(self, name, term, unit, ax=None, label=None):
        """Plot an energy term of step name against time into ax (a new figure if None) and
        return ax."""
        if ax is None:
            ax = plt.subplots(figsize=(6, 2.5))[1]
        e = self.energy(name)
        ax.plot(e["Time"] / 1000, e[term], lw=0.5, label=label or self.folder.name)
        ax.set(xlabel="t / ns", ylabel=f"{term} / {unit}", title=name)
        return ax
