"""10-Bit-AVIF mit der eingebetteten nativen Bibliothek kodieren."""

import os
from ctypes import (
    CDLL,
    POINTER,
    byref,
    c_char_p,
    c_int,
    c_size_t,
    c_uint32,
    c_void_p,
    create_string_buffer,
    string_at,
)
from functools import lru_cache
from pathlib import Path

from PIL import Image


_LIBRARY_NAME = "libjpegdrop_avif.dylib"
_SUBSAMPLING = {"4:4:4": 1, "4:2:2": 2, "4:2:0": 3, "4:0:0": 4}
_GRAY16_MODES = {"I;16", "I;16B", "I;16L", "I;16N"}


@lru_cache(maxsize=1)
def _library() -> CDLL:
    base = Path(__file__).resolve().parents[1]
    if base.name == "Resources" and base.parent.name == "Contents":
        path = base.parent / "Frameworks" / _LIBRARY_NAME
    else:
        path = base / ".cache/avif" / _LIBRARY_NAME
    try:
        lib = CDLL(str(path))
        lib.jpegdrop_avif_abi_version.argtypes = []
        lib.jpegdrop_avif_abi_version.restype = c_int
        if lib.jpegdrop_avif_abi_version() != 1:
            raise OSError("Unpassende Schnittstellenversion der 10-Bit-AVIF-Bibliothek.")
        lib.jpegdrop_avif_encode.argtypes = [
            c_char_p, c_uint32, c_uint32, c_int, c_int, c_int, c_int, c_int,
            POINTER(c_void_p), POINTER(c_size_t), c_char_p, c_size_t,
        ]
        lib.jpegdrop_avif_encode.restype = c_int
        lib.jpegdrop_avif_free.argtypes = [c_void_p]
        lib.jpegdrop_avif_free.restype = None
    except (AttributeError, OSError) as exc:
        raise OSError(f"Die 10-Bit-AVIF-Bibliothek konnte nicht geladen werden: {exc}") from exc
    return lib


def encode(image: Image.Image, quality: int, subsampling: str = "4:4:4", speed: int = 6) -> bytes:
    """Kodiert vorbereitete sRGB-Pixel aus RGB, RGBA oder 16-Bit-Graustufen."""
    if not 0 <= quality <= 100 or not 0 <= speed <= 10:
        raise ValueError("Ungültige Qualität oder Geschwindigkeit für AVIF.")
    if subsampling not in _SUBSAMPLING:
        raise ValueError(f"Unbekannte AVIF-Farbunterabtastung: {subsampling}")
    if image.mode in _GRAY16_MODES:
        input_format = 2
        # libavif erwartet mehrbyteige Samples in nativer Byte-Reihenfolge.
        raw_mode = "I;16N"
    elif image.mode in ("RGB", "RGBA"):
        input_format = int(image.mode == "RGBA")
        raw_mode = image.mode
    else:
        raise ValueError(f"Nicht unterstützter Bildmodus für 10-Bit-AVIF: {image.mode}")

    lib = _library()
    output = c_void_p()
    size = c_size_t()
    error = create_string_buffer(256)
    result = lib.jpegdrop_avif_encode(
        image.tobytes("raw", raw_mode), image.width, image.height,
        input_format, _SUBSAMPLING[subsampling], quality, speed, min(4, os.cpu_count() or 1),
        byref(output), byref(size), error, len(error),
    )
    if result:
        reason = error.value.decode("utf-8", errors="replace")
        raise OSError(f"AVIF-Kodierung fehlgeschlagen: {reason}")
    try:
        if not output or not size.value:
            raise OSError("Die AVIF-Kodierung hat keine Bilddaten geliefert.")
        return string_at(output, size.value)
    finally:
        lib.jpegdrop_avif_free(output)
