`timescale 1ns/1ps

module state_tb;

reg clk = 0;
always #5 clk = ~clk;

reg nreset = 0;
reg data_v_i = 0;

reg [127:0] data_i = 0;
reg [127:0] key_i = 0;

wire gv, tv;
wire [127:0] go, to;
wire [267:0] gs, ts;

gold_probe gold (
    .clk(clk),
    .nreset(nreset),
    .data_v_i(data_v_i),
    .data_i(data_i),
    .key_i(key_i),
    .res_v_o(gv),
    .res_o(go),
    .state_probe(gs)
);

gate_probe gate (
    .clk(clk),
    .nreset(nreset),
    .data_v_i(data_v_i),
    .data_i(data_i),
    .key_i(key_i),
    .res_v_o(tv),
    .res_o(to),
    .state_probe(ts)
);

task sample_state;
begin
    if (gv !== tv)
        $fatal(1, "Valid mismatch");

    if (gv && go !== to)
        $fatal(1, "Ciphertext mismatch");

    $display("STATE %b %b", gs, ts);
end
endtask

integer i, j;

initial begin
    repeat (3) @(negedge clk);
    nreset = 1;

    for (i = 0; i < 16; i = i + 1) begin

        data_i = {
            $random, $random, $random, $random
        };

        key_i = {
            $random, $random, $random, $random
        };

        data_v_i = 1;

        @(negedge clk);
        data_v_i = 0;
        sample_state;

        for (j = 0; j < 10; j = j + 1) begin
            @(negedge clk);
            sample_state;
        end

        @(negedge clk);

    end

    $display("STATE SIGNATURE GENERATION PASS");
    $finish;
end

endmodule
