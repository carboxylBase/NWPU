"""Exercise each 8086 executable and check the 8255 port transactions."""
from pathlib import Path
from struct import unpack_from, pack_into
import sys
ROOT = Path(__file__).resolve().parent.parent
from unicorn import Uc, UC_ARCH_X86, UC_MODE_16, UC_HOOK_INSN
from unicorn.x86_const import (UC_X86_REG_CS, UC_X86_REG_SS, UC_X86_REG_SP,
                                UC_X86_INS_IN, UC_X86_INS_OUT)

PA, PB, PC, CTL = 0x40, 0x42, 0x44, 0x46

def run(number, n_out, inputs=(), root=ROOT):
    """Load Debug.exe as an MZ image. Return (port, byte) pairs written by OUT."""
    exe = Path(root)/f'E{number}'/'8086_1'/'Debug'/'Debug.exe'
    raw = exe.read_bytes()
    assert raw[:2] == b'MZ'
    nrel, header, _, _, ss, sp, _, ip, cs, rel = unpack_from('<10H', raw, 6)
    data = bytearray(raw[header*16:])
    base = 0x100
    for i in range(nrel):
        off, seg = unpack_from('<HH', raw, rel+4*i)
        pos = 16*seg + off
        val, = unpack_from('<H', data, pos)
        pack_into('<H', data, pos, base+val)
    cpu = Uc(UC_ARCH_X86, UC_MODE_16)
    cpu.mem_map(0, 65536)
    cpu.mem_write(base*16, bytes(data))
    cpu.reg_write(UC_X86_REG_CS, base+cs)
    cpu.reg_write(UC_X86_REG_SS, base+ss)
    cpu.reg_write(UC_X86_REG_SP, sp)
    writes, read = [], iter(inputs)
    def port_in(cpu, port, size, _):
        assert port == PA and size == 1
        return next(read)
    def port_out(cpu, port, size, byte, _):
        assert size == 1
        writes.append((port, byte))
        if len(writes) == n_out:
            cpu.emu_stop()
    cpu.hook_add(UC_HOOK_INSN, port_in, None, 1, 0, UC_X86_INS_IN)
    cpu.hook_add(UC_HOOK_INSN, port_out, None, 1, 0, UC_X86_INS_OUT)
    cpu.emu_start((base+cs)*16 + ip, 65536, count=20_000_000)
    assert len(writes) == n_out
    return writes

def test(root=ROOT):
    cycle = [1<<k for k in [7,6,5,4,3,2,1,0,1,2,3,4,5,6]]
    e5 = run(5, 142, root=root)
    assert e5 == [(CTL, 0x80)] + [(PA, x) for x in cycle*10 + [0x80]]
    print('E5: PASS, 10 periods, 141 PA writes')
    print('PA:', bytes(v for _,v in e5[1:16]).hex(' ').upper())

    shapes = ['abcdef','bc','abdeg','abcdg','bcfg','acdfg','acdefg','abc',
              'abcdefg','abcdfg','abcefg','cdefg','adef','bcdeg','adefg','aefg']
    seg = [sum(1 << (ord(c)-97) for c in s) for s in shapes]
    e6 = run(6, 257, range(256), root)
    assert e6 == [(CTL, 0x90)] + [(PB, seg[x & 15]) for x in range(256)]
    print('E6: PASS, 256 PA bytes, 16 symbols')
    print('PB:', bytes(v for _,v in e6[1:17]).hex(' ').upper())

    frame = []
    for i, digit in enumerate([1,2,3,4,5,6]):
        code = seg[digit]
        frame += [(PB, 0), (PC, 255 ^ (1<<i)), (PB, code | ((code & 64)<<1))]
    e7 = run(7, 181, root=root)
    assert e7 == [(CTL, 0x80)] + frame*10
    print('E7: PASS, 10 frames of 123456, blanking before each digit')
    print('PC:PB', ' '.join(f'{c[1]:02X}:{b[1]:02X}' for c,b in zip(e7[2:19:3],e7[3:19:3])))

if __name__ == '__main__':
    test(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT)
