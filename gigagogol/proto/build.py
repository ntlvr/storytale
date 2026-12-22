"""Сборка прототипа Фэнтези в dist/proto/ (страница, движок, урезанный пакет, Python для браузера).

Запуск: python3 gigagogol/proto/build.py <папка с пакетом npm «pyodide»>   (npm pack pyodide, распаковать)
Дальше папку dist/proto публикуют артефактом: index.html, worker.js, *.txt и py/.
"""
import base64
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / 'tools'))
import proto_pack  # noqa: E402

OUT = ROOT.parent / 'dist' / 'proto'
OUT.mkdir(parents=True, exist_ok=True)
for name in ('index.html', 'worker.js'):
    shutil.copy(HERE / name, OUT / name)
for src, name in ((ROOT / 'engine.py', 'engine.txt'), (ROOT / 'style.py', 'style.txt'), (HERE / 'bridge.py', 'bridge.txt')):
    shutil.copy(src, OUT / name)
print(proto_pack.write(OUT))
if len(sys.argv) > 1:
    (OUT / 'py').mkdir(exist_ok=True)
    for name in ('pyodide.mjs', 'pyodide.asm.mjs', 'pyodide.asm.wasm', 'pyodide-lock.json'):
        shutil.copy(Path(sys.argv[1]) / name, OUT / 'py' / name)
    # .zip артефакт не отдаёт: кладём текстом, worker.js собирает обратно
    (OUT / 'py' / 'stdlib.txt').write_bytes(base64.b64encode((Path(sys.argv[1]) / 'python_stdlib.zip').read_bytes()))
