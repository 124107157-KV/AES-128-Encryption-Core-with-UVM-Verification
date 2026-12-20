`timescale 1ns/1ps

module aes_sdf_tb;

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


    string sdf_file;

    realtime last_clk_edge = 0.0;
    realtime observed_delay;
    integer delayed_events = 0;

    initial begin

        if (!$value$plusargs("SDF=%s", sdf_file))
            $fatal(1, "Missing SDF filename");

        $display("SDF FILE: %s", sdf_file);

        $sdf_annotate(sdf_file, dut);

        $display("SDF ANNOTATION REQUESTED");
    end

    always @(posedge clk)
        last_clk_edge = $realtime;

    always @(posedge res_v_o) begin

        if (nreset && $realtime > last_clk_edge) begin

            observed_delay = $realtime - last_clk_edge;
            delayed_events = delayed_events + 1;

            if (delayed_events <= 5)
                $display(
                    "TIMING WITNESS: %0.3f ns",
                    observed_delay
                );
        end
    end


    integer fd, count, cycles;
    reg [127:0] data, key, expected;

    initial begin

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


            $display("VECTOR START: %0d TIME: %0t",
                     count + 1, $time);
            $fflush;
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
            $display("VECTOR PASS: %0d TIME: %0t",
                     count, $time);
            $fflush;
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


        if (delayed_events == 0)
            $fatal(1, "No nonzero delay witness observed");

        $display("DELAYED EVENTS: %0d", delayed_events);
        $display("SDF TIMING REGRESSION PASS");

        $finish;

    end

    initial begin
        #2000000;
        $fatal(1, "Watchdog timeout");
    end


    initial begin
        forever begin
            #500;
            $display("HEARTBEAT: TIME=%0t COMPLETED=%0d",
                     $time, count);
            $fflush;
        end
    end

endmodule
