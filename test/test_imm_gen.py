import random

import cocotb
from cocotb.triggers import Timer

MASK32 = 0xFFFFFFFF

IMM_I = 0
IMM_S = 1
IMM_B = 2
IMM_U = 3
IMM_J = 4


def sign_extend(val: int, bits: int) -> int:
    # Interpret a fixed-width value as a signed integer.
    sign_bit = 1 << (bits - 1)
    return (val ^ sign_bit) - sign_bit


def ref_imm_gen(instr: int, imm_sel: int) -> int:
    # Reconstruct the immediate using shifts and masks.
    instr &= MASK32

    if imm_sel == IMM_I:
        raw = (instr >> 20) & 0xFFF
        val = sign_extend(raw, 12)

    elif imm_sel == IMM_S:
        raw = (((instr >> 25) & 0x7F) << 5) | ((instr >> 7) & 0x1F)
        val = sign_extend(raw, 12)

    elif imm_sel == IMM_B:
        b12 = (instr >> 31) & 0x1
        b11 = (instr >> 7) & 0x1
        b10_5 = (instr >> 25) & 0x3F
        b4_1 = (instr >> 8) & 0xF

        raw = (b12 << 12) | (b11 << 11) | (b10_5 << 5) | (b4_1 << 1)
        val = sign_extend(raw, 13)

    elif imm_sel == IMM_U:
        val = instr & 0xFFFFF000

    elif imm_sel == IMM_J:
        b20 = (instr >> 31) & 0x1
        b19_12 = (instr >> 12) & 0xFF
        b11 = (instr >> 20) & 0x1
        b10_1 = (instr >> 21) & 0x3FF

        raw = (b20 << 20) | (b19_12 << 12) | (b11 << 11) | (b10_1 << 1)
        val = sign_extend(raw, 21)

    else:
        val = 0

    return val & MASK32


async def check_imm(dut, instr, imm_sel, expected):
    dut.instr.value = instr & MASK32
    dut.imm_sel.value = imm_sel

    # Allow combinational outputs to settle.
    await Timer(10, unit="ns")

    actual = int(dut.imm.value)
    expected &= MASK32

    assert actual == expected, (
        f"INSTR={instr:08X}, SEL={imm_sel}, "
        f"Expected={expected:08X}, Actual={actual:08X}"
    )


@cocotb.test()
async def test_imm_i(dut):
    await check_imm(dut, 0x00000000, IMM_I, 0)
    await check_imm(dut, 0x00100000, IMM_I, 1)
    await check_imm(dut, 0x7FF00000, IMM_I, 2047)
    await check_imm(dut, 0x80000000, IMM_I, -2048)
    await check_imm(dut, 0xFFF00000, IMM_I, -1)


@cocotb.test()
async def test_imm_s(dut):
    await check_imm(dut, 0x00000000, IMM_S, 0)
    await check_imm(dut, 0x00000080, IMM_S, 1)
    await check_imm(dut, 0xFE000F80, IMM_S, -1)
    await check_imm(dut, 0x12345678, IMM_S, 300)
    await check_imm(dut, 0x80000000, IMM_S, -2048)
    await check_imm(dut, 0x7E000F80, IMM_S, 2047)


@cocotb.test()
async def test_imm_b(dut):
    await check_imm(dut, 0x80000000, IMM_B, -4096)
    await check_imm(dut, 0x00000100, IMM_B, 2)
    await check_imm(dut, 0xFFFFFFFF, IMM_B, -2)
    await check_imm(dut, 0x00000000, IMM_B, 0)
    await check_imm(dut, 0x7E000F80, IMM_B, 4094)


@cocotb.test()
async def test_imm_u(dut):
    await check_imm(dut, 0x00000000, IMM_U, 0)
    await check_imm(dut, 0x12345FFF, IMM_U, 0x12345000)
    await check_imm(dut, 0x80000FFF, IMM_U, 0x80000000)
    await check_imm(dut, 0xFFFFFFFF, IMM_U, 0xFFFFF000)


@cocotb.test()
async def test_imm_j(dut):
    await check_imm(dut, 0x00000000, IMM_J, 0)
    await check_imm(dut, 0x00200000, IMM_J, 2)
    await check_imm(dut, 0x7FFFF000, IMM_J, 1048574)
    await check_imm(dut, 0x80000000, IMM_J, -1048576)
    await check_imm(dut, 0xFFFFFFFF, IMM_J, -2)


@cocotb.test()
async def test_imm_default_and_random(dut):
    # Invalid selections must return zero, even after a nonzero result.
    for invalid_sel in (5, 6, 7):
        await check_imm(dut, 0xFFFFFFFF, IMM_I, -1)
        await check_imm(dut, 0xFFFFFFFF, invalid_sel, 0)

    rng = random.Random(123)

    # Exercise each format with 2,000 random instruction words.
    for imm_sel in range(5):
        for _ in range(2000):
            instr = rng.getrandbits(32)

            await check_imm(
                dut, instr, imm_sel,
                ref_imm_gen(instr, imm_sel)
            )


@cocotb.test()
async def test_exhaustive_i(dut):
    # Encode every representable 12-bit signed immediate.
    for value in range(-2048, 2048):
        instr = (value & 0xFFF) << 20

        await check_imm(dut, instr, IMM_I, value)


@cocotb.test()
async def test_exhaustive_s(dut):
    # Encode every signed 12-bit immediate across both fields.
    for value in range(-2048, 2048):
        raw = value & 0xFFF

        imm_hi = (raw >> 5) & 0x7F
        imm_lo = raw & 0x1F

        instr = (imm_hi << 25) | (imm_lo << 7)

        await check_imm(dut, instr, IMM_S, value)


@cocotb.test()
async def test_exhaustive_b(dut):
    # Encode every representable even branch offset.
    for value in range(-4096, 4096, 2):
        raw = value & 0x1FFF

        b12 = (raw >> 12) & 0x1
        b11 = (raw >> 11) & 0x1
        b10_5 = (raw >> 5) & 0x3F
        b4_1 = (raw >> 1) & 0xF

        instr = (
            (b12 << 31)
            | (b10_5 << 25)
            | (b4_1 << 8)
            | (b11 << 7)
        )

        await check_imm(dut, instr, IMM_B, value)