"""10-Bit-AVIF mit der eingebetteten nativen Bibliothek kodieren."""

import os
from ctypes import (
    Array,
    CDLL,
    c_bool,
    c_uint64,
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
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from PIL import Image

from app.i18n import tr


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
        if lib.jpegdrop_avif_abi_version() != 3:
            raise OSError(tr("Unpassende Schnittstellenversion der 10-Bit-AVIF-Bibliothek."))
        lib.jpegdrop_avif_color.argtypes = [
            c_char_p, c_size_t, c_uint64, c_uint32, c_bool, c_void_p,
            POINTER(c_uint32), POINTER(c_uint32), POINTER(c_bool),
        ]
        lib.jpegdrop_avif_color.restype = c_int
        lib.jpegdrop_avif_scale.argtypes = [
            c_void_p, c_size_t, c_size_t, c_void_p, c_size_t, c_size_t, c_bool,
        ]
        lib.jpegdrop_avif_scale.restype = c_int
        lib.jpegdrop_avif_encode.argtypes = [
            c_void_p, c_uint32, c_uint32, c_int, c_int, c_int, c_int, c_int,
            POINTER(c_void_p), POINTER(c_size_t), c_char_p, c_size_t,
        ]
        lib.jpegdrop_avif_encode.restype = c_int
        lib.jpegdrop_avif_free.argtypes = [c_void_p]
        lib.jpegdrop_avif_free.restype = None
    except (AttributeError, OSError) as exc:
        raise OSError(tr("Die 10-Bit-AVIF-Bibliothek konnte nicht geladen werden: {0}", exc)) from exc
    return lib


@dataclass(frozen=True)
class Color16:
    """Dicht gepackte sRGB-Pixel mit vier nativen 16-Bit-Kanälen."""

    width: int
    height: int
    pixels: Array
    alpha: bool

    def __post_init__(self):
        if self.width <= 0 or self.height <= 0 or len(self.pixels) != self.width * self.height * 8:
            raise ValueError(tr("Ungültige Größe für 16-Bit-Farbpixel."))

    @property
    def size(self) -> tuple[int, int]:
        return self.width, self.height

    def resized(self, edge: int) -> "Color16":
        scale = edge / max(self.size)
        width, height = (max(1, round(n * scale)) for n in self.size)
        target = create_string_buffer(width * height * 8)
        if not _library().jpegdrop_avif_scale(self.pixels, self.width, self.height,
                                              target, width, height, self.alpha):
            raise OSError(tr("Das 16-Bit-Farbbild konnte nicht verkleinert werden."))
        return Color16(width, height, target, self.alpha)


class ColorDecoderUnavailable(OSError):
    """Core Image erkennt das geprüfte Eingabeformat nicht."""


def prepare_color(data: bytes, size: tuple[int, int], preserve_alpha: bool,
                  background: str) -> tuple[Color16, bool]:
    """Originaldaten ohne 8-Bit-Zwischenbild nach sRGB übertragen und ausrichten."""
    count = size[0] * size[1]
    pixels = create_string_buffer(count * 8)
    width, height, transparent = c_uint32(), c_uint32(), c_bool()
    status = _library().jpegdrop_avif_color(
        data, len(data), count, int(background[1:], 16), preserve_alpha, pixels,
        byref(width), byref(height), byref(transparent),
    )
    if status < 0:
        raise ColorDecoderUnavailable(tr("Core Image unterstützt diese Quelldatei nicht."))
    if status == 0:
        raise OSError(tr("Core Image konnte die Farbdaten nicht in hoher Präzision lesen."))
    return Color16(width.value, height.value, pixels, preserve_alpha), transparent.value


def encode(image: Image.Image | Color16, quality: int, subsampling: str = "4:4:4", speed: int = 6) -> bytes:
    """Kodiert vorbereitete sRGB-Pixel aus RGB, RGBA oder 16-Bit-Graustufen."""
    if not 0 <= quality <= 100 or not 0 <= speed <= 10:
        raise ValueError(tr("Ungültige Qualität oder Geschwindigkeit für AVIF."))
    if subsampling not in _SUBSAMPLING:
        raise ValueError(tr("Unbekannte AVIF-Farbunterabtastung: {0}", subsampling))
    if isinstance(image, Color16):
        input_format = 4 if image.alpha else 3
        pixels = image.pixels
    elif image.mode in _GRAY16_MODES:
        input_format = 2
        # libavif erwartet mehrbyteige Samples in nativer Byte-Reihenfolge.
        pixels = image.tobytes("raw", "I;16N")
    elif image.mode in ("RGB", "RGBA"):
        input_format = int(image.mode == "RGBA")
        pixels = image.tobytes()
    else:
        raise ValueError(tr("Nicht unterstützter Bildmodus für 10-Bit-AVIF: {0}", image.mode))

    lib = _library()
    output = c_void_p()
    size = c_size_t()
    error = create_string_buffer(256)
    result = lib.jpegdrop_avif_encode(
        pixels, image.width, image.height,
        input_format, _SUBSAMPLING[subsampling], quality, speed, min(4, os.cpu_count() or 1),
        byref(output), byref(size), error, len(error),
    )
    if result:
        reason = error.value.decode("utf-8", errors="replace")
        raise OSError(tr("AVIF-Kodierung fehlgeschlagen: {0}", reason))
    try:
        if not output or not size.value:
            raise OSError(tr("Die AVIF-Kodierung hat keine Bilddaten geliefert."))
        return string_at(output, size.value)
    finally:
        lib.jpegdrop_avif_free(output)
