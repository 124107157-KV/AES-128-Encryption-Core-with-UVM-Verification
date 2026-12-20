`timescale 1ns/1ps

module scan_tb;

    localparam N = 268;

    reg clk = 0;
    always #25 clk = ~clk;

    reg nreset = 1;
    reg data_v_i = 0;

    reg [127:0] data_i = 0;
    reg [127:0] key_i = 0;

    reg scan_enable = 1;
    reg scan_in = 0;

    wire scan_out;
    wire res_v_o;
    wire [127:0] res_o;

    aes_scan dut (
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

    reg [N-1:0] expected = {N{1'bx}};

    integer shifts = 0;
    integer checks = 0;
    integer seed = 128;

    task automatic shift(input reg value);

        @(negedge clk);

        scan_in = value;

        @(posedge clk);

        expected = {expected[N-2:0], value};

        #1;

        shifts++;

        if (!$isunknown(expected[N-1])) begin

            if (scan_out !== expected[N-1])
                $fatal(
                    1,
                    "Scan mismatch at shift %0d",
                    shifts
                );

            checks++;

        end

    endtask

    initial begin

        // Flush unknown initial state.
        repeat (N) shift(0);

        $display("SCAN ZERO FILL PASS");

        repeat (N) shift(1);

        $display("SCAN ONE FILL PASS");

        repeat (N) shift(0);

        // Walking one.
        shift(1);
        repeat (N) shift(0);

        $display("SCAN WALKING ONE PASS");

        repeat (N) shift(1);

        // Walking zero.
        shift(0);
        repeat (N) shift(1);

        $display("SCAN WALKING ZERO PASS");

        // Alternating patterns.
        repeat (N) begin
            shift(0);
            shift(1);
        end

        $display("SCAN ALTERNATING PATTERN PASS");

        // Deterministic pseudorandom scan data.
        repeat (4*N)
            shift($random(seed) & 1);

        repeat (N) shift(0);

        $display("SCAN RANDOM PATTERN PASS");

        // Verify scan mode overrides synchronous reset.
        @(negedge clk);
        nreset = 0;

        repeat (N) shift(1);
        repeat (N) shift(0);

        $display("SCAN RESET OVERRIDE PASS");

        $display("Scan shifts: %0d", shifts);
        $display("Scan comparisons: %0d", checks);

        $display("FULL 268-BIT SCAN CHAIN PASS");

        $finish;

    end

    initial begin
        #2000000;
        $fatal(1, "Scan watchdog timeout");
    end

endmodule
