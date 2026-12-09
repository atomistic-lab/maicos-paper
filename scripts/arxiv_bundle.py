#!/usr/bin/env python3
"""Assemble the arXiv upload of the manuscript with the SI appended as PDF.

Run via ``make arxiv``, which first builds the documents without review marks.
The script writes into ``arxiv/``:

- ``src/``: the flat upload folder (no ``../`` paths) with
  * all ``.tex`` files the manuscript inputs, stripped of comments,
  * the figures it includes,
  * ``manuscript.bbl`` (from the build without review marks),
  * ``supplemental_info.pdf`` (the SI without review marks),
  * ``si-labels.tex`` (the SI labels; arXiv deletes ``.aux`` files, so xr cannot work);
- ``arxiv.tar.gz``: ``src/`` packed for upload;
- ``manuscript.pdf``: a test build of ``src/`` with pdflatex only, as on arXiv;
- ``abstract.txt``: the abstract as plain text for the arXiv metadata form.

``manuscript.tex`` is prefixed with ``\\def\\hidemarks{}`` (no review marks) and
``\\def\\withsi{}`` (append the SI).
"""

import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
MS_DIR = ROOT / "manuscript"
SI_DIR = ROOT / "si"
OUT = ROOT / "arxiv"
SRC = OUT / "src"

MAIN = "manuscript"
SI_PDF = SI_DIR / "supplemental_info-nomarks.pdf"
SI_AUX = SI_DIR / "supplemental_info-nomarks.aux"
BBL = MS_DIR / f"{MAIN}-nomarks.bbl"

GRAPHICS_EXT = (".pdf", ".png", ".jpg", ".jpeg")
REVIEW_MARKS = re.compile(r"\\(task|note|chkerr|chkimp|hl|placeholder)\{")


def strip_comments(text):
    """Remove TeX comments, keeping verbatim environments untouched.

    Lines that hold only a comment are dropped. A comment after text is reduced to a
    bare ``%``, which keeps the end of the line from producing a space.
    """
    out = []
    in_verbatim = False
    for line in text.splitlines():
        if re.search(r"\\begin\{verbatim\*?\}", line):
            in_verbatim = True
        if in_verbatim:
            out.append(line)
            if re.search(r"\\end\{verbatim\*?\}", line):
                in_verbatim = False
            continue
        # A % is a comment unless preceded by an odd number of backslashes
        match = re.search(r"(?<!\\)(?:\\\\)*%", line)
        if match is None:
            out.append(line)
            continue
        code = line[: match.end() - 1]
        if code.strip():
            out.append(code + "%")
        # else: comment-only line, dropped
    return "\n".join(out) + "\n"


def find_inputs(tex):
    """Return the files named in \\input and \\include."""
    return re.findall(r"\\(?:input|include)\{([^}]+)\}", tex)


def find_graphics(tex):
    """Return the files named in \\includegraphics."""
    return re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", tex)


def resolve_graphic(name):
    """Return the path of a graphic relative to the manuscript folder."""
    path = MS_DIR / name
    if path.suffix.lower() in GRAPHICS_EXT and path.is_file():
        return Path(name)
    for ext in GRAPHICS_EXT:
        if path.with_suffix(path.suffix + ext).is_file():
            return Path(name + ext)
    sys.exit(f"arxiv: figure {name} not found in {MS_DIR}")


def require(path):
    """Exit with a hint when a build product is missing."""
    if not path.is_file():
        sys.exit(f"arxiv: {path.relative_to(ROOT)} missing, run `make nomarks` first")


def collect_tex(name, seen):
    """Copy a .tex file and, recursively, the files it inputs into SRC."""
    rel = Path(name if name.endswith(".tex") else name + ".tex")
    if rel in seen:
        return
    if ".." in rel.parts:
        sys.exit(f"arxiv: {rel} lies outside the manuscript folder")
    seen.add(rel)
    tex = (MS_DIR / rel).read_text(encoding="utf-8")
    stripped = strip_comments(tex)

    marks = sorted({m.group(0) for m in REVIEW_MARKS.finditer(stripped)})
    if marks:
        print(f"arxiv: WARNING: review marks left in {rel}: {', '.join(marks)}")
        print("       They are hidden in the PDF but visible in the arXiv source.")

    if rel == Path(f"{MAIN}.tex"):
        stripped = (
            "\\def\\hidemarks{}\n\\def\\withsi{}\n"
            + stripped.replace("../si/", "").replace("../references/", "")
        )
    for graphic in find_graphics(stripped):
        if graphic.startswith("\\"):  # a macro such as \sipdf, bundled separately
            continue
        target = resolve_graphic(graphic)
        (SRC / target).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(MS_DIR / target, SRC / target)

    (SRC / rel).parent.mkdir(parents=True, exist_ok=True)
    (SRC / rel).write_text(stripped, encoding="utf-8")
    for child in find_inputs(stripped):
        collect_tex(child, seen)


def write_abstract(tex):
    """Write the abstract as plain text (math stays as $...$) for the arXiv form."""
    match = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", tex, re.S)
    if match is None:
        print("arxiv: WARNING: no abstract found")
        return
    text = " ".join(strip_comments(match.group(1)).split())
    text = text.replace("---", "\u2014").replace("--", "\u2013").replace("~", " ")
    (OUT / "abstract.txt").write_text(text + "\n", encoding="utf-8")
    if "\\" in re.sub(r"\$[^$]*\$", "", text):
        print("arxiv: WARNING: abstract.txt contains TeX commands outside math")
    if len(text) > 1920:
        print(f"arxiv: WARNING: abstract has {len(text)} characters, arXiv allows 1920")
    else:
        print(f"arxiv: abstract.txt has {len(text)} characters (arXiv allows 1920)")


def test_build():
    """Compile a copy of SRC like arXiv: pdflatex only, no BibTeX, no .aux kept."""
    with tempfile.TemporaryDirectory() as tmp:
        build = Path(tmp) / "src"
        shutil.copytree(SRC, build)
        for _ in range(3):
            result = subprocess.run(
                ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", MAIN],
                cwd=build,
                capture_output=True,
                text=True,
            )
            if result.returncode != 0:
                print(result.stdout[-3000:])
                sys.exit("arxiv: test build failed")
        log = (build / f"{MAIN}.log").read_text(encoding="latin-1")
        shutil.copy2(build / f"{MAIN}.pdf", OUT / f"{MAIN}.pdf")
    problems = re.findall(
        r"^(?:LaTeX|Package \w+) Warning: (?:Reference|Citation|There were undefined"
        r"|Label\(s\) may have changed|No file).*$",
        log,
        re.M,
    )
    for line in problems:
        print(f"arxiv: WARNING: {line}")
    if not problems:
        print("arxiv: test build clean (no undefined references or citations)")


def main():
    """Assemble, pack and test the arXiv upload."""
    for path in (SI_PDF, SI_AUX, BBL):
        require(path)

    if SRC.exists():
        shutil.rmtree(SRC)
    SRC.mkdir(parents=True)

    collect_tex(MAIN, set())
    shutil.copy2(BBL, SRC / f"{MAIN}.bbl")
    shutil.copy2(SI_PDF, SRC / "supplemental_info.pdf")
    labels = [
        line
        for line in SI_AUX.read_text(encoding="utf-8").splitlines()
        if re.match(r"\\newlabel\{[^}]*\}\{\{", line)
    ]
    (SRC / "si-labels.tex").write_text("\n".join(labels) + "\n", encoding="utf-8")

    leftover = [
        f"{p.relative_to(SRC)}: {line.strip()}"
        for p in SRC.rglob("*.tex")
        for line in p.read_text(encoding="utf-8").splitlines()
        if "../" in line
    ]
    if leftover:
        sys.exit("arxiv: paths outside the upload folder:\n  " + "\n  ".join(leftover))

    write_abstract((MS_DIR / f"{MAIN}.tex").read_text(encoding="utf-8"))

    tarball = OUT / "arxiv.tar.gz"
    with tarfile.open(tarball, "w:gz") as tar:
        for path in sorted(SRC.rglob("*")):
            if path.is_file():
                tar.add(path, arcname=path.relative_to(SRC))
    size = tarball.stat().st_size / 2**20
    print(f"arxiv: wrote {tarball.relative_to(ROOT)} ({size:.1f} MiB)")

    test_build()


if __name__ == "__main__":
    main()
