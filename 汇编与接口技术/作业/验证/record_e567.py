"""Render the bytes written by each Debug.exe to an 8255 port monitor.

Run: python record_e567.py [parent-directory-of-E5-E6-E7] [--only 5 6 7]
Needs Python 3, Pillow, Unicorn and ffmpeg (or imageio-ffmpeg).
Use Microsoft YaHei on Windows or Noto Sans CJK on Linux.
"""
import argparse
from functools import lru_cache
from io import BytesIO
from pathlib import Path
import shutil
import subprocess
from PIL import Image, ImageDraw, ImageFont
from test_e567 import ROOT, PA, PB, PC, CTL, run

WIDTH, HEIGHT, FPS, S = 1280, 720, 30, 2
BG, PANEL, EDGE = '#0a1524', '#101f31', '#2b4357'
TEXT, MUTED, CYAN, GOLD = '#f1f6ff', '#a3b9cd', '#53e4d1', '#ffba76'
ON, OFF = '#ff604e', '#2d3d4b'
NAMES = {5: '程序控制流水灯', 6: '开关输入与十六进制显示', 7: '六位整数动态扫描'}
REGISTERS = {PA:'PA', PB:'PB', PC:'PC', CTL:'CTRL'}
FONT_FILES = {
    'body': ['msyh.ttc', 'NotoSansCJK-Regular.ttc'],
    'bold': ['msyhbd.ttc', 'NotoSansCJK-Bold.ttc'],
    'mono': ['consolab.ttf', 'DejaVuSansMono-Bold.ttf'],
}
FONT_DIRS = ('C:/Windows/Fonts', '/usr/share/fonts/opentype/noto', '/usr/share/fonts/truetype/dejavu')

@lru_cache(None)
def font(size, weight):
    fn = next(Path(d)/f for d in FONT_DIRS for f in FONT_FILES[weight] if (Path(d)/f).exists())
    return ImageFont.truetype(str(fn), size*S)

def rect(d, xy, fill, r=0, edge=None, width=1):
    d.rounded_rectangle(tuple(round(x*S) for x in xy), radius=r*S,
                        fill=fill, outline=edge, width=width*S)

def label(d, x, y, msg, size=22, color=TEXT, weight='body', anchor='lm'):
    d.text((round(x*S), round(y*S)), str(msg), font=font(size, weight), fill=color, anchor=anchor)

def mono(d, x, y, msg, size=24, color=TEXT, anchor='mm'):
    label(d, x, y, msg, size, color, 'mono', anchor)

def panel(n, ctrl, output, step, total):
    """Shared header, last OUT instruction and event time scale."""
    assert ctrl[0] == CTL
    port, byte = output
    im = Image.new('RGB', (WIDTH*S, HEIGHT*S), BG)
    d = ImageDraw.Draw(im)
    mono(d, 54, 61, f'E{n}', 43, CYAN, 'lm')
    label(d, 133, 57, NAMES[n], 35, TEXT, 'bold')
    label(d, 1226, 58, 'Unicorn 16 位端口仿真', 23, CYAN, 'bold', 'rm')
    mono(d, 55, 115, '8086_1/Debug/Debug.exe', 21, MUTED, 'lm')
    label(d, 394, 112, f'8255 方式 0     控制口 {ctrl[0]:02X}H 写入 {ctrl[1]:02X}H', 20, MUTED)
    rect(d, (51, 151, 1229, 452), PANEL, 17, EDGE)
    rect(d, (888, 179, 890, 425), EDGE)
    label(d, 930, 198, '当前端口写入', 21, MUTED)
    mono(d, 930, 252, f'{REGISTERS[port]}  {port:02X}H', 30, TEXT, 'lm')
    mono(d, 930, 315, f'{byte:02X}H', 57, CYAN, 'lm')
    mono(d, 930, 373, f'{byte:08b}', 28, TEXT, 'lm')
    label(d, 53, 668, '按端口事件回放，停留时间仅为便于观察。', 19, MUTED)
    mono(d, 1226, 671, f'{step:02d} / {total:02d}', 22, MUTED, 'rm')
    rect(d, (53, 634, 1226, 637), EDGE)
    rect(d, (53, 634, 53 + int(1173*step/total), 637), CYAN)
    return im, d

def segment(d, x, y, code, unit, split=False):
    """Draw an active-high seven-segment pattern; E7 splits the middle bar."""
    w, t = 6*unit, .88*unit
    def bar(x0, y0, ln, vert, lit):
        a = t*.56
        p = [(0,0),(a,-t/2),(ln-a,-t/2),(ln,0),(ln-a,t/2),(a,t/2)]
        if vert:
            p = [(v,u) for u,v in p]
        d.polygon([(round((x0+u)*S),round((y0+v)*S)) for u,v in p], ON if lit else OFF)
    for bit,(u,v,vert) in enumerate([(0,0,0),(1,0,1),(1,1,1),(0,2,0),(0,1,1),(0,0,1)]):
        bar(x+w*u+(1-vert)*t*.30, y+w*v+vert*t*.30, w-.60*t, vert, code>>bit & 1)
    if split:
        for k in (0,1):
            bar(x+w*k/2+t*.25, y+w, w/2-t*.50, False, code>>(6+k) & 1)
    else:
        bar(x+t*.30, y+w, w-.60*t, False, code>>6 & 1)

def timeline(d, heading, cells, index):
    label(d, 54, 493, heading, 22, TEXT, 'bold')
    width = 1174 / len(cells)
    for i,(top,bottom) in enumerate(cells):
        x = 53 + width*(i+.5)
        focus = i == index
        if focus:
            rect(d, (x-width/2+3,526,x+width/2-3,610), '#143d43', 8, CYAN)
        mono(d, x, 551, top, 25, CYAN if focus else TEXT)
        mono(d, x, 587, bottom, 21, TEXT if focus else MUTED)

def lamps(root):
    ctrl, *writes = run(5, 30, root=root)
    ids = [1,2,3,5,6,7,8,9]   # Schematic 3.2 has no D4.
    for j,(port,code) in enumerate(writes):
        assert port == PA and code in [1<<k for k in range(8)]
        im,d = panel(5,ctrl,(port,code),j+1,len(writes))
        label(d, 92, 198, 'PA 高电平点亮对应灯', 22, TEXT, 'bold')
        for k,number in enumerate(ids):
            x = 139 + 94*k
            lit = bool(code & (1<<k))
            mono(d,x,253,f'D{number}',24,GOLD if lit else MUTED)
            for r,c in [(38,'#50333c' if lit else '#192b3c'),
                        (30,'#a84042' if lit else EDGE),(24,ON if lit else OFF)]:
                rect(d,(x-r,313-r,x+r,313+r),c,r)
            if lit:
                rect(d,(x-12,298,x-2,308),'#ffb29a',5)
            mono(d,x,382,'PA'+str(k),21,TEXT if lit else MUTED)
        k = code.bit_length()-1
        label(d,930,411,f'D{ids[k]} 亮，其他灯灭',20,GOLD)
        start = min(j//14,1)*14
        cells = [(f'D{ids[b.bit_length()-1]}', f'{b:02X}') for _,b in writes[start:start+15]]
        timeline(d,f'第 {start//14+1} 次往返     灯号与 PA 输出码（十六进制）',cells,j-start)
        yield im,15

def switches(root):
    values = list(range(16))
    ctrl,*writes = run(6,17,values,root)
    for i,(port,code) in enumerate(writes):
        assert port == PB
        im,d = panel(6,ctrl,(port,code),i+1,len(writes))
        label(d, 91, 198, 'PA 输入     断开为 1，闭合为 0', 22, TEXT, 'bold')
        label(d, 712, 198, '共阴数码管', 21, MUTED, 'body','mm')
        for j in range(4):
            k,x = 3-j,149+104*j
            bit = values[i]>>k & 1
            mono(d,x,255,'PA'+str(k),22,MUTED)
            rect(d,(x-21,282,x+21,355),'#245153' if bit else EDGE,21)
            y = 303 if bit else 334
            rect(d,(x-14,y-14,x+14,y+14),CYAN if bit else MUTED,14)
            mono(d,x,392,str(bit),30,CYAN if bit else TEXT)
        segment(d,670,242,code,14)
        label(d,930,411,f'输入 PA = {values[i]:02X}H',20,GOLD)
        timeline(d,'输入值与 PB 段码（十六进制）',[(f'{a:X}',f'{b:02X}') for a,(_,b) in zip(values,writes)],i)
        yield im,24

def tubes(root):
    ctrl,*events = run(7,55,root=root)    # One reference scan plus two visible scans.
    segments = [0]*6
    previous = []
    selected = None
    for j,(port,code) in enumerate(events):
        if port == PC:
            mask = (~code) & 0x3f
            assert mask in [1<<k for k in range(6)]
            selected = mask.bit_length()-1
            phase = '选通新位'
        elif port == PB:
            if code:
                assert selected is not None
                segments[selected] = code
            phase = '点亮段码' if code else '切换前消隐'
            active = code
        if j>=18:
            im,d = panel(7,ctrl,(port,code),j-17,len(events)-18)
            label(d,92,198,'瞬时输出     PC 低电平选通一位',22,TEXT,'bold')
            for k in range(6):
                x = 158 + k*124
                segment(d,x-32,238,active if k==selected else 0,10.5,True)
                if k==selected:
                    rect(d,(x-43,388,x+43,424),'#164049',8)
                mono(d,x,408,'PC'+str(k),21,CYAN if k==selected else MUTED)
            label(d,930,411,phase,20,GOLD)
            label(d,55,525,'上一帧合成',24,TEXT,'bold')
            label(d,55,572,'从左到右依次扫描六位',20,MUTED)
            for k,c in enumerate(previous):
                x = 410+k*141
                segment(d,x-20,487,c,6.5,True)
                mono(d,x,598,f'{c:02X}H',19,MUTED)
            yield im,22 if active else 4
        if j%18==17:
            previous=segments.copy()

def write_video(n, frames, root):
    ffmpeg = shutil.which('ffmpeg')
    if not ffmpeg:
        import imageio_ffmpeg
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    out = root/f'E{n}'/'端口仿真.mp4'
    args=[ffmpeg,'-hide_banner','-loglevel','error','-y','-f','image2pipe','-vcodec','png',
          '-r',str(FPS),'-i','-','-an','-c:v','libx264','-preset','fast','-crf','16',
          '-pix_fmt','yuv420p','-movflags','+faststart',str(out)]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as p:
        for im, repeat in frames:
            stream = BytesIO()
            im.resize((WIDTH,HEIGHT),Image.Resampling.LANCZOS).save(stream,'PNG',compress_level=1)
            p.stdin.write(stream.getvalue()*repeat)
        p.stdin.close()
        if p.wait():
            raise RuntimeError(f'ffmpeg failed for E{n}')
    print(out, flush=True)

if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('root',nargs='?',type=Path,default=ROOT)
    parser.add_argument('--only',nargs='+',type=int,choices=(5,6,7),default=[5,6,7])
    args=parser.parse_args()
    for n in args.only:
        write_video(n,{5:lamps,6:switches,7:tubes}[n](args.root),args.root)
