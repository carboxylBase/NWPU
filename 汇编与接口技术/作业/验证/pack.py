"""Package the ten current assignments. Only explicit --recordings adds Proteus recordings."""
import argparse
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
ID = '7-2023301053-黄知远'
PROJECTS = {
    'E5': 'Task048255Lantern', 'E6': 'Task058255Nixie', 'E7': 'Task068255Tubes',
    'E8': 'Task078253Modes', 'E9': 'Task088253Lantern', 'E10': 'Task098259Lantern',
    'H2': 'ProteusPrj交通灯模拟',
}

def contents(task, recordings):
    folder = ROOT / (task if task.startswith('E') else '大作业' + task[1:])
    pdf, = folder.glob('*.pdf')
    files = {pdf.name: pdf}
    if task in ('E3', 'E4', 'H1'):
        files.update({p.name: p for p in folder.glob('*.asm')})
        if task == 'H1':
            files['run.png'] = folder / 'run.png'
        return files
    title = PROJECTS[task]
    project = folder / title if task == 'H2' else folder
    doc, = folder.glob('*.docx')
    files[doc.name] = doc
    circuit, = project.glob('*.pdsprj')
    paths = ['main.asm', 'Debug/Debug.exe', 'Debug/Makefile']
    if task == 'E8':
        paths += ['Debug/Half.exe']
    for path in [circuit] + [project / '8086_1' / f for f in paths]:
        files[title + '/' + path.relative_to(project).as_posix()] = path
    if recordings:
        source = recordings / (task + '.mp4')
        if not source.is_file() or source.stat().st_size < 1024:
            raise FileNotFoundError(source)
        if source.read_bytes() == (folder / '端口仿真.mp4').read_bytes():
            raise ValueError(f'{task} 仍为辅助视频')
        files['Proteus运行录像.mp4'] = source
    else:
        files['辅助验证/Unicorn端口仿真.mp4'] = folder / '端口仿真.mp4'
    return files

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--recordings', type=Path, help='Directory containing E5.mp4 to E10.mp4 and H2.mp4')
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    dest = args.out or ROOT / ('实录版' if args.recordings else '提交包')
    dest.mkdir(parents=True, exist_ok=True)
    # Validate the complete set before replacing any package.
    with TemporaryDirectory(dir=dest) as temp:
        for task in ['E3','E4','E5','E6','E7','E8','E9','E10','H1','H2']:
            name = f'{task}-{ID}' if task.startswith('E') else f'{ID}-作业{task[1:]}'
            archive = Path(temp) / (name + '.zip')
            files = contents(task, args.recordings)
            with ZipFile(archive, 'w') as out:
                for key,path in sorted(files.items()):
                    if not path.stat().st_size:
                        raise ValueError(path)
                    info = ZipInfo(key, (2026,12,12,0,0,0) if not args.recordings else ZipInfo.from_file(path).date_time)
                    info.create_system = 0
                    info.external_attr = 32
                    info.compress_type = ZIP_DEFLATED
                    out.writestr(info, path.read_bytes())
            with ZipFile(archive) as z:
                assert z.testzip() is None and set(z.namelist()) == set(files)
                assert all(z.read(k) == f.read_bytes() for k,f in files.items())
            print(archive.name, len(files), 'files')
        for z in Path(temp).glob('*.zip'):
            z.replace(dest / z.name)

if __name__ == '__main__':
    main()
