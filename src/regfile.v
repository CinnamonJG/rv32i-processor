module rv32i_regfile (
    input  wire        clk,
    input  wire        write_enable,

    input  wire [4:0]  rs1,
    input  wire [4:0]  rs2,
    input  wire [4:0]  rd,

    input  wire [31:0] write_data,

    output wire [31:0] rs1_data,
    output wire [31:0] rs2_data
);

    reg [31:0] registers [0:31];

    // Synchronous write port: ignore writes to x0 (register 0)
    always @(posedge clk) begin
        if (write_enable && (rd != 5'd0)) begin
            registers[rd] <= write_data;
        end
    end

    // Asynchronous read ports: x0 always reads as 0
    assign rs1_data = (rs1 == 5'd0) ? 32'd0 : registers[rs1];
    assign rs2_data = (rs2 == 5'd0) ? 32'd0 : registers[rs2];

endmodule