module launch_sync (
    input clk,
    input [263:0] state_a,
    input [263:0] state_b,
    input [127:0] data_i,
    input [127:0] key_i,
    output trigger
);

wire [267:0] next_a, next_b;
wire valid_a, valid_b;

gold_comb a (
    .clk(clk),
    .nreset(1'b1),
    .data_v_i(1'b1),
    .data_i(data_i),
    .key_i(key_i),
    .state_i({4'b0000, state_a}),
    .state_next(next_a),
    .res_v_o(valid_a),
    .res_o()
);

gold_comb b (
    .clk(clk),
    .nreset(1'b1),
    .data_v_i(1'b1),
    .data_i(data_i),
    .key_i(key_i),
    .state_i({4'b0000, state_b}),
    .state_next(next_b),
    .res_v_o(valid_b),
    .res_o()
);

assign trigger =
    (next_a != next_b) ||
    (next_a[267:264] != 4'b0001) ||
    (next_b[267:264] != 4'b0001) ||
    valid_a || valid_b;

endmodule
