"""Build the E5–E10 Proteus project copies from the six original course archives.

Usage: python connect.py folder_with_Task0x_zips output_folder
Outputs only E5/…pdsprj through E10/…pdsprj. Keep the matching 8086_1 folder
next to each project. The checks cover stored net references and paths, not
the behavior of the Proteus engine. Offsets apply to the exact templates only.
"""
import argparse, hashlib, io
from pathlib import Path
from zipfile import ZipFile
import re,struct,xml.etree.ElementTree as ET
def u(i):return struct.unpack_from('<I',d,i)[0]
def setw(i,n):struct.pack_into('<I',d,i,n)
def xy(i):return tuple(v/25400 for v in struct.unpack_from('<ii',d,i))
def coords(x,y):return struct.pack('<ii',round(25400*x),round(25400*y))
def relocate(i,x,y):d[i:i+8]=coords(x,y)
def terms():
    for m in re.finditer(rb'\$TERDEFAULT\x09\0{5}\xff',d):
        p=m.end()
        if start <= p < stop:
            key=d[p+1:p+d[p]+1].decode('ascii')
            yield xy(p-31),key,p,u(p+67+d[p])
def wiremap():
    global start,stop
    start=d.index(b'ISIS CIRCUIT FILE')
    stop=d.index(b'ISIS CIRCUIT FILE',start+1)
    assert u(start-4)==stop+48 and u(stop+85)==stop
    wire={m.start()-24:[] for m in re.finditer(rb'\x7f(?:BUS )?WIRE\x00',d) if start<m.start()<stop}
    for i in range(start,stop):
        if u(i) in wire:wire[u(i)].append(i)
    assert all(len(x)==2 for x in wire.values()), [(i,v)for i,v in wire.items() if len(v)!=2]
    return wire
def add(blob):
    global stop
    pos=stop-1
    assert d[pos]==255
    d[pos:pos]=blob
    stop+=len(blob)
    setw(start-4,stop+48)
    setw(stop+85,stop)
    return pos
def new_terminal(x,y,key,side):
    a,_,p,_=next(t for t in terms() if t[1]=='RD_' and xy(t[2]+4)[0]==t[0][0]+15*side)
    assert d[p-32]==0x10
    off=add(d[p-32:p]+bytes((len(key),))+key.encode()+d[p+4:p+3+67]+bytes(4))
    relocate(off+1,x,y)
    relocate(off+33+len(key),x+side*15,y)
    return off+99+len(key)
def new_node(x,y):return add(b'\x01'+coords(x,y)+bytes(16))+9
def connect(pin1,pin2,*points):
    assert u(pin1)==u(pin2)==0
    w=add(wire_header+struct.pack('<H',len(points))+b''.join(coords(x,y)for x,y in points))
    setw(pin1,w)
    setw(pin2,w)
    print('wire',w,pin1,pin2,points)
    for a,b in zip(points,points[1:]):
        assert (a[0]==b[0])^(a[1]==b[1])
    return w
def wirekey(w):
    return d[w+34:w+34+d[w+33]].decode() if d[w+30]==1 else ''
def label_set():
    return {name for _,name,_,_ in terms() if name}
def relative_program(data):
    # Preserve the property record size and the absolute wire offsets.
    # Both CDB and DSN terminate this group with newlines reserved for edits.
    key=rb'\{PROGRAM=[A-Za-z]:[^}\r\n]+\}'
    found=re.search(key,data)
    if found is None:
        return data
    rel=b'{PROGRAM=8086_1\\Debug\\Debug.exe}'
    assert found[0].endswith(rel[9:]) and len(found[0])>len(rel)
    pos=data.index(b'{PACKAGE=DIL40}\n',found.end())+len(b'{PACKAGE=DIL40}\n')
    out=data[:found.start()]+rel+data[found.end():pos]+b'\n'*(len(found[0])-len(rel))+data[pos:]
    assert len(out)==len(data)
    return out

sources={
'E5': ('Task048255Lantern','cf06eb3a6ab411d047bdef56f44b37e3676d44917e9f985658c99a5274535eeb'),
'E6': ('Task058255Nixie','7987e5b7d93b46c93cffbae3986b9a989b968c8676ad573008faf40b240192dd'),
'E7': ('Task068255Tubes','e6cd2587fbaba3dcff3561c8a9aa4b635b88516ac1cd7dd3563cdac90ad99156'),
'E8': ('Task078253Modes','b308080a9ec1d33ea72d20403f55ece6a43ea2c784595bd85bc49ba13883be18'),
'E9': ('Task088253Lantern','169ab9bb1a89229d315cbde9284e1de76879556d3336d557cc22c4d0a4bd1a0c'),
'E10': ('Task098259Lantern','75042873e94b47afa8a4f7c614ccbf4b18851461348b74be0567ffc23825d741')}
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('input',type=Path)
parser.add_argument('output',type=Path)
args=parser.parse_args()
if not __debug__: raise SystemExit('Use Python without -O so that the file checks run.')
for tag,(stem,digest) in sources.items():
    archive=next(args.input.rglob(stem+'*.zip'))
    with ZipFile(archive) as src:
        member,=[s for s in src.namelist() if s.endswith('.pdsprj')]
        p=Path(member).name
        raw=src.read(member)
    if hashlib.sha256(raw).hexdigest()!=digest:
        raise ValueError(f'Unexpected project version in {archive}.')
    z=ZipFile(io.BytesIO(raw))
    d=bytearray(z.read('ROOT.DSN'))
    wire=wiremap()
    print(tag,p,len(wire))
    wire_header=next(d[w:w+32] for w in wire if d[w+1]==29 and d[w+24:w+32]==b'\x7fWIRE\x00\x00\x00')
    if tag=='E5':
        # U2 CS is the 14th symbol pin (6 on the package), whose net pointer was zero.
        assert xy(120025)==(210,300) and xy(u(120098)+34)==(190,160)
        assert {w for a,k,j,w in terms() if k=='CE0_'}=={144813}
        node=new_terminal(160,140,'CE0_',-1)
        connect(120102,node,(190,140),(170,140))
        assert [wirekey(w) for a,k,j,w in terms() if not k]==['PA'+str(i) for i in range(8)]
        assert [wirekey(u(120106+4*i)) for i in range(8)]==['PA'+str(i) for i in range(8)]
    elif tag=='E6':
        # A..G are short pins pointing left, COM is already grounded.
        assert xy(160607)==(290,-70) and xy(u(160660)+34)==(350,-175)
        for n in range(7):
            y=-80-10*n
            assert xy(71273+29*n-12)==(0,-10-10*n)
            name='PB'+str(n)
            assert any(wirekey(w)==name for w in wire)
            pin=new_terminal(240,y,name,-1)
            connect(160632+4*n,pin,(280,y),(250,y))
    elif tag=='E9':
        # U4 CLK1 (15) -> original clock generator. Extend its open stub.
        # Replace the unused generator label by its connected pin's name.
        assert d[85850:85852]==b'\x01?' and d.count(b'{CLOCK=100}')==1
        d=d.replace(b'{CLOCK=1.0}',b'{CLOCK=100}')
        assert d.count(b'{CLOCK=100}')==2
        assert xy(82449)==(-100,130)
        assert u(116777)==116793 and xy(116769)==(70,140)
        connect(82538,116781,(20,90),(70,90),(70,140))
        # GATE1 (14) to pull-up and switch. Make a right-angle route.
        # Split the existing switch-to-resistor wire with a junction.
        assert xy(85512+34)==(120,35) and xy(85512+42)==(120,100)
        assert wire[85512]==[85091,85508]
        jt=new_node(120,80)
        relocate(85512+42,120,80)
        setw(jt,85512);setw(85508,0)
        connect(85508,jt+4,(120,100),(120,80))
        connect(82542,jt+8,(20,80),(120,80))
        # OUT1 (13) fans out to D1 and U6.B0. Reuse the detached OUTx terminal.
        assert xy(98208)==(50,0) and u(98233)==0
        assert d[116694:116698]==b'OUTx' and u(116764)==0
        d[116694:116698]=b'OUT1'
        relocate(116662,75,70)
        relocate(116698,90,70)
        jt=new_node(50,70)
        connect(82546,jt,(20,70),(50,70))
        connect(98233,jt+4,(50,20),(50,70))
        connect(116764,jt+8,(65,70),(50,70))
        assert xy(u(105340)+34)==(420,-30)
        pin=new_terminal(470,-20,'OUT1',1)
        connect(105332,pin,(420,-20),(460,-20))
        assert [wirekey(w) for a,k,j,w in terms() if not k]==['PA'+str(i) for i in reversed(range(8))]
        # Generator label uses a length-prefixed string. Shift all affected references.
        new=wiremap()
        title=b'U4(CLK1)'
        delta=len(title)-1
        for w,refs in new.items():
            if w>85852:
                for pos in refs:setw(pos,w+delta)
        setw(start-4,stop+48+delta)
        setw(stop+85,stop+delta)
        d[85850:85852]=bytes((len(title),))+title
    d=bytearray(relative_program(bytes(d)))
    full=wiremap()
    assert len(full)-len(wire)=={'E5':1,'E6':7,'E9':7}.get(tag,0)
    for a,k,j,w in terms():
        assert w in full, (a,k,j,w)
        assert k or wirekey(w)
    target=args.output/tag/p
    target.parent.mkdir(exist_ok=True,parents=True)
    with ZipFile(target,'w') as dst:
        for meta in z.infolist():
            data=z.read(meta)
            if meta.filename=='ROOT.DSN':data=bytes(d)
            if meta.filename=='ROOT.CDB':data=relative_program(data)
            if meta.filename=='FIRMWARE/8086_1.XML':
                data=re.sub(rb'BUILDPATH="[^"]*"',b'BUILDPATH="8086_1"',data)
                ET.fromstring(data)
            assert not re.search(rb'[a-zA-Z]:[\\/]',data),meta.filename
            dst.writestr(meta,data)
    with ZipFile(target) as check:
        assert check.testzip() is None
        assert check.read('ROOT.DSN')==d
    z.close()
    print(target, 'wires',len(full),'terminals',len(list(terms())))
