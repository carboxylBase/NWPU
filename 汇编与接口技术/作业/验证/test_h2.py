"""Load the DOS executable with MZ relocations and deliver one IRQ0 per 6 CLK0 ticks.
A CPU/port-level check only; no graphical Proteus model is used.
Usage: python test_h2.py path/to/Debug.exe [--json] [--seconds 67]
Requires: python -m pip install unicorn
"""
import argparse, json, struct
from pathlib import Path
from unicorn import Uc, UC_ARCH_X86, UC_MODE_16, UC_HOOK_INSN
from unicorn.x86_const import (UC_X86_INS_OUT, UC_X86_REG_AX, UC_X86_REG_BX,
    UC_X86_REG_CS, UC_X86_REG_IP, UC_X86_REG_SS, UC_X86_REG_SP, UC_X86_REG_EFLAGS)

def run(exe, seconds):
    cpu = Uc(UC_ARCH_X86, UC_MODE_16)
    cpu.mem_map(0, 0x100000)
    data = exe.read_bytes()
    assert data[:2] == b"MZ"
    _, _, _, count, hdr, _, _, ss, sp, _, ip, cs, table = struct.unpack_from("<13H",data)
    base = 0x1200
    code = bytearray(data[hdr*16:])
    for off in range(table, table+4*count, 4):
        addr, seg = struct.unpack_from("<HH",data,off)
        n = addr+16*seg
        val, = struct.unpack_from("<H",code,n)
        struct.pack_into("<H",code,n,(val+base)&0xffff)
    cpu.mem_write(base*16,bytes(code))
    for reg, val in [(UC_X86_REG_CS,base+cs),(UC_X86_REG_IP,ip),
                     (UC_X86_REG_SS,base+ss),(UC_X86_REG_SP,sp)]:
        cpu.reg_write(reg,val)
    writes = []
    def output(uc,port,size,value,_):
        assert size == 1
        writes.append((port,value))
        if port == 0x60:
            uc.emu_stop()
    cpu.hook_add(UC_HOOK_INSN,output,None,1,0,UC_X86_INS_OUT)
    rd = cpu.reg_read
    def resume():
        cpu.emu_start(rd(UC_X86_REG_CS)*16+rd(UC_X86_REG_IP),0xfffff,count=256)
        assert writes[-1]==(0x60,0x40)
        assert rd(UC_X86_REG_SP)==sp and rd(UC_X86_REG_EFLAGS)&512
    resume()
    assert writes==[(0x66,0x80),(0x62,0x3f),(0x4e,0x14),(0x48,6),
                    (0x50,0x13),(0x52,0x40),(0x52,1),(0x52,0xfe),(0x60,0x40)],writes
    divider = writes[3][1]
    vector = writes[5][1]
    isr_ip, isr_cs = struct.unpack("<HH",cpu.mem_read(4*vector,4))
    assert isr_cs==base+cs and isr_ip!=0
    pb = writes[1][1]
    trace = [dict(t=0,pb=pb)]
    for tick in range(1,6*seconds+1):
        if tick%divider:
            continue
        sec=tick//6
        writes.clear()
        flags=rd(UC_X86_REG_EFLAGS)
        ax,bx=rd(UC_X86_REG_AX),rd(UC_X86_REG_BX)
        frame=struct.pack("<HHH",rd(UC_X86_REG_IP),rd(UC_X86_REG_CS),flags&65535)
        cpu.mem_write(rd(UC_X86_REG_SS)*16+sp-6,frame)
        cpu.reg_write(UC_X86_REG_SP,sp-6)
        cpu.reg_write(UC_X86_REG_EFLAGS,flags&~0x300)
        cpu.reg_write(UC_X86_REG_CS,isr_cs)
        cpu.reg_write(UC_X86_REG_IP,isr_ip)
        resume()
        assert (rd(UC_X86_REG_AX),rd(UC_X86_REG_BX))==(ax,bx)
        assert writes[-2:]==[(0x50,0x20),(0x60,0x40)]
        t=(sec-3)%32
        expected=0x3f if sec<3 else 0x0c if t<12 else 0x0a if t<17 else 0x21 if t<27 else 0x11
        assert writes[:-2]==([] if expected==pb else [(0x62,expected)]),(sec,writes)
        if len(writes)>2:
            pb=writes[0][1]
        trace.append(dict(t=sec,pb=pb))
    return trace

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    default=Path(__file__).resolve().parent.parent/"大作业2/ProteusPrj交通灯模拟/8086_1/Debug/Debug.exe"
    parser.add_argument("exe",nargs="?",type=Path,default=default)
    parser.add_argument("--seconds",type=int,default=67)
    parser.add_argument("--json",action="store_true")
    args=parser.parse_args()
    trace=run(args.exe,args.seconds)
    if args.json:
        print(json.dumps(trace))
    else:
        print("Unicorn 8086 | CLK0=6 Hz, OUT0 -> IRQ0 | simulated seconds")
        print("  t    PB   N/S      E/W")
        lamp={7:"ALL",4:"GREEN",2:"YELLOW",1:"RED"}
        for row in trace:
            pb=row["pb"]
            print(f'{row["t"]:3}s   {pb:02X}   {lamp[pb&7]:8} {lamp[pb>>3]}')
        print(f'PASS  {args.seconds} IRQ0, IVT, IF, EOI, stack, PB phases')
