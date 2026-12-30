# RV32I RISC-V Processor

A 32-bit RISC-V processor designed from scratch in Verilog, targeting FPGA implementation and ASIC physical design.

## Project Goals

- Implement a single-cycle RV32I processor.
- Develop comprehensive functional verification.
- Extend to a five-stage pipelined architecture.
- Deploy on FPGA hardware and evaluate ASIC power, performance, and area (PPA).

## Current Implementation

### Arithmetic Logic Unit (ALU)
- Supports all ten RV32I arithmetic and logical ALU operations.
- Handles signed and unsigned comparisons, shift operations, and arithmetic wraparound.
- Verified against a Python reference model.

### Register File
- 32 × 32-bit architectural registers.
- Two asynchronous read ports and one synchronous write port.
- Write-enable control and hardwired zero register (`x0`).
- Verified using a Python software scoreboard, including timing and read-after-write behavior.

### Immediate Generator
- Supports I, S, B, U, and J instruction formats.
- Handles immediate reconstruction, sign extension, and branch/jump offset encoding.
- Exhaustively verified every representable I, S, and B immediate value.

## Verification Results

| Module | Tests Passed | Randomized Vectors | Exhaustive Vectors | Mutation Testing |
|---|---:|---:|---:|---|
| ALU | 11/11 | 10,000 | — | Passed |
| Register File | 9/9 | 5,000 | — | Passed |
| Immediate Generator | 9/9 | 10,000 | 12,288 | Passed |
| **Total** | **29/29** | **25,000** | **12,288** | |

Verification combines directed edge-case testing, reproducible randomized testing, exhaustive testing of selected input spaces, Python reference models, and deliberate RTL fault injection to validate testbench effectiveness.

## Toolchain

Verilog, Python, cocotb, Icarus Verilog, GTKWave, Git, and Fedora Linux.

## Running Tests

```bash
cd test
make UNIT=alu
make UNIT=regfile
make UNIT=imm_gen
```

## Roadmap

- [x] Arithmetic logic unit
- [x] Register file
- [x] Immediate generator
- [ ] Instruction decoder
- [ ] Program counter and control unit
- [ ] Single-cycle datapath integration
- [ ] Processor-level verification
- [ ] Five-stage pipeline and hazard handling
- [ ] FPGA deployment
- [ ] ASIC RTL-to-GDSII and PPA analysis