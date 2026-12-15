// Test the PC/FTDI/FPGA path before connecting the mainboard.
module loopback (
    input wire pc_tx,
    output wire pc_rx,
    output wire board_rx
);
    assign pc_rx = pc_tx;
    assign board_rx = 1'b1;
endmodule
