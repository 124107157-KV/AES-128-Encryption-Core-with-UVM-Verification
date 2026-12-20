`timescale 1ns/1ps

module scan_replay_tb;

localparam N = 268;

reg clk = 0;
reg nreset;
reg data_v_i;
reg [127:0] data_i;
reg [127:0] key_i;

reg scan_enable = 1;
reg scan_in = 0;

wire scan_out;
wire res_v_o;
wire [127:0] res_o;

aes_scan dut(
    .clk(clk),
    .nreset(nreset),
    .data_v_i(data_v_i),
    .data_i(data_i),
    .key_i(key_i),
    .res_v_o(res_v_o),
    .res_o(res_o),
    .scan_enable(scan_enable),
    .scan_in(scan_in),
    .scan_out(scan_out)
);

reg [922:0] vectors [0:127];

reg [N-1:0] load_state;
reg [N-1:0] capture_state;

reg expected_valid;
reg [127:0] expected_data;

integer limit = 128;
integer shifts = 0;
integer captures = 0;
integer comparisons = 0;

task automatic tick;
    #5 clk = 1;
    #5 clk = 0;
    #5;
endtask

initial begin

    if ($value$plusargs("LIMIT=%d", limit)) begin
        if (limit < 1 || limit > 128)
            $fatal(1, "Invalid pattern limit");
    end

    $readmemh(
        "build/atpg/scan_replay/vectors.hex",
        vectors
    );

    for (integer p=0; p<limit; p++) begin

        {
            data_i,
            key_i,
            nreset,
            data_v_i,
            load_state,
            capture_state,
            expected_valid,
            expected_data
        } = vectors[p];

        // Load the complete scan state.
        scan_enable = 1;

        for (integer k=N-1; k>=0; k--) begin

            scan_in = load_state[k];

            tick();

            shifts++;

        end

        // Check the combinational response.
        scan_enable = 0;
        scan_in = 0;

        #5;

        if (res_o !== expected_data)
            $fatal(1, "Output data mismatch %0d", p);

        if (res_v_o !== expected_valid)
            $fatal(1, "Output valid mismatch %0d", p);

        comparisons += 129;

        // Capture the next functional state.
        tick();

        captures++;

        // Unload the captured state.
        scan_enable = 1;

        #5;

        for (integer k=N-1; k>=0; k--) begin

            if (scan_out !== capture_state[k])
                $fatal(
                    1,
                    "Scan mismatch pattern=%0d bit=%0d",
                    p, k
                );

            comparisons++;

            scan_in = 0;

            tick();

            shifts++;

        end

        if ((p+1)%16 == 0)
            $display(
                "SCAN REPLAY %0d/%0d PASS",
                p+1, limit
            );

    end

    $display("Patterns replayed: %0d", limit);
    $display("Scan shifts: %0d", shifts);
    $display("Functional captures: %0d", captures);
    $display("Bit comparisons: %0d", comparisons);

    $display("SCAN LOAD CAPTURE UNLOAD PASS");

    $finish;

end

endmodule
