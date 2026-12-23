"""Run P0 constructor, single poll, CAN receive and ASCII functions in Cortex-M4 RAM.
No serial, HAL peripherals, boot code, scheduler or external bus.
"""
import struct
import sys
from pathlib import Path

if not __debug__:
    raise RuntimeError("Run with assertions enabled")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "build/audit"))
from elftools.elf.elffile import ELFFile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UC_HOOK_CODE
from unicorn.arm_const import *

ram = 0x20000000
end = ram + 0x17000
top = ram + 0x1ff00
u = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_M4)
for start, size in ((0x8000000, 0x100000), (ram, 0x20000), (0x10000000, 0x10000)):
    u.mem_map(start, size)
with open(sys.argv[1], "rb") as stream:
    elf = ELFFile(stream)
    symbols = {s.name: s["st_value"] for s in elf.get_section_by_name(".symtab").iter_symbols()}
    assert not any(k in name for name in symbols
                   for k in ("DummyRobot", "CtrlStepMotor", "CanSendMessage", "SetEnable", "MoveJoints"))
    for seg in elf.iter_segments():
        if seg["p_type"] == "PT_LOAD" and seg["p_filesz"]:
            u.mem_write(seg["p_vaddr"], seg.data())

u.reg_write(UC_ARM_REG_C1_C0_2, 0xf << 20)
u.reg_write(UC_ARM_REG_FPEXC, 1 << 30)
sink = ram + 0x14000
tx = sink + 128
line = sink + 256
ctx, header, data = sink + 512, sink + 544, sink + 608
frames, responses = [], []
free_boxes = 1
tx_error = 0


def write(addr, *values):
    u.mem_write(addr, struct.pack("<" + "I" * len(values), *values))


def call(name, *args):
    for i, arg in enumerate(args):
        u.reg_write(UC_ARM_REG_R0 + i, arg)
    u.reg_write(UC_ARM_REG_SP, top)
    u.reg_write(UC_ARM_REG_LR, end + 1)
    u.emu_start(symbols[name] | 1, end, count=250000)
    assert u.reg_read(UC_ARM_REG_PC) == end


def trap(cpu, address, size, name):
    a, b, c = (cpu.reg_read(UC_ARM_REG_R0 + i) for i in range(3))
    result = 0
    if name == "reply":
        assert a == sink and 0 < c < 96
        responses.append(bytes(cpu.mem_read(b, c)))
    elif name == "HAL_CAN_GetTxMailboxesFreeLevel":
        result = free_boxes
    elif name == "osDelay":
        cpu.reg_write(UC_ARM_REG_PC, end + 1)  # stop at the first task sleep
        return
    elif name == "HAL_CAN_AddTxMessage":
        assert a == symbols["hcan1"]
        frames.append((struct.unpack("<6I", cpu.mem_read(b, 24)), bytes(cpu.mem_read(c, 8))))
        result = tx_error
    cpu.reg_write(UC_ARM_REG_R0, result)
    cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))


def ask(text, channel=0):
    write(sink + 4, channel)
    responses.clear()
    u.mem_write(line, text)
    call("_Z27ASCII_protocol_parse_streamPKhjR10StreamSink", line, len(text), sink)
    return b"".join(responses)


def receive(node, turns=0., mode=0x23, dlc=8):
    write(header, (node << 7) | mode, 0, 0, 0, dlc)
    u.mem_write(data, struct.pack("<fBxxx", turns, 1))
    call("_Z12OnCanMessageP11CAN_contextP19CAN_RxHeaderTypeDefPh", ctx, header, data)


symbols["reply"] = tx
u.mem_write(tx, b"\x70\x47")
write(sink, sink + 8, 0, tx + 1)
for name in ("reply", "vPortEnterCritical", "vPortExitCritical", "InitCommunication", "osDelay",
             "HAL_CAN_GetTxMailboxesFreeLevel", "HAL_CAN_AddTxMessage"):
    addr = symbols[name] & ~1
    u.hook_add(UC_HOOK_CODE, trap, name, begin=addr, end=addr)
call("_GLOBAL__sub_I_treeBuffer")
write(ctx, symbols["hcan1"])
write(symbols["hcan1"] + 32, 2)  # Arm GCC short enums, offsetof(State)=32, LISTENING
write(symbols["uwTick"], 1)
call("Main")
assert not frames  # reserve last mailbox
free_boxes = 2
call("Main")
assert frames == [((0x23, 0, 0, 0, 8, 0), bytes(8))]
frames.clear()
free_boxes = 1
j = b"#GETJPOS\n"
missing = b"error feedback\r\n"
assert ask(j) == missing
for i in range(1, 6):
    receive(i)
receive(6, mode=0x25)
assert ask(j) == missing
receive(6)
assert ask(b"#GETJ") == b""
assert ask(b"POS\n", 1) == b"error invalid\r\n"
assert ask(b"POS\n") == b"ok 0.00 -75.00 180.00 0.00 0.00 0.00\r\n"
pose = ask(b"#GETLPOS\n")
print("FK", pose)
assert pose == b"ok 80.82 0.00 175.56 180.00 75.00 180.00\r\n"
for request in (b"!START", b">1,-75,180,0,0,2,80", b"@1,2,3,4,5,6", b"!HOME", b"#SET"):
    assert ask(request + b"\n").startswith(b"error ")
assert not frames
receive(1, dlc=4)
assert ask(j) == missing
receive(1, float("nan"))
assert ask(j) == missing
receive(1, 1.)
assert ask(j).startswith(b"ok 7.20 ")
write(symbols["uwTick"], 52)
assert ask(j) == missing
assert ask(b"!STOP\n") == b"disable requested unconfirmed\r\n"
assert frames == [((1, 0, 0, 0, 8, 0), bytes(8))]
assert ask(b"!START\n") == b"error latched\r\n"
free_boxes = 0
assert ask(b"!STOP\n") == b"error disable failed\r\n" and len(frames) == 1
free_boxes, tx_error = 1, 1
assert ask(b"!DISABLE\n") == b"error disable failed\r\n" and len(frames) == 2
assert frames[0] == frames[1]
print("PASS locked ARM ELF: queries, invalid feedback, channel isolation, STOP and TX failures")
