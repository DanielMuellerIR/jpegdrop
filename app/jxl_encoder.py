"""JPEG XL über die mit JPEGdrop gebaute libjxl-Brücke kodieren und dekodieren."""

import ctypes
from functools import lru_cache
from pathlib import Path

from PIL import Image

from app.i18n import tr


_SIZE = ctypes.c_size_t
_UINT = ctypes.c_uint32
_INPUT = (ctypes.c_char_p, _SIZE)
_OUTPUT = (ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(_SIZE))


class JXLError(OSError):
    """Die geladene Bibliothek konnte den Auftrag nicht ausführen."""


def _library_path() -> Path:
    resources = Path(__file__).resolve().parents[1]
    contents = resources.parent
    if resources.name == "Resources" and contents.name == "Contents":
        directory = contents / "Frameworks"
    else:
        directory = resources / ".cache" / "jxl"
    return directory / "libjpegdrop_jxl.dylib"


@lru_cache(maxsize=1)
def _library() -> ctypes.CDLL:
    uint_pointer = ctypes.POINTER(_UINT)
    signatures = (
        ("jpegdrop_jxl_encode", (*_INPUT, _UINT, _UINT, _UINT, ctypes.c_float, *_OUTPUT), ctypes.c_int),
        ("jpegdrop_jxl_transcode", (*_INPUT, *_OUTPUT), ctypes.c_int),
        ("jpegdrop_jxl_decode", (*_INPUT, uint_pointer, uint_pointer, uint_pointer, *_OUTPUT), ctypes.c_int),
        ("jpegdrop_jxl_reconstruct", (*_INPUT, *_OUTPUT), ctypes.c_int),
        ("jpegdrop_jxl_free", (ctypes.c_void_p,), None),
    )
    try:
        library = ctypes.CDLL(str(_library_path()))
        for symbol, argtypes, restype in signatures:
            function = getattr(library, symbol)
            function.argtypes = argtypes
            function.restype = restype
    except (OSError, AttributeError) as error:
        raise OSError(tr("Die JPEG-XL-Bibliothek von JPEGdrop konnte nicht geladen werden.")) from error
    return library


def _read_output(symbol: str, message: str, *args) -> bytes:
    library = _library()
    output = ctypes.c_void_p()
    size = _SIZE()
    try:
        function = getattr(library, symbol)
        if not function(*args, ctypes.byref(output), ctypes.byref(size)) or not size.value:
            raise JXLError(message)
        return ctypes.string_at(output, size.value)
    finally:
        library.jpegdrop_jxl_free(output)


def encode(image: Image.Image, distance: float) -> bytes:
    """Kodiert vorbereitete sRGB-Pixel aus einem RGB- oder RGBA-Bild."""
    if image.mode not in ("RGB", "RGBA"):
        raise ValueError(tr("Für JPEG XL ist ein RGB- oder RGBA-Bild erforderlich."))
    if distance not in (0.0, 1.0):
        raise ValueError(tr("JPEG XL benötigt den Abstand 0,0 oder 1,0."))
    if not (0 < image.width <= 0xFFFFFFFF and 0 < image.height <= 0xFFFFFFFF):
        raise ValueError(tr("Die Bildgröße ist für JPEG XL ungültig."))
    pixels = image.tobytes()
    return _read_output(
        "jpegdrop_jxl_encode", tr("Das Bild konnte nicht als JPEG XL gespeichert werden."),
        pixels, len(pixels), image.width, image.height, len(image.getbands()), distance,
    )


def transcode(jpeg: bytes) -> bytes:
    """Übernimmt einen bereits bereinigten JPEG-Datenstrom mit Rekonstruktionsdaten."""
    return _read_output(
        "jpegdrop_jxl_transcode", tr("Dieses JPEG konnte nicht ohne Neukodierung in JPEG XL gespeichert werden."),
        jpeg, len(jpeg),
    )


def decode(data: bytes) -> Image.Image:
    """Dekodiert von JPEGdrop erzeugte JPEG-XL-Bilder für die Vorschau."""
    width, height, channels = _UINT(), _UINT(), _UINT()
    pixels = _read_output(
        "jpegdrop_jxl_decode", tr("Das JPEG-XL-Bild konnte nicht dekodiert werden."),
        data, len(data), ctypes.byref(width), ctypes.byref(height), ctypes.byref(channels),
    )
    mode = "RGBA" if channels.value == 4 else "RGB"
    return Image.frombytes(mode, (width.value, height.value), pixels)


def reconstruct(data: bytes) -> bytes:
    """Liest das eingebettete JPEG anhand der Rekonstruktionsdaten bytegenau aus."""
    return _read_output(
        "jpegdrop_jxl_reconstruct", tr("Aus diesem JPEG-XL-Bild konnte kein JPEG rekonstruiert werden."),
        data, len(data),
    )
