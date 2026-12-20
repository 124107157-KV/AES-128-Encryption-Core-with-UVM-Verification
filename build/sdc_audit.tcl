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

puts "===== CONSTRAINT SANITY CHECK ====="

set result [check_setup -verbose]

puts "CHECK_SETUP_RESULT: $result"

puts "===== CLOCKS ====="
report_clock_properties [all_clocks]

puts "===== CLOCK MINIMUM PERIOD ====="
report_clock_min_period

puts "===== INPUT-TO-REGISTER SETUP ====="
report_checks \
    -from [all_inputs] \
    -to [all_registers -data_pins] \
    -path_delay max \
    -group_path_count 3

puts "===== REGISTER-TO-REGISTER SETUP ====="
report_checks \
    -from [all_registers -output_pins] \
    -to [all_registers -data_pins] \
    -path_delay max \
    -group_path_count 3

puts "===== REGISTER-TO-OUTPUT SETUP ====="
report_checks \
    -from [all_registers -output_pins] \
    -to [all_outputs] \
    -path_delay max \
    -group_path_count 3

puts "===== WORST HOLD PATHS ====="
report_checks \
    -path_delay min \
    -group_path_count 5

puts "===== RESET TIMING ====="
report_checks \
    -from [get_ports nreset] \
    -path_delay min_max \
    -group_path_count 3

puts "===== ELECTRICAL VIOLATIONS ====="

report_check_types \
    -max_slew \
    -max_capacitance \
    -max_fanout \
    -violators

puts "===== SETUP AND HOLD SUMMARY ====="

report_worst_slack -max
report_worst_slack -min

report_tns -max
report_tns -min

puts "SDC AUDIT COMPLETE"

exit
