"""Build the local Windows edition using the installed LÖVE runtime."""
import ctypes as ct
import hashlib
import os
from pathlib import Path
from struct import pack
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo
import zlib

root = Path(__file__).resolve().parents[1]
runtime = Path(os.environ.get('LOVE_HOME', r'D:\LOVE'))
builds = root / 'builds'
builds.mkdir(exist_ok=True)
exe = root / 'StoryTale.exe'
dev = root / 'StoryTaleDev.exe'
palette = dict(zip('.NBSGWF', ('00000000','11152dff','29396bff','77afffff','f0a34aff','fff1bdff','b66341ff')))
art = [
 '.....NNNNNN.....',
 '..NNNNBBBBNNNN..',
 '.NNBBBWBBBNNBNN.',
 '.NBSBWWBBBBBSBN.',
 'NNBBBWWWBBBSBBNN',
 'NBBNBBGWWGBBBBNN',
 'NBNNNBBBBBBNNNBN',
 'NNWWWNNNNNNWWWNN',
 'NNWWWWWNNWWWWWNN',
 'NNWGGGWNNSGGGWNN',
 'NNWWWWWNNWWWWWNN',
 'NNGGGWWNNWWGGGNN',
 '.NFFFSGNNGSFFFN.',
 '.NNNNFFGGFFNNNN.',
 '..NNNNNNNNNNNN..',
 '.....NNNNNN.....',
]
def image(n):
    def chunk(tag, data):
        return pack('>I', len(data))+tag+data+pack('>I', zlib.crc32(tag+data))
    raw = b''.join(b'\0'+b''.join(bytes.fromhex(palette[art[y*16//n][x*16//n]]) for x in range(n)) for y in range(n))
    return (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',pack('>IIBBBBB',n,n,8,6,0,0,0))+
            chunk(b'IDAT',zlib.compress(raw,9))+chunk(b'IEND',b''))

def branded_runtime():
    k = ct.WinDLL('kernel32', use_last_error=True)
    k.BeginUpdateResourceW.restype = ct.c_void_p
    temp = builds / 'runtime.stage'
    temp.write_bytes((runtime/'love.exe').read_bytes())
    handle = ct.c_void_p(k.BeginUpdateResourceW(str(temp),0))
    if not handle: raise ct.WinError(ct.get_last_error())
    def put(kind, index, data):
        if not k.UpdateResourceW(handle,kind,index,1033,data,len(data)):
            raise ct.WinError(ct.get_last_error())
    try:
        group = pack('<HHH',0,1,6)
        for i,n in enumerate((16,32,48,64,128,256),1):
            data = image(n)
            put(3,i,data)
            group += pack('<BBBBHHIH',n%256,n%256,0,0,1,32,len(data),i)
        put(14,1,group)
    except Exception:
        k.EndUpdateResourceW(handle,1)
        raise
    if not k.EndUpdateResourceW(handle,0): raise ct.WinError(ct.get_last_error())
    result = temp.read_bytes()
    temp.unlink()
    return result

def install(path,data):
    if path.exists() and path.read_bytes()==data: return
    stage = builds / (path.name+'.stage')
    stage.write_bytes(data)
    stage.replace(path)

def build():
    base = branded_runtime()
    install(root/'room'/'icon.png',image(64))
    package = builds / 'StoryTale-current.love'
    with ZipFile(builds/'package.stage','w',ZIP_DEFLATED) as z:
        for f in sorted((root/'room').rglob('*')):
            if f.is_file() and f.suffix in {'.lua','.glsl','.png','.ttf','.ogg','.wav','.json','.txt'}:
                z.writestr(ZipInfo(f.relative_to(root/'room').as_posix()), f.read_bytes(), ZIP_DEFLATED)
    (builds/'package.stage').replace(package)
    # A fused executable needs its DLLs in the same directory.
    libs = {root/f.name:f.read_bytes() for f in runtime.glob('*.dll')}
    libs[root/'LOVE-license.txt'] = (runtime/'license.txt').read_bytes()
    fused = base + package.read_bytes()
    if exe.exists() and (exe.read_bytes()!=fused or any(not f.exists() or f.read_bytes()!=v for f,v in libs.items())):
        key = hashlib.sha256(exe.read_bytes()).hexdigest()[:16]
        archive = builds / ('StoryTale-'+key+'.zip')
        if not archive.exists():
            stage = builds/'archive.stage'
            with ZipFile(stage,'w',ZIP_DEFLATED) as z:
                for f in [exe,*root.glob('*.dll'),root/'LOVE-license.txt']:
                    if f.exists(): z.write(f,f.name)
            stage.replace(archive)
    for f,data in libs.items(): install(f,data)
    install(dev,base)
    install(exe,fused)
    print(exe)

if __name__=='__main__': build()
