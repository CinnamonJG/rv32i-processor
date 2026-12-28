import cocotb
from cocotb.triggers import Timer
import random


async def write_reg(dut, rd, data, enable=1):
    dut.clk.value = 0
    dut.rd.value = rd
    dut.write_data.value = data
    dut.write_enable.value = enable

    await Timer(10, unit="ns")

    dut.clk.value = 1

    await Timer(10, unit="ns")

    dut.clk.value = 0
    dut.write_enable.value = 0

    await Timer(10, unit="ns")


async def check_read(dut, rs1, rs2, expected1, expected2):
    dut.rs1.value = rs1
    dut.rs2.value = rs2

    await Timer(10, unit="ns")

    assert int(dut.rs1_data.value) == expected1, (
        f"rs1={rs1}: expected {expected1:#x}, got {dut.rs1_data.value}"
    )
    assert int(dut.rs2_data.value) == expected2, (
        f"rs2={rs2}: expected {expected2:#x}, got {dut.rs2_data.value}"
    )


@cocotb.test()
async def test_x0(dut):
    await check_read(dut, 0, 0, 0, 0)
    await write_reg(dut, 0, 0xFFFFFFFF)
    await check_read(dut, 0, 0, 0, 0)


@cocotb.test()
async def test_write_read(dut):
    await write_reg(dut, 1, 0x34E29AB9)
    await check_read(dut, 1, 0, 0x34E29AB9, 0)


@cocotb.test()
async def test_dual_read(dut):
    await write_reg(dut, 3, 0x11112222)
    await write_reg(dut, 7, 0x33334444)
    await check_read(dut, 3, 7, 0x11112222, 0x33334444)


@cocotb.test()
async def test_write_disable(dut):
    await write_reg(dut, 4, 0xAAAAAAAA)
    await write_reg(dut, 4, 0x55555555, enable=0)
    await check_read(dut, 4, 0, 0xAAAAAAAA, 0)


@cocotb.test()
async def test_overwrite(dut):
    values = [0x00000001, 0xCAFEBABE, 0xDEADBEEF, 0x87654321]
    for val in values:
        await write_reg(dut, 5, val)
        await check_read(dut, 5, 5, val, val)


@cocotb.test()
async def test_all_registers(dut):
    expected = {}
    for reg in range(1, 32):
        val = (0xA5000000 + reg * 0x010101) & 0xFFFFFFFF
        expected[reg] = val
        await write_reg(dut, reg, val)

    # Verify x0 is still 0 and every writable register kept its own value
    await check_read(dut, 0, 0, 0, 0)

    for reg in range(1, 32):
        await check_read(
            dut, reg, reg, expected[reg], expected[reg]
        )




@cocotb.test()
async def test_write_timing(dut):
    await write_reg(dut, 9, 0x12345678)

    # Apply new inputs while clock is low
    dut.rd.value = 9
    dut.write_data.value = 0x99999999
    dut.write_enable.value = 1

    await check_read(dut, 9, 0, 0x12345678, 0)

    # Rising edge must commit the write
    dut.clk.value = 1
    await check_read(dut, 9, 0, 0x99999999, 0)

    # Change write data while clock remains high
    dut.write_data.value = 0xFEEDFACE
    await check_read(dut, 9, 0, 0x99999999, 0)

    # Falling edge must not commit the write
    dut.clk.value = 0
    await check_read(dut, 9, 0, 0x99999999, 0)

    # Next rising edge must commit the new value
    dut.clk.value = 1
    await check_read(dut, 9, 0, 0xFEEDFACE, 0)

    dut.write_enable.value = 0
    dut.clk.value = 0
    await Timer(10, unit="ns")


@cocotb.test()
async def test_async_read(dut):
    await write_reg(dut, 2, 0x01020304)
    await write_reg(dut, 6, 0x05060708)

    dut.clk.value = 0
    dut.write_enable.value = 0
    dut.rs1.value = 2
    dut.rs2.value = 6
    await Timer(5, unit="ns")
    assert int(dut.rs1_data.value) == 0x01020304
    assert int(dut.rs2_data.value) == 0x05060708

    # Switch read addresses with no clock edge
    dut.rs1.value = 6
    dut.rs2.value = 0
    await Timer(5, unit="ns")
    assert int(dut.rs1_data.value) == 0x05060708
    assert int(dut.rs2_data.value) == 0

@cocotb.test()
async def test_randomized(dut):
    rng = random.Random(42)

    # Software scoreboard representing expected hardware register contents
    expected = [0] * 32

    # Explicitly zero writable registers so initial DUT state matches the scoreboard
    for reg in range(1, 32):
        await write_reg(dut, reg, 0)

    # Ensure x0 is also verified before starting
    await check_read(dut, 0, 0, 0, 0)

    for step in range(5000):
        rd = rng.randrange(32)
        data = rng.getrandbits(32)
        enable = rng.randrange(2)

        # ~25% of iterations deliberately force a read-after-write (RAW) overlap
        # on rs1 or rs2 so same-cycle/back-to-back reads of rd are stressed.
        raw_mode = rng.random()
        if raw_mode < 0.15:
            rs1 = rd
            rs2 = rng.randrange(32)
        elif raw_mode < 0.25:
            rs1 = rng.randrange(32)
            rs2 = rd
        else:
            rs1 = rng.randrange(32)
            rs2 = rng.randrange(32)

        # Perform synchronous write in hardware
        await write_reg(dut, rd, data, enable=enable)

        # Update scoreboard only when enabled and rd != x0
        if enable and rd != 0:
            expected[rd] = data

        # Check asynchronous read ports against scoreboard
        await check_read(dut, rs1, rs2, expected[rs1], expected[rs2])

    # Final sweep: verify every register (including x0) matches the scoreboard
    for reg in range(32):
        await check_read(
            dut, reg, reg, expected[reg], expected[reg]
        )