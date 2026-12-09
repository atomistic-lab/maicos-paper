# VMDSCRSIZE="2048 2048" vmd -dispdev text -e render.tcl -args <sideways|front>
# (display resize aborts the script in text mode; the size has to come from VMDSCRSIZE)
set view [lindex $argv 0]
source $view-state.vmd
axes location off
render TachyonInternal $view.tga
quit
