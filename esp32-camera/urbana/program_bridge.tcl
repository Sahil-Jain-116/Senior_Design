set task_dir [file dirname [file normalize [info script]]]
open_hw_manager
connect_hw_server -url localhost:3121
open_hw_target
set candidates [get_hw_devices -filter {PART =~ "xc7s50*"}]
if {[llength $candidates] != 1} { error "Expected exactly one XC7S50 device; found: $candidates" }
set target_device [lindex $candidates 0]
current_hw_device $target_device
refresh_hw_device $target_device
set bit_name uart_bridge.bit
if {[llength $argv] > 0} { set bit_name [lindex $argv 0] }
set_property PROGRAM.FILE [file join $task_dir $bit_name] $target_device
program_hw_devices $target_device
refresh_hw_device $target_device
puts "BRIDGE_PROGRAMMED: $target_device FILE: $bit_name"
close_hw_manager
