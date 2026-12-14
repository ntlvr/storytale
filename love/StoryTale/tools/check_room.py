"""Short Windows checks. No packaging or player saves unless explicitly requested."""
from pathlib import Path
import argparse
import sys
import re
import os
import tempfile
from hidden_qa import run_hidden

root = Path(__file__).resolve().parents[1]
love = Path(os.environ.get("LOVE_HOME", r"D:\LOVE")) / "lovec.exe"
parser = argparse.ArgumentParser()
parser.add_argument('--e3',action='store_true',help='build and test the standalone E3 lab')
parser.add_argument("--release", action="store_true", help="compare existing EXE and Dev renders")
parser.add_argument("--stories", action="store_true", help="check E2 snapshots and replay")
parser.add_argument("--bench", action="store_true", help="also simulate 100 careers")
parser.add_argument('--capture', choices=('hudtest','test','film'),
                    help='save a hidden Dev capture under checks/v07')
args = parser.parse_args()
scratch = root / "checks/v07"
scratch.mkdir(parents=True, exist_ok=True)

def run(cmd, cwd, marker=None):
    result = run_hidden(cmd, cwd)
    log = result.stdout.decode("utf8", "replace")
    if result.returncode or (marker and marker not in log):
        raise SystemExit(f"FAIL {cmd} ({result.returncode})\n{log[-1800:]}")
    return log.strip()

def frames(exe, cwd):
    cwd.mkdir()
    run([*exe, "hudtest"], cwd)
    files = list(cwd.glob("hud*.png"))
    if {f.name for f in files} != {f"hud{i}.png" for i in range(40)}:
        raise SystemExit(f"Incomplete frame set from {exe}")
    return {f.name:f.read_bytes() for f in files}

with tempfile.TemporaryDirectory(dir=scratch) as folder:
    tmp = Path(folder)
    run(["node", "tools/parity.js"], root)
    (tmp/"parity.txt").write_bytes((root/"checks/v06/parity.txt").read_bytes())
    game_log=run([love,root/"room","verify"],tmp,"cases x 7 metrics OK")
    print("OK  HUD / rooms / saves / economy")
    if args.e3:
        import build_e3
        build_e3.build()
        lab=build_e3.target
        result=run([sys.executable,'-X','utf8',lab/'e3.py','--test'],tmp,'E3 OK')
        print(result)
        if re.search('parity=([0-9]+)',result)[1]!=re.search('parity=([0-9]+)',game_log)[1]:
            raise SystemExit('Game and lab differ')
        run([sys.executable,'-X','utf8',lab/'e3.py','--genre','5','--seed','973','--choices','121'],tmp,'stories')
        run([sys.executable,'-X','utf8',lab/'e3.py','--genre','5','--choices','111','--compare','211'],tmp,'compare-')
        run([sys.executable,'-X','utf8',lab/'e3.py','--demo'],tmp,'compare-')
    if args.stories:
        print(run(["node","tools/check_e2.js"],root,"100 E2 stories OK"))
    if args.bench:
        print(run([love,root/"room","bench"],tmp,"312000 weeks"))
    if args.release:
        a = frames([root/"StoryTaleDev.exe",root/"room"],tmp/"dev")
        b = frames([root/"StoryTale.exe"],tmp/"release")
        diff = sorted(k for k in a.keys() | b.keys() if a.get(k)!=b.get(k))
        if diff:
            raise SystemExit("Different frames: "+", ".join(diff))
        print(f"OK  Dev and EXE: {len(a)} matching frames")
    if args.capture:
        dest = Path(tempfile.mkdtemp(prefix=args.capture+'-',dir=scratch))
        run([love,root/'room',args.capture],dest)
        print('Saved',dest)
