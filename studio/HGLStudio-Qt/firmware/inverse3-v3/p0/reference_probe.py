"""Replay the pinned audit BIN in RAM. No peripherals, boot code, Qt or serial.
Constructor and planner harness adapted from Rimi-2.4-Audit/check_bin.py.
"""
import hashlib
import math
import struct
import sys
from pathlib import Path

if not __debug__:
    raise RuntimeError("Run with assertions enabled")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "build/audit"))
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UC_HOOK_CODE
from unicorn.arm_const import *

INIT = (0., -75., 180., 0., 0., 0.)
image = Path(sys.argv[1]).read_bytes()
digest = "488e3282b543ed72c6a0604a16014183c3b7aa94c2ec6ba6d85901e60cb0f8db"
assert hashlib.sha256(image).hexdigest() == digest, "Wrong reference BIN"
flash, ram = 0x8000000, 0x20000000
stop = ram + 0x17000
robot = struct.unpack_from("<I", image, 0x142a4)[0]
u = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_M4)
u.mem_map(flash, 0x100000)
u.mem_write(flash, image)
u.mem_map(ram, 0x20000)
u.mem_map(0x10000000, 0x10000)
u.mem_write(ram, image[0x41ea4:])
u.reg_write(UC_ARM_REG_C1_C0_2, 0xf << 20)
u.reg_write(UC_ARM_REG_FPEXC, 1 << 30)


def call(offset, *args):
    for i, arg in enumerate(args):
        u.reg_write(UC_ARM_REG_R0 + i, arg)
    u.reg_write(UC_ARM_REG_SP, ram + 0x1ff00)
    u.reg_write(UC_ARM_REG_LR, stop + 1)
    u.emu_start(flash + offset + 1, stop, count=200000)
    assert u.reg_read(UC_ARM_REG_PC) == stop


def read_axes(offset):
    return struct.unpack("<6f", u.mem_read(robot + offset, 24))


def set_current(q):
    u.mem_write(robot + 0x54, struct.pack("<6f", *q))


cursor = ram + 0x11000
events = []


def intercept(cpu, addr, size, unused):
    global cursor
    offset = addr - flash
    if offset == 0x22368:  # allocate from simulated RAM
        result = cursor
        cursor += (cpu.reg_read(UC_ARM_REG_R0) + 7) & ~7
        assert cursor < ram + 0x13000
    elif offset == 0xcc90:  # create queue
        result = ram + 0x13000
    else:
        events.append((offset, cpu.reg_read(UC_ARM_REG_R1)))
        result = 0
    cpu.reg_write(UC_ARM_REG_R0, result)
    cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))


position, enable, reset = 0xfcd4, 0xf99c, 0xcdf8
for off in (0x22368, 0xcc90, position, enable, reset):
    u.hook_add(UC_HOOK_CODE, intercept, begin=flash+off, end=flash+off)
call(0x11558, robot, 0)  # constructor
set_current((12., *INIT[1:]))
call(0x123fc, robot, 1)
assert events == [(enable, 1)] and read_axes(0x6c) == INIT
print("Reference enable: J1 current", read_axes(0x54)[0], "target", read_axes(0x6c)[0])
events.clear()
handler = ram + 0x16000
u.mem_write(handler, struct.pack("<II", robot, ram + 0x13000))
call(0x12684, handler)
assert [addr for addr, _ in events] == [position] * 6 + [reset]
print("Reference STOP: six position calls, queue reset, no disable")


def plan(j1, j6=0):
    set_current(INIT)
    for i, angle in enumerate((j1, *INIT[1:5], j6)):
        bits, = struct.unpack("<I", struct.pack("<f", angle))
        u.reg_write(UC_ARM_REG_S0 + i, bits)
    call(0x11a04, robot)
    return u.reg_read(UC_ARM_REG_R0), read_axes(0x154)


assert plan(1)[1][0] == 8.
assert plan(1, 2)[1][0] == 200.
assert all(map(math.isnan, plan(0)[1]))
print("Reference MoveJ: J1 8 -> 200, no-op produced six NaNs")
ok, speeds = plan(1)
previous = read_axes(0x6c)
assert ok and previous == (1., *INIT[1:])
ok, after = plan(171)
assert not ok and previous == read_axes(0x6c) and speeds == after
print("Reference invalid J1=171 retained target 1 and speed 8")
