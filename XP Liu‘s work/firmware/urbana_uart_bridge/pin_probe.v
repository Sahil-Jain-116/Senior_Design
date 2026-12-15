// Temporary physical-pin diagnostic. Disconnect mainboard RX before loading.
// UART receive remains connected; both candidate transmit contacts stay high.
module pin_probe (
    output wire tx_primary,
    output wire tx_spare,
    input wire board_tx,
    output wire pc_rx
);
    assign tx_primary = 1'b1;
    assign tx_spare = 1'b1;
    assign pc_rx = board_tx;
endmodule
