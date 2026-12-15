# Official Urbana constraints and schematic, USB-UART and PMODA.
set_property -dict {PACKAGE_PIN B16 IOSTANDARD LVCMOS33} [get_ports pc_tx]
set_property -dict {PACKAGE_PIN A16 IOSTANDARD LVCMOS33} [get_ports pc_rx]
set_property -dict {PACKAGE_PIN F14 IOSTANDARD LVCMOS33} [get_ports cam_rx]
set_property -dict {PACKAGE_PIN F15 IOSTANDARD LVCMOS33} [get_ports cam_tx]
set_property PULLUP true [get_ports {pc_tx cam_tx}]
set_property DRIVE 4 [get_ports {pc_rx cam_rx}]
set_property SLEW SLOW [get_ports {pc_rx cam_rx}]
set_property CFGBVS VCCO [current_design]
set_property CONFIG_VOLTAGE 3.3 [current_design]
set_property BITSTREAM.CONFIG.UNUSEDPIN Pullnone [current_design]
# Combinational forwarding, with no FPGA sampling clock.
set_max_delay 100 -from [get_ports pc_tx] -to [get_ports cam_rx]
set_max_delay 100 -from [get_ports cam_tx] -to [get_ports pc_rx]
