"""Render CPU/port traces from actual MZ files, not a GUI screen capture.

Usage: python record_e8910.py [directory containing E8, E9, E10] [--task N]
Requires Python, Pillow, Unicorn, ffmpeg (or imageio-ffmpeg).
On Linux, override CJK_FONT, CJK_BOLD, MONO_FONT and MONO_BOLD with font paths.
"""
from functools import lru_cache
from pathlib import Path
import argparse
import os
import shutil
import subprocess

from PIL import Image, ImageDraw, ImageFont
from test_e8910 import Machine, pit, lantern, pic

W, H, FPS = 1280, 720, 20
BG, PANEL, EDGE = "#0b1420", "#111f2e", "#284052"
TXT, SUB, MUTED = "#f3f7fb", "#acbfd1", "#7c9aac"
MINT, GOLD, BLUE, PINK = "#40e6be", "#fec46d", "#76bfff", "#f286a1"
FONTS = [os.getenv(name, "C:/Windows/Fonts/" + file)
         for name, file in zip(("CJK_FONT", "CJK_BOLD", "MONO_FONT", "MONO_BOLD"),
                               ("msyh.ttc", "msyhbd.ttc", "consola.ttf", "consolab.ttf"))]


@lru_cache(None)
def font(size, face):
    return ImageFont.truetype(FONTS[face], size)


def txt(x, y, s, size=22, color=TXT, face=0, anchor="lm"):
    draw.text((x, y), str(s), font=font(size, face), fill=color, anchor=anchor)


def line(x, y, x1, y1, color=EDGE, width=1):
    draw.line([(x, y), (x1, y1)], fill=color, width=width)


def panel(x, y, x1, y1):
    draw.rounded_rectangle((x, y, x1, y1), 13, fill=PANEL, outline=EDGE, width=1)


def lamp(x, y, on, tone=GOLD, r=20):
    for scale, col in ((1.35, "#33404a" if on else BG), (1.08, EDGE), (1, BG),
                       (.84, tone if on else "#213244"), (.57, "#ffedae" if on else "#2e4052")):
        s = int(scale*r)
        draw.ellipse((x-s, y-s, x+s, y+s), fill=col)


def title(n, text, sub, extra):
    global frame, draw
    frame = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(frame)
    txt(45, 52, f"E{n}", 37, MINT, 3)
    txt(136, 49, text, 34, TXT, 1)
    txt(1235, 50, "本地 Unicorn 端口级仿真", 24, MINT, 1, "rm")
    txt(46, 102, sub, 20, SUB)
    txt(1235, 102, extra, 23, TXT, 3, "rm")
    line(45, 647, 1235, 647)
    txt(45, 683, "8086 机器码执行记录", 19, SUB)
    txt(261, 683, "外设按端口模型推演", 19, MUTED)
    txt(1235, 683, "汇编与接口技术     2023301053    黄知远", 19, SUB, 0, "rm")


def waves(trace, tick, rows, y0, step):
    x0, dx = 178, 100
    top, bottom = y0-28, y0+(len(rows)-1)*step+28
    for sec in range(11):
        x = x0 + sec*dx
        line(x, top, x, bottom, EDGE)
        txt(x, bottom+24, str(sec), 19, SUB, 2, "mm")
    txt(67, bottom+24, "时间 / s", 18, SUB)
    for idx, (key, label, tone) in enumerate(rows):
        y = y0 + step*idx
        txt(68, y, label, 23, tone, 3)
        pts, last = [], None
        for i, sample in enumerate(trace):
            val = sample[key]
            if i and val == last:
                continue
            if i:
                pts.append((x0+i, pts[-1][1]))
            pts.append((x0+i, y + (16 if not val else -16)))
            last = val
        pts.append((x0+1000, pts[-1][1]))
        draw.line(pts, "#3e5569", width=2)
        section = [p for p in pts if p[0] <= x0+tick]
        section.append((x0+tick, section[-1][1]))
        draw.line(section, tone, width=2 if key=="d1" else 3)
        txt(1210, y, trace[tick][key], 23, tone, 3, "mm")
    x = x0+tick
    line(x, top-6, x, bottom+4, TXT, 1)
    draw.polygon(((x-6, top-8), (x+6, top-8), (x, top+1)), fill=TXT)


def e8(traces, frame_index):
    # Hold the first 10 ms pulse for one second, with a visible annotation.
    half = frame_index >= 12*FPS
    hold = not half and FPS <= frame_index < 2*FPS
    if half:
        tick = min(1000, (frame_index-12*FPS)*10)
    else:
        tick = 99 if hold else min(1000, (frame_index - (FPS if frame_index >= 2*FPS else 0))*5)
    tr = traces[half]
    sample = tr[tick]
    path = "Half.exe" if half else "Debug.exe"
    mode = "方式 3，亮灭各 1 秒" if half else "方式 2，每秒一个低脉冲"
    title(8, "8253 工作模式与级联分频", f"{path}     CLK0、CLK2 共用 100 Hz 时钟       OUT0 驱动 CLK1",
          f"t = {tick/100:5.2f} s")
    panel(45, 137, 717, 330)
    for i, (key, a, b) in enumerate([("d1", "D1", mode), ("d2", "D2", "每四个 OUT0 周期点亮一次"),
                                     ("d3", "D3", "GATE2 上升沿触发，点亮 3 秒")]):
        y = 175+i*59
        lamp(85, y, sample[key], r=17)
        txt(125, y, a, 23, TXT, 3)
        txt(184, y, b, 21, SUB)
        txt(684, y, "亮" if sample[key] else "灭", 21,
            GOLD if sample[key] else MUTED, 1, "rm")
    panel(735, 137, 1235, 330)
    txt(760, 171, "D1 方波" if half else "D1 低脉冲放大", 21, TXT, 1)
    txt(1208, 171, "0.5 Hz" if half else "1 Hz", 24, MINT, 3, "rm")
    t1, t2 = (50, 250) if half else (97, 102)
    def xmap(k):
        return 762+round((k-t1)/(t2-t1)*440)
    pts = []
    for i in range(t1, t2+1):
        x, y = xmap(i), 211 if tr[i]["d1"] else 250
        if pts:
            pts.append((x, pts[-1][1]))
        pts.append((x, y))
    draw.line(pts, MINT, width=3)
    lo, hi = (100, 200) if half else (99, 100)
    txt((xmap(lo)+xmap(hi))//2, 228, "1 s" if half else "10 ms", 21, GOLD, 3, "mm")
    for i in (lo, hi):
        txt(xmap(i), 268, f"{i/100:.2f}", 18, SUB, 2, "mm")
    caption = "低脉冲定格，实际时长 10 ms" if hold else (
        "4EH ← 16H      48H ← C8H     两倍速" if half else "4EH ← 14H      48H ← 64H")
    txt(985, 305, caption, 19, GOLD if hold else SUB, 0, "mm")
    panel(45, 345, 1235, 628)
    waves(tr, tick, [("d1", "D1", MINT), ("d2", "D2", BLUE), ("gate2", "GATE2", PINK),
                     ("d3", "D3", GOLD)], 391, 54)


def e9(trace, frame_index):
    tick = min(1000, frame_index*5)
    row = trace[tick]
    title(9, "8253 定时流水灯", "Debug.exe     CLK1 = 100 Hz      4EH ← 56H      4AH ← 64H",
          f"t = {tick/100:5.2f} s")
    panel(45, 137, 1235, 323)
    txt(69, 173, "74LS373  灯码输出", 22, TXT, 1)
    txt(1204, 173, f"50H  ←  {row['led']:02X}H       {row['led']:08b}", 25, GOLD, 3, "rm")
    for i in range(8):
        x = 143+i*142
        on = row["led"] & (128>>i)
        lamp(x, 237, on, r=26)
        txt(x, 292, f"D{i+4}   PA{7-i}", 21, GOLD if on else SUB, 3, "mm")
    panel(45, 340, 1235, 628)
    txt(69, 375, "74LS245  采样与移位", 22, TXT, 1)
    txt(1204, 375, f"40H.D0 = {row['out1']}     已检测 {tick//100} 个上升沿", 21, MINT, 0, "rm")
    waves(trace, tick, [("out1", "OUT1", MINT)], 439, 50)
    line(70, 512, 1208, 512)
    txt(69, 544, "灯码", 20, SUB)
    for i in range(11):
        txt(178+100*i, 544, f"{trace[100*i]['led']:02X}", 23, GOLD if i==tick//100 else (
            TXT if i*100<tick else MUTED), 3, "mm")
    change = "刚检测到上升沿，灯光移动一步。" if tick>=100 and tick%100<30 else (
        "保持高电平，等待 OUT1 先变低。" if row["out1"] else "已检测到低电平，等待下一次上升沿。")
    txt(69, 594, change, 20, SUB)
    txt(1204, 594, f"ROL BL, 1     {row['led']:02X}H", 22, BLUE, 3, "rm")


def e10(trace, frame_index):
    j = min(len(trace)-1, frame_index // 22)
    row = trace[j]
    title(10, "8259 中断驱动流水灯", "Debug.exe     8259 单片、电平触发、普通 EOI、从片缓冲",
          f"IRQ0   {j:02d} / 10")
    panel(45, 137, 325, 628)
    txt(70, 173, "74LS373", 24, TXT, 3)
    txt(298, 173, "68H", 23, GOLD, 3, "rm")
    for i in range(8):
        y = 222+i*53
        on = row["led"] & (1<<i)
        lamp(90, y, on, r=15)
        txt(134, y, f"Q{i}", 22, GOLD if on else SUB, 3)
        txt(289, y, f"{1<<i:02X}H", 23, GOLD if on else MUTED, 3, "rm")
    panel(345, 137, 1235, 376)
    txt(372, 173, "本次端口记录", 22, TXT, 1)
    txt(1204, 173, "INT 40H      IVT 0000:0100H", 22, BLUE, 3, "rm")
    line(372, 201, 1205, 201)
    if j:
        reads = " ".join(str(v) for v in row["reads"])
        left = f"68H  ←  {row['led']:02X}H"
        right = f"IRR.D0      {reads}"
        report = f"60H  ←  {row['eoi']:02X}H"
        message = "请求位清零后发送 EOI，执行 IRET"
    else:
        left = "60H  ←  1BH"
        right = "62H  ←  40H  09H  FEH"
        report = "68H  ←  01H"
        message = "只开放 IR0，先点亮最顶端的灯"
    txt(374, 247, left, 28, GOLD, 3)
    txt(679, 247, right, 26, TXT, 3)
    txt(374, 320, report, 28, MINT, 3)
    txt(679, 320, message, 22, SUB)
    panel(345, 394, 1235, 628)
    txt(372, 430, "灯码轨迹", 22, TXT, 1)
    txt(1204, 430, "每次中断向上移一位，顶端回到底端", 20, SUB, 0, "rm")
    for i, item in enumerate(trace):
        x = 400+i*78
        if i == j:
            draw.rounded_rectangle((x-30, 468, x+30, 556), 9, fill="#29443e")
        txt(x, 491, str(i), 19, MINT if i==j else MUTED, 2, "mm")
        txt(x, 533, f"{item['led']:02X}" if i<=j else "--", 26,
            GOLD if i==j else TXT if i<j else MUTED, 3, "mm")
    txt(372, 594, "横轴为注入的 IR0 请求次数", 19, SUB)
    txt(1204, 594, "ROR AL, 1" if j else "STI", 22, BLUE, 3, "rm")


def render(n, root, encoder):
    directory = root / f"E{n}"
    exe = directory / "8086_1" / "Debug" / "Debug.exe"
    trace = {8: pit, 9: lantern, 10: pic}[n](Machine(exe))
    if n == 8:
        trace = [trace, pit(Machine(exe.with_name("Half.exe")))]
    output = directory / "端口仿真.mp4"
    cmd = [encoder, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-an",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-threads", "3",
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for idx in range(FPS*(18 if n == 8 else 12)):
            {8: e8, 9: e9, 10: e10}[n](trace, idx)
            proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("ffmpeg failed")
    print(output, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", nargs="?", type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument("--task", type=int, choices=[8, 9, 10])
    args = parser.parse_args()
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        import imageio_ffmpeg
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    for n in ([args.task] if args.task else [8, 9, 10]):
        render(n, args.root, ffmpeg)
