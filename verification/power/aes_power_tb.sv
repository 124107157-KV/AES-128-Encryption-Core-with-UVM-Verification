`timescale 1ns/1ps

module aes_power_tb;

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

    string sdf_file, vcd_file, vectors_file;

    integer fd, count, cycles;

    reg [127:0] data, key, expected;

    initial begin

        if (!$value$plusargs("SDF=%s", sdf_file))
            $fatal(1, "Missing SDF");

        if (!$value$plusargs("VCD=%s", vcd_file))
            $fatal(1, "Missing VCD");

        if (!$value$plusargs("VECTORS=%s", vectors_file))
            $fatal(1, "Missing vectors");

        $sdf_annotate(sdf_file, dut);

        $dumpfile(vcd_file);
        $dumpvars(0, dut);

        count = 0;

        repeat (4) @(negedge clk);
        nreset = 1;

        fd = $fopen(vectors_file, "r");

        if (fd == 0)
            $fatal(1, "Cannot open vectors");

        while ($fscanf(fd, "%h %h %h",
                       data, key, expected) == 3)
        begin

            @(negedge clk);

            if (res_v_o !== 1'b0)
                $fatal(1, "Unexpected valid");

            data_i = data;
            key_i = key;
            data_v_i = 1;

            @(negedge clk);
            data_v_i = 0;

            cycles = 0;

            while (res_v_o !== 1'b1 && cycles < 20)
            begin
                @(negedge clk);
                cycles++;
            end

            if (cycles != 10)
                $fatal(1, "Invalid latency");

            if (res_o !== expected)
                $fatal(1, "Ciphertext mismatch");

            @(negedge clk);

            if (res_v_o !== 1'b0)
                $fatal(1, "Invalid result pulse");

            count++;

            $display("POWER VECTOR PASS: %0d", count);
            $fflush;
        end

        $fclose(fd);

        if (count != 32)
            $fatal(1, "Invalid vector count");

        $display("POWER WORKLOAD PASS: %0d vectors", count);
        $display("SIMULATION DURATION: %0t", $time);

        $finish;
    end

    initial begin
        #2000000;
        $fatal(1, "Watchdog timeout");
    end

endmodule
