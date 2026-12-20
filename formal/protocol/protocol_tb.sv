module aes_protocol_formal (
    input wire         clk,
    input wire         nreset,
    input wire         data_v_i,
    input wire [127:0] data_i,
    input wire [127:0] key_i
);

    wire         res_v_o;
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

    reg initialized = 1'b0;
    reg seen_result = 1'b0;

    reg [10:0] pending = 11'b0;

    always @(posedge clk) begin

        initialized <= 1'b1;

        // Start with an asserted synchronous reset.
        if (!initialized)
            assume(!nreset);

        // Legal transaction protocol.
        // No new request during reset or an active operation.
        if (!nreset || (|pending))
            assume(!data_v_i);

        // Exact cycle-by-cycle response-valid behavior.
        if (initialized)
            assert(res_v_o == pending[10]);

        if (!nreset) begin
            pending <= 11'b0;
            seen_result <= 1'b0;
        end
        else begin
            pending <= {pending[9:0], data_v_i};

            if (res_v_o)
                seen_result <= 1'b1;
        end

        if (initialized) begin

            // Successful transaction.
            cover(res_v_o && pending[10]);

            // Two successive completed transactions.
            cover(seen_result && res_v_o);

            // Reset aborts an active transaction.
            cover($past(initialized) &&
                  !$past(nreset) &&
                  $past(|pending) &&
                  !res_v_o);
        end
    end

endmodule
