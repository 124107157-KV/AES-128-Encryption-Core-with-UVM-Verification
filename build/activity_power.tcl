set root $::env(AES_RUN_DIR)
set pvt $::env(AES_PVT)
set rc $::env(AES_RC)

set libs [glob -nocomplain \
    "$::env(AES_CELL_LIB_DIR)/sky130_fd_sc_hd__${pvt}.lib*"]

if {[llength $libs] != 1} {
    error "Expected exactly one Liberty file"
}

read_liberty [lindex $libs 0]

read_verilog "$root/nl/aes.nl.v"
link_design aes

read_sdc "$root/sdc/aes.sdc"
read_spef "$root/spef/$rc/aes.$rc.spef"

set_propagated_clock [all_clocks]

puts "===== CORNER: ${rc}_${pvt} ====="

puts "===== DEFAULT ACTIVITY POWER ====="

report_power -digits 6

puts "===== VCD ACTIVITY ANNOTATION ====="

read_vcd \
    -scope aes_power_tb/dut \
    "$::env(AES_POWER_DIR)/aes_activity.vcd.gz"

report_activity_annotation

puts "===== ACTIVITY-BASED POWER ====="

report_power -digits 6

puts "ACTIVITY POWER ANALYSIS COMPLETE"

exit
