# VMDSCRSIZE="720 720" vmd -dispdev text -e render_front.tcl -args <7|10|20>
# Front view of r<n>/snapshot.gro with the old front state (carbon in VMD's default cyan, which
# the plot notebook recolors), centred on the tube axis, on a white background. The 720 px window
# gives the pixel size of the old 500 px snapshots (ring of the (10,10) tube 247 px); a larger
# scale instead would push the near end of the tube through the near clipping plane.
set n [lindex $argv 0]
cd r$n
source ../front-state.vmd
axes location off
color Display Background white
set c [list [expr {[molinfo top get a] / 2}] [expr {[molinfo top get b] / 2}] [expr {[molinfo top get c] / 2}]]
molinfo top set center_matrix [list [list [list 1 0 0 [expr {-[lindex $c 0]}]] [list 0 1 0 [expr {-[lindex $c 1]}]] [list 0 0 1 [expr {-[lindex $c 2]}]] {0 0 0 1}]]
molinfo top set global_matrix {{{1 0 0 0} {0 1 0 0} {0 0 1 0} {0 0 0 1}}}
render TachyonInternal tube-front.tga
quit
