"""Nur das erweiterte Finder-Tag-Attribut auf die unveröffentlichte Kopie übertragen."""
import ctypes
import errno
import os
from pathlib import Path
import sys

from app.i18n import tr


_ATTRIBUTE = b"com.apple.metadata:_kMDItemUserTags"


def _libc():
    # CPython stellt os.getxattr unter macOS nicht bereit. Darwin hat zwei
    # zusätzliche Argumente für Position und Optionen.
    if sys.platform != "darwin":
        raise OSError(tr("Finder-Tags sind nur unter macOS verfügbar."))
    return ctypes.CDLL(None, use_errno=True)


def read_tags(source_fd: int) -> bytes | None:
    get = _libc().fgetxattr
    get.argtypes = (ctypes.c_int, ctypes.c_char_p, ctypes.c_void_p,
                    ctypes.c_size_t, ctypes.c_uint32, ctypes.c_int)
    get.restype = ctypes.c_ssize_t
    data = ctypes.create_string_buffer(65536)
    length = get(source_fd, _ATTRIBUTE, data, len(data), 0, 0)
    if length < 0:
        if ctypes.get_errno() == errno.ENOATTR:
            return None
        raise OSError(ctypes.get_errno(), os.strerror(ctypes.get_errno()))
    return data.raw[:length]


def write_tags(target: Path, data: bytes) -> None:
    put = _libc().setxattr
    put.argtypes = (ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p,
                    ctypes.c_size_t, ctypes.c_uint32, ctypes.c_int)
    put.restype = ctypes.c_int
    if put(os.fsencode(target), _ATTRIBUTE, data, len(data), 0, 0) < 0:
        raise OSError(ctypes.get_errno(), os.strerror(ctypes.get_errno()))


def transfer_warning(error: OSError) -> dict[str, str]:
    return {"code": "finder_tags_failed",
            "message": tr("Finder-Tags konnten nicht übertragen werden: {0}", error)}
