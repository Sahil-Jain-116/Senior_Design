set task_dir [file dirname [file normalize [info script]]]
cd $task_dir
read_verilog uart_bridge.v
read_xdc uart_bridge.xdc
synth_design -top uart_bridge -part xc7s50csga324-1
opt_design
place_design
route_design
report_drc -file drc.rpt
report_timing_summary -file timing.rpt
report_io -file io.rpt
write_checkpoint -force uart_bridge.dcp
write_bitstream -force uart_bridge.bit
