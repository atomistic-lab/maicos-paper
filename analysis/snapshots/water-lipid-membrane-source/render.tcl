# VMDSCRSIZE="2000 2000" vmd -dispdev text -e render.tcl
# (display resize aborts the script in text mode; the size has to come from VMDSCRSIZE)
source maicos-state.vmd
axes location off
render TachyonInternal render.tga
quit
