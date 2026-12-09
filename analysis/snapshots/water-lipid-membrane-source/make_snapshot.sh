#!/bin/bash
# Snapshot of the last frame (1000 ns) of the equilibrium run of raw_data/water-lipid-membrane.
set -e
cd "$(dirname "$0")"
PY=../../../.venv/bin/python
$PY make_frame.py
VMDSCRSIZE="2000 2000" vmd -dispdev text -e render.tcl > render.log 2>&1
$PY crop.py
rm render.tga render.log
