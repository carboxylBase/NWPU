#!/usr/bin/env python3
"""按个人原包重建五关，在课程 Linux 虚拟机中无参数离线运行。"""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import shutil
from struct import pack, unpack_from
import subprocess as sp
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parent
archives = list(ROOT.glob('linklab-*.tar'))
if len(archives) != 1:
    raise SystemExit('请在同一目录中放入本题的唯一个人原包 linklab-学号.tar')
ARCHIVE = archives[0]
DIGEST = '64cea659d7c42e7f111a4f9914fa12b8e88e382f17a164970dc7aa57b6c26a2d'
SID = ARCHIVE.stem[len('linklab-'):].encode('utf-8')
if len(SID) != 10 or not SID.isdigit():
    raise SystemExit('原包文件名应含十位学号')
NAMES = ['main.o'] + ['phase%d.o' % i for i in range(1, 6)]


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def originals():
    require(sha256(ARCHIVE.read_bytes()).hexdigest() == DIGEST, '个人包哈希不符，停止')
    with tarfile.open(str(ARCHIVE), 'r:') as f:
        require(sorted(f.getnames()) == sorted(NAMES), '个人包文件名不符')
        return {n: f.extractfile(n).read() for n in NAMES}


def apply_phases(src, work):
    # 以下文件偏移只适用上面校验过的个人包，均用 readelf -WS 核对。
    obj = {n: bytearray(src[n]) for n in NAMES}

    # 1. 两条 .data 重定位都指向节内 0x26，结束符也要写进去。
    pos = 0x60 + 0x26
    obj['phase1.o'][pos:pos + 11] = SID + b'\0'

    # 2. 由汇编器计算同一节内的调用距离，保留原有函数及首尾。
    words = unpack_from('<3I', SID + bytes(2))
    flags = ['--defsym=ID%d=%d' % (i, word) for i, word in enumerate(words)]
    sp.check_call(['as', '--32'] + flags + [str(ROOT / 'phase2.s'), '-o', 'part.o'],
                  cwd=str(work))
    sp.check_call(['objcopy', '-O', 'binary', '-j', '.text', 'part.o', 'part.bin'],
                  cwd=str(work))
    fragment = (work / 'part.bin').read_bytes()[0x2d:]
    start, end = 0x34 + 0x2d, 0x34 + 0x6b
    require(0 < len(fragment) <= end - start, '第二关超出填空区')
    require(src['phase2.o'][start:end] == b'\x90' * (end - start), '第二关原填空区不符')
    obj['phase2.o'][start:start + len(fragment)] = fragment

    # 3. 独立编译强定义，原 phase3.o 逐字节不变。
    digits = ['-DD%d=%d' % (i, digit) for i, digit in enumerate(SID)]
    sp.check_call(['gcc', '-m32', '-std=c99', '-Wall', '-Wextra', '-Werror', '-c'] +
                  digits + [str(ROOT / 'phase3_patch.c'), '-o', 'phase3_patch.o'], cwd=str(work))

    # 4. CLK... 是 switch 的输入。目标均为原 .text 内已有的 case。
    cases = {ord('0'): 0x65, ord('1'): 0xfe, ord('2'): 0xce,
             ord('3'): 0xc8, ord('5'): 0xe6}
    for letter, digit in zip(b'CLKEVUJIXW', SID):
        pos = 0x1a0 + 4 * (letter - ord('A'))
        obj['phase4.o'][pos:pos + 4] = pack('<I', cases[digit])

    # 5. Elf32_Rel 各占 8 字节。只填原表中的零项，不改变代码、数据或记录顺序。
    # 每项按 文件位置、节内偏移、符号表索引、类型 排列。
    # 1 是 R_386_32，2 是 R_386_PC32。
    missing = [
        (0x4f0, 0x09, 10, 1),  # mwhNvm
        (0x4f8, 0x15,  5, 1),  # .rodata
        (0x500, 0x5a,  9, 2),  # transform_code
        (0x518, 0xab, 12, 1),  # CODE
        (0x528, 0xdb, 16, 1),  # BUF
        (0x530, 0xe0, 13, 2),  # encode
        (0x570, 0x04,  2, 1),  # .text
        (0x5a0, 0x1c,  2, 1),  # .text
    ]
    for pos, offset, sym, kind in missing:
        require(src['phase5.o'][pos:pos + 8] == bytes(8), '第五关目标记录原本非空')
        obj['phase5.o'][pos:pos + 8] = pack('<II', offset, sym << 8 | kind)

    for name in NAMES:
        require(len(obj[name]) == len(src[name]), name + ' 长度改变')
        (work / name).write_bytes(obj[name])
    return obj


def expected5(raw):
    """从原始文件独立计算参考值，不读取已修复文件的输出。"""
    ro = raw[0x160:0x240]
    table = ro[0x20:0xa0]
    code = raw[0x13c + 4]
    require(raw[0x13c + 8:0x13c + 19] == SID + b'\0', '第五关学号不符')
    for word in unpack_from('<16i', ro, 0xa0):
        x = code if code < 128 else code - 256
        choices = (~x, x >> (word & 3), -x, x & ~word,
                   x | (word << 8), x ^ word, -x, word)
        code = choices[word & 7] & 255
    result = [(table[c] ^ code) & 127 for c in SID]
    answer = bytes(c if 32 <= c <= 126 else 32 for c in result)
    require(code == 0x7d and answer == b'@+@CC+X+ C', '第五关参考计算不一致')
    print('phase5 reference: CODE=0x%02x, bytes=%s' % (code, answer.hex()))
    return answer


def validate(src, obj, work):
    target5 = expected5(src['phase5.o'])
    trace = shutil.which('strace')
    require(obj['main.o'] == src['main.o'], 'main.o 不应修改')
    print('original main.o: unchanged')
    for i in range(1, 6):
        name, exe = 'phase%d.o' % i, 'linkbomb%d' % i
        args = ['gcc', '-m32', '-o', exe, 'main.o', name]
        if i == 3:
            args.append('phase3_patch.o')
        sp.check_call(args, cwd=str(work))
        expected = (target5 if i == 5 else SID) + b'\n'
        cmd = ['./' + exe]
        if trace:
            cmd = [trace, '-qq', '-e', 'trace=network', '-o', 'net.log'] + cmd
        test = sp.run(cmd, cwd=str(work), timeout=8, stdout=sp.PIPE, stderr=sp.PIPE)
        require(test.returncode == 0 and test.stdout == expected and not test.stderr,
                '%s: exit=%s stdout=%r stderr=%r' %
                (exe, test.returncode, test.stdout, test.stderr))
        if trace:
            require(not (work / 'net.log').read_bytes(), exe + ' 检测到网络调用或异常信号')
        delta = sum(a != b for a, b in zip(src[name], obj[name]))
        print('PASS %d  stdout=%r  exit=0  changed=%d bytes  network=%s' %
              (i, test.stdout, delta, 'none' if trace else 'untraced'))


def check_saved(src):
    """检查允许的改动区域，并在 do_phase 返回后读取 main 看到的结果。"""
    saved = ROOT / 'solved'
    allowed = [
        set(range(0x86, 0x91)),                    # .data 中的 11 字节
        set(range(0x61, 0x9f)),                    # do_phase 的 62 个 nop
        set(),                                      # COMMON 定义来自额外文件
        set(range(0x1a0, 0x208)),                  # .rodata 的跳转表
        set(),
    ]
    for base, count in [(0x4f0, 14), (0x568, 8)]:
        for p in range(base, base + count * 8, 8):
            if src['phase5.o'][p:p + 8] == bytes(8):
                allowed[4].update(range(p, p + 8))
    require(len(allowed[4]) == 8 * 8, '第五关原始空记录数不符')
    rels = sp.check_output(['readelf', '-Wr', 'phase5.o'], cwd=str(saved))
    require(b'R_386_NONE' not in rels, '第五关仍有空记录')
    symbols = sp.check_output(['nm', '-S', 'phase3_patch.o'], cwd=str(saved))
    require(b'00000100 D VXiswdisdD' in symbols, '第三关强定义不符')
    for i, permitted in enumerate(allowed, 1):
        name = 'phase%d.o' % i
        data = (saved / name).read_bytes()
        delta = {k for k, x in enumerate(data) if x != src[name][k]}
        require(delta <= permitted, name + ' 存在范围外改动')
        cmd = ['gdb', '-nx', '-q', '-batch', '-ex', 'break do_phase', '-ex', 'run',
               '-ex', 'finish', '-ex',
               r'printf "phase=%d output=<%s>\n", *(int *)&phase_number, (char *)&output',
               '-ex', 'continue', './linkbomb%d' % i]
        log = sp.check_output(cmd, cwd=str(saved), timeout=15,
                              env=dict(os.environ, LC_ALL='C'))
        want = b'phase=%d output=<%s>' % (i, SID if i < 5 else b'@+@CC+X+ C')
        require(want in log.splitlines() and b'in main ()' in log and b'exited normally' in log,
                'GDB 检查失败 ' + repr(log))
        print('GDB  %s  returned to main  allowed changes only' % want.decode('ascii'))


def install_or_check(files, dest, check):
    # 默认只生成不存在的文件，避免覆盖后来自己练习的副本。
    if not check:
        dest.mkdir(exist_ok=True)
    for name, data in files.items():
        path = dest / name
        if check or path.exists():
            require(path.is_file() and path.read_bytes() == data, str(path) + ' 与重建结果不一致')
        else:
            path.write_bytes(data)
            path.chmod(0o755 if name.startswith('linkbomb') else 0o444)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='在临时目录重建，比较已有文件，不覆盖')
    check = parser.parse_args().check
    src = originals()
    print('input sha256: ' + DIGEST)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        obj = apply_phases(src, work)
        validate(src, obj, work)
        names = NAMES + ['phase3_patch.o'] + ['linkbomb%d' % i for i in range(1, 6)]
        install_or_check(src, ROOT / 'original', check)
        install_or_check({n: (work / n).read_bytes() for n in names}, ROOT / 'solved', check)
    if check:
        check_saved(src)
    print('PASS 5/5 | %s | local only' % ('rebuild matches' if check else 'built'))


if __name__ == '__main__':
    main()
