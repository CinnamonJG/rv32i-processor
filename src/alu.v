module rv32i_alu (
    input  wire [31:0] a,
    input  wire [31:0] b,
    input  wire [3:0]  op,
    output reg  [31:0] result
);

    always @(*) begin
        case (op)
            4'h0: result = a + b;

            4'h1: result = a - b;

            4'h2: result = a & b;

            4'h3: result = a | b;

            4'h4: result = a ^ b;

            4'h5: result = a << b[4:0];

            4'h6: result = a >> b[4:0];

            4'h7: result = $signed(a) >>> b[4:0];

            4'h8: result = ($signed(a) < $signed(b));

            4'h9: result = (a < b);

            default: result = 32'b0;
        endcase
    end

endmodule