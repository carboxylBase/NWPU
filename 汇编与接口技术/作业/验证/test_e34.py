"""Build the E3/E4 DOS files and test actual execution. Requires JWasm and Unicorn."""
from pathlib import Path
from tempfile import TemporaryDirectory
from subprocess import run
import random, struct, sys
from unicorn import Uc, UC_ARCH_X86, UC_MODE_16, UC_HOOK_INTR, UC_HOOK_MEM_WRITE
from unicorn.x86_const import *

def execute(path, inputs=()):
    data = path.read_bytes()
    base = 0x1200
    _,_,_,n,h,_,_,ss,sp,_,ip,cs,table = struct.unpack_from('<13H',data)
    body = bytearray(data[h*16:])
    for i in range(n):
        off,seg = struct.unpack_from('<HH',data,table+4*i)
        pos = seg*16+off
        struct.pack_into('<H',body,pos,base+struct.unpack_from('<H',body,pos)[0])
    # DGROUP may start in the final paragraph of code. Find the initialized data.
    signature = {'sub32':bytes.fromhex('e7 3c 96 b9'), 'grades':bytes.fromhex('45 57 60 2d 4b'),
                 'count99':bytes([0x99]), 'zero16':bytes.fromhex('5b e3'),
                 'sums':bytes([89,75,98,91,65])}.get(path.stem)
    start = base*16+(body.rindex(signature) if signature else 0)
    u = Uc(UC_ARCH_X86,UC_MODE_16)
    u.mem_map(0,0x100000)
    u.mem_write(base*16,bytes(body))
    read = u.reg_read
    for reg,val in [(UC_X86_REG_CS,base+cs),(UC_X86_REG_SS,base+ss),(UC_X86_REG_SP,sp)]:
        u.reg_write(reg,val)
    text,screen,store = bytearray(),[],[]
    incoming = iter(inputs)
    def interrupt(uc,num,_):
        ah,dx = read(UC_X86_REG_AH),read(UC_X86_REG_DX)
        buf = read(UC_X86_REG_DS)*16+dx
        if num==0x10:
            assert (ah==0 and read(UC_X86_REG_AL)==3) or (ah==2 and read(UC_X86_REG_BH)==0)
            screen.append(('clear' if not ah else 'move',dx>>8,dx&255))
        elif num==0x21 and ah==0x4c:
            assert read(UC_X86_REG_AL)==0
            screen.append('exit')
            u.emu_stop()
        elif num==0x21 and ah==0x09:
            text.extend(bytes(u.mem_read(buf,128)).split(b'$',1)[0])
        elif num==0x21 and ah==0x0a:
            s = next(incoming)
            assert len(s)<u.mem_read(buf,1)[0]
            u.mem_write(buf+1,bytes([len(s)])+s+b'\r')
        elif num==0x21 and ah==0x40:
            assert read(UC_X86_REG_BX)==1
            text.extend(u.mem_read(buf,read(UC_X86_REG_CX)))
        elif num==0x21 and ah==2:
            text.append(dx&255)
        else: raise RuntimeError((num,ah))
    def record(uc,access,addr,size,val,_):
        if addr==start:
            store.append(val)
    u.hook_add(UC_HOOK_INTR,interrupt)
    u.hook_add(UC_HOOK_MEM_WRITE,record)
    u.emu_start((base+cs)*16+ip,0xfffff,count=30000)
    assert screen[-1]=='exit'
    return bytes(u.mem_read(start,64)),text.decode('gbk'),screen,store

def check(folder):
    def test(name,*args): return execute(folder/(name+'.exe'),*args)
    assert test('sub32')[0][8:12]==bytes.fromhex('5a 01 f4 69')
    assert test('grades')[0][5:10]==bytes.fromhex('60 2d 74 01 4a')
    assert test('count99')[3]==[int(str(i),16) for i in range(98,-1,-1)]
    assert test('zero16')[0][2:4]==b'\6\0'
    print('E3  69F4015Ah, min=45 max=96 sum=372 average=74, BCD 98..00, zero bits=6')
    for s in [b'',b'Huang Zhiyuan',b'A$B',b'Z'*40]:
        _,text,cursor,_=test('name',[s])
        assert cursor==[('clear',0,0),('move',15,20),('move',17,20),'exit']
        assert text=='What is your name? '+s.decode()
    rng=random.Random(2026)
    pairs=[(0,0),(1234567,7654321),(9999999,9999999),(9999999,1),(1,9)]
    pairs.extend((rng.randrange(10**7),rng.randrange(10**7)) for i in range(100))
    for x,y in pairs:
        _,text,_,_=test('add7',[f'{x:07}'.encode(),f'{y:07}'.encode()])
        assert text==f'输入第一个数字：\r\n输入第二个数字：\r\n总和为：{x+y}\r\n',text
    _,text,_,_=test('add7',[b'123',b'12345678',b'123Z567',b'0000001',b'0000002'])
    assert text.count('第一个')==4 and text.endswith('总和为：3\r\n')
    d,t,_,_=test('sums')
    assert t=='418\r\n553\r\n990\r\n'
    assert [struct.unpack_from('<H',d,i)[0] for i in [5,15,27]]==[418,553,990]
    print('E4  4 name tests, 105 additions, invalid input retry, sums 418/553/990')

if __name__=='__main__':
    root=Path(__file__).resolve().parents[1]
    with TemporaryDirectory() as td:
        folder=Path(td)
        for src in sorted(root.glob('E[34]/*.asm')):
            (folder/src.name).write_bytes(src.read_bytes())
            run([sys.argv[1] if len(sys.argv)>1 else 'jwasm','-0','-Zne','-mz','-q',src.name],cwd=folder,check=True)
        check(folder)
