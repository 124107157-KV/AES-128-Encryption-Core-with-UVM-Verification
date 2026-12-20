`timescale 1ns/1ps

module scan_cell_tb;

    reg clk = 0;
    reg d = 0;
    reg scan_enable = 0;
    reg scan_in = 0;

    wire q_normal, q_scan;

    sky130_fd_sc_hd__dfxtp_1 normal_ff (
        .CLK(clk),
        .D(d),
        .Q(q_normal)
    );

    sky130_fd_sc_hd__sdfxtp_1 scan_ff (
        .CLK(clk),
        .D(d),
        .SCE(scan_enable),
        .SCD(scan_in),
        .Q(q_scan)
    );

    integer checks = 0;

    task automatic tick;
        #10 clk = 1;
        #10 clk = 0;
        #10;
    endtask

    initial begin

        scan_enable = 0;

        for (integer i=0; i<4; i++) begin

            d = i[0];
            scan_in = i[1];

            tick();

            if (q_normal !== d ||
                q_scan !== d ||
                q_normal !== q_scan)
                $fatal(1, "Functional mode failure");

            checks++;
        end

        // Disabled scan input must not affect output.
        scan_in = 1'bx;

        d = 0;
        tick();

        if (q_scan !== 0)
            $fatal(1, "Disabled scan input leaked X");

        d = 1;
        tick();

        if (q_scan !== 1)
            $fatal(1, "Disabled scan input leaked X");

        checks += 2;

        scan_enable = 1;

        for (integer i=0; i<4; i++) begin

            d = i[0];
            scan_in = i[1];

            tick();

            if (q_scan !== scan_in)
                $fatal(1, "Scan mode failure");

            checks++;
        end

        $display("SCAN CELL CHECKS: %0d", checks);
        $display("SCAN CELL FUNCTIONAL MODEL PASS");

        $finish;
    end

endmodule
