// FTDI-relative UART naming: pc_tx enters the FPGA; pc_rx returns to the PC.
module bridge (
    input wire pc_tx,
    output wire pc_rx,
    output wire board_rx,
    input wire board_tx
);
    assign board_rx = pc_tx;
    assign pc_rx = board_tx;
endmodule
