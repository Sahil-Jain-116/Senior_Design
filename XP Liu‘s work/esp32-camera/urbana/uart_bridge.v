// Transparent UART bridge. UART_TXD/RXD names on Urbana are FTDI-relative.
module uart_bridge (
    input  wire pc_tx,
    output wire pc_rx,
    output wire cam_rx,
    input  wire cam_tx
);
    assign cam_rx = pc_tx;
    assign pc_rx = cam_tx;
endmodule
