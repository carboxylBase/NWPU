"""Export the measured port B trace from the assignment 2 MZ file as a video."""
from pathlib import Path
from shutil import which
import subprocess
from PIL import Image, ImageDraw
from record_e567 import BG, PANEL, TEXT, MUTED, EDGE, CYAN, S, rect, label, mono
from test_h2 import run

root = Path(__file__).resolve().parents[1] / "大作业2"
trace = run(root / "ProteusPrj交通灯模拟/8086_1/Debug/Debug.exe", 67)
colors = {1: "#ff6355", 2: "#ffce54", 4: "#48df9c", 7: "#c8d6ec"}
words = {1: "红灯", 2: "黄灯", 4: "绿灯", 7: "全亮"}
states = {0x3f:"初始化", 0x0c:"南北通行", 0x0a:"南北黄灯", 0x21:"东西通行", 0x11:"东西黄灯"}
fps = 12
ffmpeg = which("ffmpeg")
if not ffmpeg:
    from imageio_ffmpeg import get_ffmpeg_exe
    ffmpeg = get_ffmpeg_exe()

def frame(t):
    pb = trace[t]["pb"]
    im = Image.new("RGB", (1280*S, 720*S), BG)
    d = ImageDraw.Draw(im)
    label(d, 56, 57, "十字路口交通灯控制", 36, TEXT, "bold")
    label(d, 1224, 55, "Unicorn 8086  端口级仿真", 23, CYAN, "bold", "rm")
    label(d, 56, 112, "8253  输入 6 Hz       OUT0 每秒触发一次 IR0       8259  中断向量 40H", 21, MUTED)
    label(d, 1224, 112, "仿真时间   3 倍速回放", 21, MUTED, anchor="rm")
    rect(d, (54,154,1226,431), PANEL, 16, EDGE)
    rect(d, (768,180,770,405), EDGE)
    for row, (name, val) in enumerate([("南北方向",pb & 7), ("东西方向",pb >> 3)]):
        y = 231 + row*121
        label(d, 92, y, name, 26, TEXT, "bold")
        for i, bit in enumerate([1,2,4]):
            x = 317 + i*117
            lit = val & bit
            d.ellipse(((x-40)*S,(y-40)*S,(x+40)*S,(y+40)*S),
                      fill=colors[bit] if lit else "#233549", outline=EDGE, width=2*S)
            label(d,x,y-1,words[bit][0],25,BG if lit else MUTED,"bold","mm")
        label(d,661,y,words[val],25,colors[val],"bold","mm")
    label(d,818,206,states[pb],30,TEXT,"bold")
    mono(d,1177,211,f"t = {t:02d} s",29,CYAN,"rm")
    label(d,818,277,"8255 B 口    62H",23,MUTED)
    mono(d,1177,278,f"{pb:02X}H",31,CYAN,"rm")
    for i in range(8):
        bit = 7-i
        on = (pb >> bit)&1
        x = 836+46*i
        rect(d,(x-19,327,x+19,369),"#154642" if on else BG,6,EDGE)
        mono(d,x,349,on,26,CYAN if on else MUTED)
        mono(d,x,391,"B"+str(bit),16,MUTED)
    label(d,55,479,"灯态记录",24,TEXT,"bold")
    label(d,1225,479,"启动全亮后进入 32 秒循环",21,MUTED,anchor="rm")
    for row, name in enumerate(("南北","东西")):
        y=527+row*49
        label(d,55,y+18,name,21,MUTED)
        rect(d,(146,y,1224,y+36),PANEL,3,EDGE)
        for event in trace[:t+1]:
            x=146+event["t"]*15.85
            code=(event["pb"]>>(row*3))&7
            rect(d,(x,y,x+15.85,y+36),colors[code])
    for k in [0,3,15,20,30,35,47,52,62,67]:
        x=146+k*15.85
        mono(d,x,643,k,19,MUTED)
        rect(d,(x,619,x+1,625),MUTED)
    label(d,55,686,"时间 / s",18,MUTED)
    label(d,1224,686,"由 Debug.exe 的端口写入记录生成",18,MUTED,anchor="rm")
    return im.resize((1280,720),Image.Resampling.LANCZOS).tobytes()

args=[ffmpeg, "-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24",
      "-s","1280x720","-r",str(fps),"-i","-","-an","-c:v","libx264",
      "-crf","16","-pix_fmt","yuv420p","-movflags","+faststart",str(root/"端口仿真.mp4")]
with subprocess.Popen(args,stdin=subprocess.PIPE) as p:
    for tick in range(len(trace)):
        p.stdin.write(frame(tick)*(4 if tick<67 else 18))
    p.stdin.close()
    if p.wait():
        raise RuntimeError("ffmpeg failed")
