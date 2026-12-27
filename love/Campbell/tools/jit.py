"""Консоль LuaJIT из штатной lua51.dll LÖVE. Никакого окна и модуля love."""
import ctypes as c
import os
from pathlib import Path
import sys
os.chdir(Path(__file__).resolve().parents[1])
dll = c.CDLL(str(Path(os.getenv("LOVE_HOME", r"D:\LOVE")) / "lua51.dll"))
def bind(name, result, *args):
    f = getattr(dll, name)
    f.restype, f.argtypes = result, list(args)
    return f
ptr, string, number = c.c_void_p, c.c_char_p, c.c_int
state = bind("luaL_newstate", ptr)()
bind("luaL_openlibs", None, ptr)(state)
load = bind("luaL_loadfile", number, ptr, string)
call = bind("lua_pcall", number, ptr, number, number, number)
rc = load(state, (sys.argv[1] if len(sys.argv)>1 else "tests/check.lua").encode()) or call(state,0,0,0)
if rc:
    print(bind("lua_tolstring",string,ptr,number,ptr)(state,-1,None).decode(),file=sys.stderr)
bind("lua_close",None,ptr)(state)
sys.exit(rc)
