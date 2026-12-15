"""Nur das erweiterte Finder-Tag-Attribut auf die unveröffentlichte Kopie übertragen."""
import ctypes
import errno
import os
from pathlib import Path
import sys


_ATTRIBUTE = b"com.apple.metadata:_kMDItemUserTags"


def copy_tags(source: Path, target: Path) -> None:
    # CPython stellt os.getxattr unter macOS nicht bereit. Darwin hat zwei
    # zusätzliche Argumente für Position und Optionen.
    if sys.platform != "darwin":
        raise OSError("Finder-Tags sind nur unter macOS verfügbar.")
    libc = ctypes.CDLL(None, use_errno=True)
    get = libc.getxattr
    put = libc.setxattr
    get.argtypes = put.argtypes = (ctypes.c_char_p, ctypes.c_char_p, ctypes.c_void_p,
                                   ctypes.c_size_t, ctypes.c_uint32, ctypes.c_int)
    get.restype = ctypes.c_ssize_t
    put.restype = ctypes.c_int
    data = ctypes.create_string_buffer(65536)
    length = get(os.fsencode(source), _ATTRIBUTE, data, len(data), 0, 0)
    if length < 0:
        if ctypes.get_errno() == errno.ENOATTR:
            return
        raise OSError(ctypes.get_errno(), os.strerror(ctypes.get_errno()))
    if put(os.fsencode(target), _ATTRIBUTE, data, length, 0, 0) < 0:
        raise OSError(ctypes.get_errno(), os.strerror(ctypes.get_errno()))
