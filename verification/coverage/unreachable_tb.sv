`timescale 1ns/1ps

module unreachable_tb;

    reg [7:0] data_i;
    wire [7:0] data_o;

    reg [7:0] rcon_i;
    wire [7:0] rcon_o;
    wire [31:0] key_next;

    integer counts [0:3];
    integer i;

    sbox sb (
        .data_i(data_i),
        .data_o(data_o)
    );

    aes_key_first_col ks (
        .key_w3_i(32'b0),
        .key_rcon_i(rcon_i),
        .key_w3_next_o(key_next),
        .key_rcon_o(rcon_o)
    );

    initial begin

        for (i = 0; i < 4; i = i + 1)
            counts[i] = 0;

        for (i = 0; i < 256; i = i + 1) begin

            data_i = i[7:0];
            rcon_i = i[7:0];

            #1;

            case ({sb.t[36], sb.t[34]})
                2'b00: counts[0]++;
                2'b01: counts[1]++;
                2'b10: counts[2]++;
                2'b11: counts[3]++;
                default: $fatal(1, "Unknown S-box state");
            endcase

            if (ks.rcon_next[0] !== 1'b0)
                $fatal(1, "Unexpected RCON LSB");

        end

        $display("SBOX 00: %0d", counts[0]);
        $display("SBOX 01: %0d", counts[1]);
        $display("SBOX 10: %0d", counts[2]);
        $display("SBOX 11: %0d", counts[3]);

        if (counts[3] != 0)
            $fatal(1, "S-box expression is reachable");

        $display("SBOX UNREACHABILITY PASS");
        $display("RCON CONSTANT LSB PASS");

        $finish;
    end

endmodule
