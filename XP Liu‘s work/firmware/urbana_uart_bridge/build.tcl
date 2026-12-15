set source_dir [file dirname [file normalize [info script]]]
if {[llength $argv] != 2} { error "Usage: build.tcl MODE OUTPUT_DIRECTORY" }
set mode [lindex $argv 0]
if {$mode ni {bridge loopback}} { error "Invalid mode: $mode" }
set output_dir [file normalize [lindex $argv 1]]
file mkdir $output_dir
cd $output_dir
read_verilog [file join $source_dir $mode.v]
synth_design -top $mode -part xc7s50csga324-1
# Official Urbana USB-UART and PMODA assignments; signals use 3.3 V logic.
set_property -dict {PACKAGE_PIN B16 IOSTANDARD LVCMOS33} [get_ports pc_tx]
set_property -dict {PACKAGE_PIN A16 IOSTANDARD LVCMOS33} [get_ports pc_rx]
set_property -dict {PACKAGE_PIN F14 IOSTANDARD LVCMOS33} [get_ports board_rx]
set_property PULLUP true [get_ports pc_tx]
if {$mode eq "bridge"} {
    set_property -dict {PACKAGE_PIN F15 IOSTANDARD LVCMOS33 PULLUP true} [get_ports board_tx]
    set_max_delay 100 -from [get_ports pc_tx] -to [get_ports board_rx]
    set_max_delay 100 -from [get_ports board_tx] -to [get_ports pc_rx]
} else {
    set_max_delay 100 -from [get_ports pc_tx] -to [get_ports pc_rx]
}
set_property DRIVE 4 [get_ports {pc_rx board_rx}]
set_property SLEW SLOW [get_ports {pc_rx board_rx}]
set_property CFGBVS VCCO [current_design]
set_property CONFIG_VOLTAGE 3.3 [current_design]
set_property BITSTREAM.CONFIG.UNUSEDPIN Pullnone [current_design]
opt_design
place_design
route_design
report_drc -file drc.rpt
report_timing_summary -file timing.rpt
report_io -file io.rpt
write_checkpoint -force $mode.dcp
write_bitstream -force $mode.bit
