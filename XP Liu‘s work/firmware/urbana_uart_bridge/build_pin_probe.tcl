set source_dir [file dirname [file normalize [info script]]]
if {[llength $argv] != 1} { error "Usage: build_pin_probe.tcl OUTPUT_DIRECTORY" }
set output_dir [file normalize [lindex $argv 0]]
file mkdir $output_dir
cd $output_dir
read_verilog [file join $source_dir pin_probe.v]
synth_design -top pin_probe -part xc7s50csga324-1
set_property -dict {PACKAGE_PIN F14 IOSTANDARD LVCMOS33} [get_ports tx_primary]
set_property -dict {PACKAGE_PIN H13 IOSTANDARD LVCMOS33} [get_ports tx_spare]
set_property -dict {PACKAGE_PIN F15 IOSTANDARD LVCMOS33 PULLUP true} [get_ports board_tx]
set_property -dict {PACKAGE_PIN A16 IOSTANDARD LVCMOS33} [get_ports pc_rx]
set_property DRIVE 4 [get_ports {tx_primary tx_spare pc_rx}]
set_property SLEW SLOW [get_ports {tx_primary tx_spare pc_rx}]
set_property CFGBVS VCCO [current_design]
set_property CONFIG_VOLTAGE 3.3 [current_design]
set_property BITSTREAM.CONFIG.UNUSEDPIN Pullnone [current_design]
set_max_delay 100 -from [get_ports board_tx] -to [get_ports pc_rx]
opt_design
place_design
route_design
report_drc -file drc.rpt
report_io -file io.rpt
write_bitstream -force pin_probe.bit
