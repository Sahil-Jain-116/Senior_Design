if {[llength $argv] != 1} { error "Usage: program.tcl BITSTREAM" }
set bitfile [file normalize [lindex $argv 0]]
if {![file exists $bitfile]} { error "Bitstream does not exist: $bitfile" }
open_hw_manager
connect_hw_server -url localhost:3121
set targets [get_hw_targets]
if {[llength $targets] != 1} { error "Expected one programming target; found: $targets" }
current_hw_target [lindex $targets 0]
open_hw_target
set devices [get_hw_devices -filter {PART =~ "xc7s50*"}]
if {[llength $devices] != 1} { error "Expected one XC7S50; found: $devices" }
set dev [lindex $devices 0]
current_hw_device $dev
refresh_hw_device $dev
set_property PROGRAM.FILE $bitfile $dev
program_hw_devices $dev
refresh_hw_device $dev
puts "VOLATILE_CONFIGURATION_LOADED: $dev FILE: $bitfile"
set done [get_property REGISTER.CONFIG_STATUS.BIT14_DONE_PIN $dev]
set crc_error [get_property REGISTER.CONFIG_STATUS.BIT00_CRC_ERROR $dev]
puts "CONFIGURATION_STATUS: DONE=$done CRC_ERROR=$crc_error"
if {$done != 1 || $crc_error != 0} { error "FPGA configuration verification failed" }
close_hw_manager
