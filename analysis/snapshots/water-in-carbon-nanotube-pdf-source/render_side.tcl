# VMDSCRSIZE="2048 1024" vmd -dispdev text -e render_side.tcl -args <segment 0|1|2>
# (display resize aborts the script in text mode; the size has to come from VMDSCRSIZE)
# Water of the (7,7) tube only (SI; the carbon representations of the old state select nothing),
# side view of one third of the 152.49 A box: molecules whose oxygen lies in the segment, view
# centred on it.
set seg [lindex $argv 0]
set L 152.4897
set a [expr {$seg * $L / 3}]
set b [expr {($seg + 1) * $L / 3}]
cd r7
source ../side-state.vmd
axes location off
mol modselect 0 top "resname SOL and same residue as (name OW and z >= $a and z < $b)"
molinfo top set center_matrix [list [list {1 0 0 -15.0} {0 1 0 -15.0} [list 0 0 1 [expr {-($a + $b) / 2}]] {0 0 0 1}]]
render TachyonInternal seg$seg.tga
quit
