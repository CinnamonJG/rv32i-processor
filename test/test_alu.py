import cocotb
from cocotb.triggers import Timer
import random

MASK32 = 0xFFFFFFFF


def signed32(value):
    if value & 0x80000000:
        return value - (1 << 32)

    return value


def alu_model(a, b, op):
    if op == 0x0:
        return (a + b) & MASK32

    elif op == 0x1:
        return (a - b) & MASK32

    elif op == 0x2:
        return a & b

    elif op == 0x3:
        return a | b

    elif op == 0x4:
        return a ^ b

    elif op == 0x5:
        return (a << (b & 0x1F)) & MASK32

    elif op == 0x6:
        return (a >> (b & 0x1F)) & MASK32

    elif op == 0x7:
        return signed32(a) >> (b & 0x1F) & MASK32

    elif op == 0x8:
        return 1 if signed32(a) < signed32(b) else 0

    elif op == 0x9:
        return 1 if a < b else 0

    else:
        return 0

async def check_alu(dut, a, b, op, expected):
    dut.a.value = a
    dut.b.value = b
    dut.op.value = op

    await Timer(10, unit="ns")

    actual = int(dut.result.value)

    assert actual == expected, (
        f"OP={op:X}, A={a:08X}, B={b:08X}, "
        f"Expected={expected:08X}, Actual={actual:08X}"
    )


@cocotb.test()
async def test_add(dut):
    await check_alu(dut, 5, 3, 0x0, 8)
    await check_alu(dut, 0, 0, 0x0, 0)
    await check_alu(dut, 0xFFFFFFFF, 1, 0x0, 0)
    await check_alu(dut, 0x7FFFFFFF, 1, 0x0, 0x80000000)

@cocotb.test()
async def test_sub(dut):
    await check_alu(dut, 5, 3, 0x1, 2)
    await check_alu(dut, 0, 0, 0x1, 0)
    await check_alu(dut, 0xFFFFFFFF, 1, 0x1, 0xFFFFFFFE)
    await check_alu(dut, 0x80000000, 1, 0x1, 0x7FFFFFFF)
    await check_alu(dut, 0, 1, 0x1, 0xFFFFFFFF)

@cocotb.test()
async def test_and(dut):
    await check_alu(dut, 5, 3, 0x2, 1)
    await check_alu(dut, 0xFFFFFFFF, 0x0F0F0F0F, 0x2, 0x0F0F0F0F)
    await check_alu(dut, 0x12345678, 0x87654321, 0x2, 0x02244220)

@cocotb.test()
async def test_or(dut):
    await check_alu(dut, 5, 3, 0x3, 7)
    await check_alu(dut, 0xFFFFFFFF, 0x0F0F0F0F, 0x3, 0xFFFFFFFF)
    await check_alu(dut, 0x12345678, 0x87654321, 0x3, 0x97755779)

@cocotb.test()
async def test_xor(dut):
    await check_alu(dut, 5, 3, 0x4, 6)
    await check_alu(dut, 0xFFFFFFFF, 0x0F0F0F0F, 0x4, 0xF0F0F0F0)
    await check_alu(dut, 0x12345678, 0x87654321, 0x4, 0x95511559)

@cocotb.test()
async def test_sll(dut):
    await check_alu(dut, 1, 3, 0x5, 8)
    await check_alu(dut, 0xFFFFFFFF, 4, 0x5, 0xFFFFFFF0)
    await check_alu(dut, 0x12345678, 8, 0x5, 0x34567800)
    await check_alu(dut, 1, 0, 0x5, 1)
    await check_alu(dut, 1, 31, 0x5, 0x80000000)
    await check_alu(dut, 1, 32, 0x5, 1)
    await check_alu(dut, 1, 33, 0x5, 2)

@cocotb.test()
async def test_srl(dut):
    await check_alu(dut, 8, 3, 0x6, 1)
    await check_alu(dut, 0xFFFFFFFF, 4, 0x6, 0x0FFFFFFF)
    await check_alu(dut, 0x12345678, 8, 0x6, 0x00123456)
    await check_alu(dut, 1, 0, 0x6, 1)
    await check_alu(dut, 1, 31, 0x6, 0)
    await check_alu(dut, 1, 32, 0x6, 1)
    await check_alu(dut, 1, 33, 0x6, 0)

@cocotb.test()
async def test_sra(dut):
    await check_alu(dut, 8, 3, 0x7, 1)
    await check_alu(dut, 0xFFFFFFFF, 4, 0x7, 0xFFFFFFFF)
    await check_alu(dut, 0x12345678, 8, 0x7, 0x00123456)
    await check_alu(dut, 0x80000000, 4, 0x7, 0xF8000000)
    await check_alu(dut, 1, 0, 0x7, 1)
    await check_alu(dut, 1, 31, 0x7, 0)
    await check_alu(dut, 1, 32, 0x7, 1)
    await check_alu(dut, 1, 33, 0x7, 0)

@cocotb.test()
async def test_slt(dut):
    await check_alu(dut, 5, 3, 0x8, 0)
    await check_alu(dut, 3, 5, 0x8, 1)
    await check_alu(dut, 0xFFFFFFFF, 0x7FFFFFFF, 0x8, 1)
    await check_alu(dut, 0x7FFFFFFF, 0xFFFFFFFF, 0x8, 0)
    await check_alu(dut, 5, 5, 0x8, 0)
    await check_alu(dut, 32, 64, 0x8, 1)

@cocotb.test()
async def test_sltu(dut):
    await check_alu(dut, 5, 3, 0x9, 0)
    await check_alu(dut, 3, 5, 0x9, 1)
    await check_alu(dut, 0xFFFFFFFF, 0x7FFFFFFF, 0x9, 0)
    await check_alu(dut, 0x7FFFFFFF, 0xFFFFFFFF, 0x9, 1)
    await check_alu(dut, 5, 5, 0x9, 0)
    await check_alu(dut, 32, 64, 0x9, 1)

@cocotb.test()
async def test_randomized(dut):
    rng = random.Random(42)

    for op in range(10):
        for _ in range(1000):
            a = rng.getrandbits(32)
            b = rng.getrandbits(32)

            expected = alu_model(a, b, op)

            await check_alu(dut, a, b, op, expected)