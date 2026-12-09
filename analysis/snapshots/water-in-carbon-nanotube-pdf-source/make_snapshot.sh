#!/bin/bash
# Snapshots of the (7,7), (10,10) and (20,20) tubes at the end (1000 ns) of their productions in
# raw_data/water-in-carbon-nanotube-pdf:
# - r<n>/tube-front.jpg: front views for plot_water-in-carbon-nanotube_pdf.ipynb (same scale);
# - ../water-in-carbon-nanotube-pdf-r7.jpg: water of the (7,7) tube without the carbon atoms (SI).
set -e
cd "$(dirname "$0")"
PY=../../../.venv/bin/python
$PY make_frame.py
for n in 7 10 20; do
    VMDSCRSIZE="720 720" vmd -dispdev text -e render_front.tcl -args $n > render.log 2>&1
done
$PY crop_front.py
for seg in 0 1 2; do
    VMDSCRSIZE="2048 1024" vmd -dispdev text -e render_side.tcl -args $seg > render.log 2>&1
done
$PY compose_side.py
rm r7/tube-front.tga r10/tube-front.tga r20/tube-front.tga r7/seg0.tga r7/seg1.tga r7/seg2.tga render.log
