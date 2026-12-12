"""Run E8-E10 MZ files under Unicorn with port-level test stimuli.

python test_e8910.py path/to/Debug.exe --task 8 [--json]
Requires unicorn. The PIT waveforms and PIC inputs are modeled here, not by Proteus.
"""
import argparse
import json
import struct
from pathlib import Path

from unicorn import Uc, UC_ARCH_X86, UC_MODE_16, UC_HOOK_INSN
from unicorn.x86_const import (UC_X86_INS_IN, UC_X86_INS_OUT, UC_X86_REG_AX,
    UC_X86_REG_CS, UC_X86_REG_IP, UC_X86_REG_SS, UC_X86_REG_SP, UC_X86_REG_EFLAGS)


class Machine:
    def __init__(self, exe):
        self.cpu = cpu = Uc(UC_ARCH_X86, UC_MODE_16)
        cpu.mem_map(0, 1 << 20)
        raw = exe.read_bytes()
        assert raw[:2] == b"MZ"
        _, _, _, count, hdr, _, _, ss, sp, _, ip, cs, table = struct.unpack_from("<13H", raw)
        base = 0x1200
        image = bytearray(raw[hdr * 16:])
        for pos in range(table, table + 4 * count, 4):
            off, seg = struct.unpack_from("<HH", raw, pos)
            ptr = off + 16 * seg
            value, = struct.unpack_from("<H", image, ptr)
            struct.pack_into("<H", image, ptr, (value + base) & 65535)
        cpu.mem_write(base * 16, bytes(image))
        for reg, val in [(UC_X86_REG_CS, base + cs), (UC_X86_REG_IP, ip),
                         (UC_X86_REG_SS, base + ss), (UC_X86_REG_SP, sp)]:
            cpu.reg_write(reg, val)
        self.writes = []
        self.inputs = iter(())
        self.nread = 0
        self.stop_port = None

        def output(uc, port, size, value, _):
            assert size == 1
            self.writes.append((port, value, self.nread))
            if port == self.stop_port:
                uc.emu_stop()

        def read(uc, port, size, _):
            sample = next(self.inputs, None)
            if sample is None:
                uc.emu_stop()
                return 0
            assert size == 1 and sample[0] == port
            self.nread += 1
            return sample[1]

        cpu.hook_add(UC_HOOK_INSN, output, None, 1, 0, UC_X86_INS_OUT)
        cpu.hook_add(UC_HOOK_INSN, read, None, 1, 0, UC_X86_INS_IN)

    def run(self, inputs=(), stop_port=None):
        self.inputs, self.stop_port = iter(inputs), stop_port
        self.writes.clear()
        self.nread = 0
        rd = self.cpu.reg_read
        pc = rd(UC_X86_REG_CS) * 16 + rd(UC_X86_REG_IP)
        self.cpu.emu_start(pc, 0xfffff, count=50000)
        return [(port, value) for port, value, _ in self.writes]


def pit(m):
    bus = m.run()
    half = bus[0] == (0x4e, 0x16)
    assert bus == [(0x4e, 0x16 if half else 0x14), (0x48, 200 if half else 100),
                   (0x4e, 0x54), (0x4a, 4), (0x4e, 0xb2), (0x4c, 44), (0x4c, 1)]
    period, div = bus[1][1], bus[3][1]
    width = bus[5][1] + (bus[6][1] << 8)
    # Time 0 starts the first complete CLK0 cycle. GATE2 goes low on press.
    trace = []
    pulses = remaining = 0
    for tick in range(1001):
        g = int(not (150 <= tick < 200))
        o0 = int(tick % period < (period // 2 if half else period - 1))
        if tick and trace[-1]["out0"] and not o0:
            pulses += 1
        o1 = int(not pulses or pulses % div != 0)
        if tick and not trace[-1]["gate2"] and g:
            remaining = width
        o2 = int(remaining == 0)
        remaining = max(0, remaining - 1)
        trace.append(dict(t=tick/100, gate2=g, out0=o0, out1=o1, out2=o2,
                          d1=o0, d2=1-o1, d3=1-o2))
    assert pulses == (5 if half else 10)
    assert sum(x["d3"] for x in trace) == 300
    assert sum(x["d2"] for x in trace) == 200
    assert sum(x["d1"] for x in trace[:-1]) == (500 if half else 990)
    return trace


def lantern(m):
    # One sample per CLK1 period, including repeated high and low levels.
    line = [int(tick % 100 < 50) for tick in range(1001)]
    bus = m.run((0x40, bit) for bit in line)
    assert bus[:3] == [(0x4e, 0x56), (0x4a, 100), (0x50, 1)]
    assert m.nread == len(line)
    changes = m.writes[2:]
    assert changes == [(0x50, 1 << (i % 8), 100 * i + int(i > 0)) for i in range(11)]
    led_at = {max(0, n - 1): value for _, value, n in changes}
    trace = []
    led = 0
    for tick, bit in enumerate(line):
        led = led_at.get(tick, led)
        trace.append(dict(t=tick/100, out1=bit, led=led))
    return trace


def pic(m):
    cpu = m.cpu
    rd, wr = cpu.reg_read, cpu.reg_write
    init = m.run(stop_port=0x40)
    assert init == [(0x60, 0x1b), (0x62, 0x40), (0x62, 9), (0x62, 0xfe),
                    (0x68, 1), (0x40, 0x40)]
    ip, cs = struct.unpack("<HH", cpu.mem_read(init[1][1] * 4, 4))
    assert cs == rd(UC_X86_REG_CS) and ip != 0
    trace = [dict(irq=0, led=init[-2][1], reads=[], eoi=None)]
    for irq in range(1, 11):
        sp, flags, ax = rd(UC_X86_REG_SP), rd(UC_X86_REG_EFLAGS), rd(UC_X86_REG_AX)
        assert flags & 0x200
        frame = struct.pack("<HHH", rd(UC_X86_REG_IP), rd(UC_X86_REG_CS), flags & 65535)
        cpu.mem_write(rd(UC_X86_REG_SS) * 16 + sp - 6, frame)
        wr(UC_X86_REG_SP, sp - 6)
        wr(UC_X86_REG_EFLAGS, flags & ~0x300)
        wr(UC_X86_REG_CS, cs)
        wr(UC_X86_REG_IP, ip)
        # Both a released request and IRR remaining high for several polls.
        irr = [(0x60, 1)] * (irq % 5) + [(0x60, 0)]
        bus = m.run(irr, stop_port=0x40)
        assert m.nread == len(irr) and m.writes[-2][2] == len(irr)
        assert bus == [(0x68, 1 << (-irq % 8)), (0x60, 0x0a), (0x60, 0x20), (0x40, 0x40)]
        assert rd(UC_X86_REG_SP) == sp and rd(UC_X86_REG_AX) == ax
        assert rd(UC_X86_REG_EFLAGS) & 0x200
        trace.append(dict(irq=irq, led=bus[0][1], reads=[v for _,v in irr], eoi=bus[2][1]))
    return trace


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("exe", type=Path)
    parser.add_argument("--task", required=True, type=int, choices=[8, 9, 10])
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    trace = {8: pit, 9: lantern, 10: pic}[args.task](Machine(args.exe))
    if args.json:
        print(json.dumps(trace))
    else:
        print(f"E{args.task}: {args.exe.name} / Unicorn 8086 + port model")
        if args.task == 8:
            print("t (s)   GATE2   OUT0 OUT1 OUT2   D1 D2 D3")
            last = None
            for row in trace:
                current = tuple(row[k] for k in ("gate2", "out0", "out1", "out2"))
                if current != last:
                    print("{t:5.2f}     {gate2}      {out0}    {out1}    {out2}     {d1}  {d2}  {d3}".format(**row))
                    last = current
        elif args.task == 9:
            print("t (s)  OUT1   LED")
            for row in trace[::50]:
                print("{t:5.2f}    {out1}     {led:02X}".format(**row))
        else:
            print("IRQ0   LED")
            for row in trace:
                print("{irq:4d}    {led:02X}".format(**row))
        print("PASS")
