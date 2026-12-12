"""Connect the traffic light circuit from the original assignment 2 archive.
The output project shares a directory with 8086_1. No installed Proteus is
required for these static checks. Run the resulting project separately to
verify device models and timing in Proteus.
"""
import io, argparse
from pathlib import Path
from zipfile import ZipFile
import re, struct, hashlib, xml.etree.ElementTree as ET
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('archive',type=Path,help='Original assignment 2 .zip')
parser.add_argument('output',type=Path,help='Destination project directory')
args=parser.parse_args()
if not __debug__: raise SystemExit('Use Python without -O to run the checks.')
with ZipFile(args.archive) as src:
    member,=[name for name in src.namelist() if name.endswith('.pdsprj')]
    raw=src.read(member)
assert hashlib.sha256(raw).hexdigest()=='1a97d6fdcdcc3bf2bbfdd3784485b1ee45a444990dc28576e119676608d15c28'
target=args.output/Path(member).name
target.parent.mkdir(parents=True,exist_ok=True)
source=io.BytesIO(raw)
dsn=bytearray(ZipFile(source).read('ROOT.DSN'))
u32=lambda d,p:struct.unpack_from('<I',d,p)[0]
put32=lambda d,p,x:struct.pack_into('<I',d,p,x)
xy=lambda d,p:tuple(v//25400 for v in struct.unpack_from('<ii',d,p))
patchxy=lambda d,p,x,y:struct.pack_into('<ii',d,p,x*25400,y*25400)
def wiremap(d):
    section=d.index(b'ISIS CIRCUIT FILE')
    stop=d.index(b'ISIS CIRCUIT FILE',section+50)
    assert u32(d,section-4)==stop+48
    assert u32(d,stop+85)==stop
    wire={m.start()-24:[] for m in re.finditer(rb'\x7f(?:BUS )?WIRE\x00',d) if section < m.start() < stop}
    for i in range(section,stop):
        k=u32(d,i)
        if k in wire:wire[k].append(i)
    assert all(len(a)==2 for a in wire.values())
    return wire
def terminals(d):
    for m in re.finditer(rb'\$TERDEFAULT\x09\0{5}\xff',d):
        p=m.end()
        if p>111366:yield xy(d,p-31),p,d[p+1:p+1+d[p]].decode()
def add_xy(p,coord):patchxy(dsn,p,*coord)
changes={}
def offset(n):return n+sum(len(s) for i,s in changes.items() if i<=n)
# Connect existing unnamed terminals to the named decoder outputs, timer net and PB bus.
labels={(-210,-240):'CE2_', (205,140):'CE4_',(-90,-290):'CE1_',(-410,-200):'OUT0',
    (290,-110):'PB0',(320,-110):'PB1',(350,-110):'PB2',
    (430,-200):'PB3',(430,-230):'PB4',(430,-260):'PB5'}
untitled={coord:p for coord,p,net in terminals(dsn) if not net}
assert untitled.keys()==labels.keys()
for coord,p in untitled.items():
    key=labels[coord].encode()
    changes[p+1]=key
    dsn[p]=len(key)
# Change CLK0 generator to 6 Hz (active property and displayed default).
assert dsn.count(b'{CLOCK=100}')==1 and dsn.count(b'{CLOCK=1.0}')==1
dsn=dsn.replace(b'{CLOCK=100}',b'{CLOCK=6.0}').replace(b'{CLOCK=1.0}',b'{CLOCK=6.0}')
# A split of the OUT0->D0 wire at the y-coordinate of CLK1.  The delivered
# CLK1 wire already has an open single-wire junction: move it onto the branch,
# keeping its existing wire reference, then connect both parts of the D0 leg.
wire=wiremap(dsn)
assert len(wire)==238
assert dsn[155895]==1 and xy(dsn,155896)==(70,-180)
assert xy(dsn,155920+42)==(70,-180)
assert xy(dsn,157024+34)==(80,-250) and xy(dsn,157024+42)==(80,-160)
assert wire[157024]==[155704,156916]
assert u32(dsn,155904)==155920 and dsn[155908:155920]==bytes(12)
add_xy(155896,(80,-180))
add_xy(155920+42,(80,-180))
add_xy(157024+42,(80,-180))
branch=dsn[157024:157074]
patchxy(branch,34,80,-180)
patchxy(branch,42,80,-160)
changes[157074]=branch
for pos,addr in wire.items():
    for a in addr:
        put32(dsn,a,offset(pos))
put32(dsn,155908,offset(157024))
put32(dsn,155912,offset(157024)+50)
put32(dsn,156916,offset(157024)+50)
for a in (111362,157316):put32(dsn,a,offset(u32(dsn,a)))
for p,add in sorted(changes.items(),reverse=True):dsn[p:p]=add
check=wiremap(dsn)
assert len(check)==239
assert {k:label for k,_,label in terminals(dsn) if k in labels}==labels
print('verified wires',len(check),'references',sum(map(len,check.values())))
for coord,p,name in terminals(dsn):
    if coord in labels:
        j=u32(dsn,p+67+len(name))
        assert j in check
        print(name,coord,xy(dsn,j+34),xy(dsn,j+42))
for k in [offset(155920),offset(157024),offset(157024)+50]:
    print('CLK1 junction',xy(dsn,k+34),xy(dsn,k+42),check[k])
with ZipFile(source) as old,ZipFile(target,'w') as new:
    for info in old.infolist():
        record=old.read(info)
        if info.filename=='ROOT.DSN':record=bytes(dsn)
        elif info.filename=='FIRMWARE/8086_1.XML':
            record=re.sub(rb'BUILDPATH="[^"]*"',b'BUILDPATH="8086_1"',record)
            ET.fromstring(record)
        new.writestr(info,record)
assert ZipFile(target).testzip() is None
print(target,target.stat().st_size)
