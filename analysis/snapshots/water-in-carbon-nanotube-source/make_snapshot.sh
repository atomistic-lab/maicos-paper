#!/bin/bash
# Snapshot of the last frame (1000 ns) of the equilibrium run r40-acc0 of
# raw_data/water-in-carbon-nanotube: three periodic images along the tube axis (154.9 A, close to
# the 152.5 A tube of the old snapshot).
set -e
cd "$(dirname "$0")"
PY=../../../.venv/bin/python
$PY make_frame.py 3
for view in sideways front; do
    VMDSCRSIZE="2048 2048" vmd -dispdev text -e render.tcl -args $view > render.log 2>&1
done
$PY compose.py
rm sideways.tga front.tga render.log
