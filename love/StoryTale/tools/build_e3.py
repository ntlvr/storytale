"""Copy the pure engine and its small terminal adapter. No game or save files."""
import os
from pathlib import Path
from shutil import copyfile
from zipfile import ZIP_DEFLATED,ZipFile
root=Path(__file__).resolve().parents[1]
target=root.parent/'E3'
runtime=Path(os.environ.get('LOVE_HOME',r'D:\LOVE'))
def build():
    (target/'sim').mkdir(parents=True,exist_ok=True)
    files={p.name:p for p in (root/'tools/e3').iterdir() if p.is_file()}
    files.update({'sim/'+p.name:p for p in (root/'room/sim').glob('e3*.lua')})
    # lua51.dll — только на Windows с LÖVE (D:\LOVE или LOVE_HOME). В облаке (Linux) её нет:
    # e3.py берёт системный LuaJIT, поэтому копируем лишь то, что есть.
    if (runtime/'lua51.dll').exists():
        files.update({'lua51.dll':runtime/'lua51.dll','LICENSE.txt':runtime/'license.txt'})
    with ZipFile(root/'builds/E3.zip','w',ZIP_DEFLATED) as z:
        for name,p in sorted(files.items()):
            out=target/name
            if not out.exists() or out.read_bytes()!=p.read_bytes():
                copyfile(p,out)
            z.write(out,'E3/'+name)
if __name__=='__main__':
    build()
