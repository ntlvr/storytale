"""Кадры только на невидимом рабочем столе, без звука и сохранений."""
import sys
from pathlib import Path
import os
sys.stdout.reconfigure(encoding='utf-8')
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root.parent/'StoryTale'/'tools'))
from hidden_qa import run_hidden
out=root/'preview'
out.mkdir(exist_ok=True)
mode=next((m for m in ('atlas','towns','nature','terrain','quick','study','play','film') if m in sys.argv),'play')
env=os.environ.get("LOVE_HOME",r"D:\LOVE")
cmd=[Path(env)/'lovec.exe',root,mode]
if mode in ('towns','nature','film'):
    # Несжатый поток остаётся только во временной папке проверки.
    import shutil, subprocess, tempfile
    bundled=next((root/'tools/local/imageio_ffmpeg/binaries').glob('ffmpeg*.exe'), None)
    encoder=shutil.which('ffmpeg') or bundled
    if not encoder:
        sys.exit('Для записи видео требуется ffmpeg.')
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        result=run_hidden(cmd,tmp,150)
        if not result.returncode:
            subprocess.run([encoder,'-y','-loglevel','error','-f','rawvideo',
                            '-pix_fmt','rgba','-s','1600x900','-r','24',
                            '-i',str(Path(tmp)/'nature.rgba'),'-c:v','libx264',
                            '-crf','19','-preset','veryfast','-pix_fmt','yuv420p',
                            '-movflags','+faststart',str(out/(mode+'.mp4'))],check=True)
else:
    result=run_hidden(cmd,out,120)
print(result.stdout.decode('utf8','replace')[-2200:])
if result.returncode: raise SystemExit(result.returncode)
