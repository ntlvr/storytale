"""Launch a graphical QA process on a private, never activated Windows desktop."""
import ctypes as c
from ctypes import wintypes as w
import msvcrt
import os
import subprocess
import tempfile
import uuid

kernel = c.WinDLL('kernel32', use_last_error=True)
user = c.WinDLL('user32', use_last_error=True)


class Startup(c.Structure):
    _fields_ = [
        ('cb', w.DWORD), ('reserved', w.LPWSTR), ('desktop', w.LPWSTR),
        ('title', w.LPWSTR), ('geometry', w.DWORD * 7), ('flags', w.DWORD),
        ('show', w.WORD), ('size', w.WORD), ('data', c.c_void_p),
        ('stdin', w.HANDLE), ('stdout', w.HANDLE), ('stderr', w.HANDLE),
    ]


class Process(c.Structure):
    _fields_ = [('process', w.HANDLE), ('thread', w.HANDLE),
                ('pid', w.DWORD), ('tid', w.DWORD)]


user.CreateDesktopW.argtypes = [w.LPCWSTR, w.LPCWSTR, c.c_void_p, w.DWORD, w.DWORD, c.c_void_p]
user.CreateDesktopW.restype = w.HANDLE
user.CloseDesktop.argtypes = [w.HANDLE]
kernel.CreateProcessW.argtypes = [
    w.LPCWSTR, w.LPWSTR, c.c_void_p, c.c_void_p, w.BOOL, w.DWORD,
    c.c_void_p, w.LPCWSTR, c.POINTER(Startup), c.POINTER(Process)]
kernel.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
kernel.WaitForSingleObject.restype = w.DWORD
kernel.GetExitCodeProcess.argtypes = [w.HANDLE, c.POINTER(w.DWORD)]
kernel.TerminateProcess.argtypes = [w.HANDLE, w.UINT]
kernel.CloseHandle.argtypes = [w.HANDLE]


def run_hidden(cmd, cwd, timeout=60):
    name = 'StoryTaleQA_' + uuid.uuid4().hex
    desk = user.CreateDesktopW(name, None, None, 0, 0x0002 | 0x0040 | 0x0001, None)
    if not desk:
        raise c.WinError(c.get_last_error())
    try:
        with tempfile.TemporaryFile(dir=cwd) as log, open(os.devnull, 'rb') as null:
            out = msvcrt.get_osfhandle(log.fileno())
            inp = msvcrt.get_osfhandle(null.fileno())
            si = Startup(cb=c.sizeof(Startup), desktop=name, flags=0x100,
                         stdin=inp, stdout=out, stderr=out)
            pi = Process()
            env = dict(os.environ, APPDATA=str(cwd), ALSOFT_DRIVERS='null')
            block = c.create_unicode_buffer('\0'.join(f'{k}={v}' for k,v in sorted(env.items()))+'\0')
            args = c.create_unicode_buffer(subprocess.list2cmdline(cmd))
            os.set_handle_inheritable(out, True)
            os.set_handle_inheritable(inp, True)
            flags = subprocess.CREATE_NO_WINDOW | 0x400  # Unicode environment
            if not kernel.CreateProcessW(None, args, None, None, True, flags, block,
                                         str(cwd), c.byref(si), c.byref(pi)):
                raise c.WinError(c.get_last_error())
            kernel.CloseHandle(pi.thread)
            try:
                if kernel.WaitForSingleObject(pi.process, timeout * 1000) != 0:
                    kernel.TerminateProcess(pi.process, 1)
                    kernel.WaitForSingleObject(pi.process, 5000)
                    raise subprocess.TimeoutExpired(cmd, timeout)
                code = w.DWORD()
                if not kernel.GetExitCodeProcess(pi.process, c.byref(code)):
                    raise c.WinError(c.get_last_error())
                log.seek(0)
                return subprocess.CompletedProcess(cmd, code.value, stdout=log.read())
            finally:
                kernel.CloseHandle(pi.process)
    finally:
        user.CloseDesktop(desk)
