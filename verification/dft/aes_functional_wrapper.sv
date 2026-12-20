module aes (
    input wire clk,
    input wire nreset,
    input wire data_v_i,
    input wire [127:0] data_i,
    input wire [127:0] key_i,
    output wire res_v_o,
    output wire [127:0] res_o
);

    aes_scan dut (
        .clk(clk),
        .nreset(nreset),
        .data_v_i(data_v_i),
        .data_i(data_i),
        .key_i(key_i),
        .res_v_o(res_v_o),
        .res_o(res_o),
        .scan_enable(1'b0),
        .scan_in(1'b0),
        .scan_out()
    );

endmodule
