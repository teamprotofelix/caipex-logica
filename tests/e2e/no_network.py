"""A10. Run inside the extracted kit with Python -S on Linux."""
import ctypes as c
import errno
import os
import socket
import sys


def isolate():
    # Restrict only this process and its descendants. No host configuration changes.
    lib = c.CDLL("libseccomp.so.2")
    lib.seccomp_init.argtypes = [c.c_uint32]
    lib.seccomp_init.restype = c.c_void_p
    lib.seccomp_rule_add.argtypes = [c.c_void_p, c.c_uint32, c.c_int, c.c_uint]
    lib.seccomp_syscall_resolve_name.argtypes = [c.c_char_p]
    lib.seccomp_load.argtypes = lib.seccomp_release.argtypes = [c.c_void_p]
    lib.seccomp_release.restype = None
    ctx = lib.seccomp_init(0x7fff0000)  # SCMP_ACT_ALLOW
    if not ctx:
        raise RuntimeError("seccomp_init")
    try:
        for name in (b"socket", b"connect"):
            nr = lib.seccomp_syscall_resolve_name(name)
            if nr < 0 or lib.seccomp_rule_add(ctx, 0x50000 | errno.EPERM, nr, 0):
                raise RuntimeError(name)
        if lib.seccomp_load(ctx):
            raise RuntimeError("seccomp_load")
    finally:
        lib.seccomp_release(ctx)
    try:
        with socket.socket():
            raise RuntimeError("network isolation failed")
    except PermissionError as error:
        if error.errno != errno.EPERM:
            raise
    print("A10 socket denied (EPERM)", flush=True)


if __name__ == "__main__":
    isolate()
    os.execl(sys.executable, sys.executable, "-S", "tests/offline.py")
