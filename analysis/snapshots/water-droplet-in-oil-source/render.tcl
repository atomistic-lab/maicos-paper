# VMDSCRSIZE="2000 2000" vmd -dispdev text -e render.tcl
# (display resize aborts the script in text mode; the size has to come from VMDSCRSIZE)
# The state's AO lights (aoambient 0.8, aodirect 0.3) are used unchanged: rendered here, the water
# matches the other snapshots (mean oxygen red 170 vs 170-175), while the old published
# water-droplet-in-oil.jpg was 0.7x darker.
source maicos-state.vmd
render TachyonInternal render.tga
quit
