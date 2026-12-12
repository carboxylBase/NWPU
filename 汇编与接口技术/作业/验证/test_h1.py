"""Rebuild and execute the decoder with 46 datasets. Requires JWasm and DOSBox-X."""
from pathlib import Path
import subprocess, os, string, random, sys, tempfile
tmp = tempfile.TemporaryDirectory()
p = Path(tmp.name)
exp = p / "dos"
exp.mkdir()
src = next((Path(__file__).resolve().parents[1] / "大作业1").glob("*.asm"))
jwasm, dosbox = sys.argv[1:3]
abc = string.ascii_lowercase
key = 'qwertyuiopasdfghjklzxcvbnm'
original = 'o ight vt eqf qeiotct uggr ukqrtl of zit yofqs tbqdl.'
checks = [('DECODE',key,original),('ABC',key,key),('MIXED',key,'QqMm 09!? []'),('SWAP',abc[::-1],'abc xyz 123!'), ('EMPTY',key,''),('LONG',key,key*8)]
rng=random.Random(7)
for i in range(40):
    checks.append(('T%02d' % i,''.join(rng.sample(abc,26)),''.join(rng.choices(abc+abc.upper()+'.,? #0123456789', k=50))))
source = src.read_text('ascii')
assert original in source and key in source
for name,k,enc in checks:
    fn = src.name if name=='DECODE' else f'{name}.asm'
    if name=='DECODE':
        (exp/fn).write_bytes(src.read_bytes())
    else:
        cipher_string = ','.join([f"'{enc[i:i+56]}'" for i in range(0,len(enc),56)]+["'$'"])
        simple = source.replace(key,k).replace("'"+original+"','$'", cipher_string)
        (exp/fn).write_text(simple, encoding='ascii')
    proc = subprocess.run([jwasm, '-0', '-mz', '-Zne', '-Fo'+name+'.EXE', fn], cwd=exp, capture_output=True)
    if proc.returncode:
        print(proc.stdout,proc.stderr)
        raise RuntimeError(name)
    if name=='DECODE': print(proc.stdout.decode())
conf='''[sdl]
output=surface
autolock=false
[dosbox]
fastbioslogo=true
startbanner=false
keyboard hook=false
[mixer]
nosound=true
[autoexec]
@echo off
mount c "'''+str(exp)+'''"
c:
'''+ '\n'.join(f'{n} > {n}.txt' for n,k,c in checks)+'''
exit
'''
(p/'capture.conf').write_text(conf,'ascii')
result = subprocess.run([dosbox,'-nopromptfolder','-silent','-noconsole','-fastlaunch','-time-limit','15','-conf','capture.conf'],cwd=p,env=dict(os.environ,SDL_AUDIODRIVER='dummy',SDL_VIDEODRIVER='dummy'),creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),capture_output=True,timeout=26)
(p/'run.log').write_bytes(result.stderr)
result.check_returncode()
for n,k,c in checks:
    s=(exp/(n+'.txt')).read_text('ascii')
    plain=c.translate(str.maketrans(k,abc))
    assert s == 'Alphabet : '+k+'\nEncoded  : '+c+'\nDecoded  : '+plain+'\n', (n,s,plain)
    if n in ['DECODE','ABC','MIXED','EMPTY','SWAP']: print(n, s)
print(f'PASSED {len(checks)} cases')
tmp.cleanup()
