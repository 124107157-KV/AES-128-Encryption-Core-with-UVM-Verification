`timescale 1ns/1ps

module aes_kat;

    reg clk = 0;
    always #25 clk = ~clk;

    reg nreset = 0;
    reg data_v_i = 0;
    reg [127:0] data_i = 0;
    reg [127:0] key_i = 0;

    wire res_v_o;
    wire [127:0] res_o;

    aes dut (
        .clk(clk),
        .nreset(nreset),
        .data_v_i(data_v_i),
        .data_i(data_i),
        .key_i(key_i),
        .res_v_o(res_v_o),
        .res_o(res_o)
    );

    integer fd, count, cycles;
    reg [127:0] data, key, expected;

    initial begin

        $dumpfile("build/aes_kat.vcd");

        $dumpvars(1, aes_kat);

        count = 0;

        repeat (4) @(negedge clk);
        nreset = 1;

        fd = $fopen("verification/vectors.txt", "r");

        if (fd == 0)
            $fatal(1, "Cannot open vectors");

        while ($fscanf(fd, "%h %h %h",
                       data, key, expected) == 3) begin

            @(negedge clk);

            if (res_v_o !== 1'b0)
                $fatal(1, "Unexpected output valid");

            data_i = data;
            key_i = key;
            data_v_i = 1;

            @(negedge clk);
            data_v_i = 0;

            cycles = 0;

            while (res_v_o !== 1'b1 && cycles < 20) begin
                @(negedge clk);
                cycles = cycles + 1;
            end

            if (cycles != 10)
                $fatal(1, "Invalid latency: %0d", cycles);

            if (res_o !== expected)
                $fatal(1,
                    "AES mismatch: got=%h expected=%h",
                    res_o, expected);

            @(negedge clk);

            if (res_v_o !== 1'b0)
                $fatal(1, "Output valid must pulse once");

            count = count + 1;
        end

        $fclose(fd);

        if (count != 130)
            $fatal(1, "Incorrect vector count");

        // Reset during an active encryption.
        @(negedge clk);
        data_v_i = 1;

        @(negedge clk);
        data_v_i = 0;

        repeat (3) @(negedge clk);

        nreset = 0;

        repeat (2) @(negedge clk);

        nreset = 1;

        repeat (12) begin
            @(negedge clk);
            if (res_v_o !== 1'b0)
                $fatal(1, "Unexpected result after reset");
        end

        $display("RESET ABORT PASS");
        $display("AES KAT PASS: %0d vectors", count);

        $finish;
    end

    initial begin
        #2000000;
        $fatal(1, "Watchdog timeout");
    end

endmodule
