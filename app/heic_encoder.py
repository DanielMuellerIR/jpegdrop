"""Schreibt HEIC aus vorbereiteten sRGB-Pixeln und liest HEIC-Vorschauen mit ImageIO."""

import ctypes
import sys
from contextlib import ExitStack, contextmanager
from functools import lru_cache

from PIL import Image

from app.i18n import tr


_REF = ctypes.c_void_p
_CF_INDEX = ctypes.c_long
_SIZE = ctypes.c_size_t
_HEIC_TYPE = b"public.heic"
_CF_STRING_ENCODING_UTF8 = 0x08000100
_CF_NUMBER_DOUBLE = 13
_CG_IMAGE_ALPHA_NONE = 0
_CG_IMAGE_ALPHA_PREMULTIPLIED_LAST = 1
_CG_IMAGE_ALPHA_LAST = 3
_CG_IMAGE_ALPHA_NONE_SKIP_LAST = 5
_CG_IMAGE_ALPHA_NONE_SKIP_FIRST = 6
_CG_BITMAP_BYTE_ORDER_32_BIG = 4 << 12
_CG_RENDERING_INTENT_DEFAULT = 0


class _CGRect(ctypes.Structure):
    _fields_ = [(name, ctypes.c_double) for name in ("x", "y", "width", "height")]


def _framework(name):
    return ctypes.CDLL(f"/System/Library/Frameworks/{name}.framework/{name}")


def _bind(framework, name, result, *arguments):
    function = getattr(framework, name)
    function.restype = result
    function.argtypes = arguments
    return function


class _ImageIO:
    def __init__(self):
        cf = _framework("CoreFoundation")
        cg = _framework("CoreGraphics")
        imageio = _framework("ImageIO")
        self.create_string = _bind(cf, "CFStringCreateWithCString", _REF,
                                   _REF, ctypes.c_char_p, ctypes.c_uint32)
        self.wrap_bytes = _bind(cf, "CFDataCreateWithBytesNoCopy", _REF,
                                 _REF, ctypes.c_char_p, _CF_INDEX, _REF)
        self.create_data = _bind(cf, "CFDataCreateMutable", _REF, _REF, _CF_INDEX)
        self.data_pointer = _bind(cf, "CFDataGetBytePtr", _REF, _REF)
        self.data_length = _bind(cf, "CFDataGetLength", _CF_INDEX, _REF)
        self.create_number = _bind(cf, "CFNumberCreate", _REF, _REF, _CF_INDEX, _REF)
        self.create_dictionary = _bind(
            cf, "CFDictionaryCreate", _REF,
            _REF, ctypes.POINTER(_REF), ctypes.POINTER(_REF), _CF_INDEX, _REF, _REF,
        )
        self.equal = _bind(cf, "CFEqual", ctypes.c_ubyte, _REF, _REF)
        self.release = _bind(cf, "CFRelease", None, _REF)
        self.create_color_space = _bind(cg, "CGColorSpaceCreateWithName", _REF, _REF)
        self.create_provider = _bind(cg, "CGDataProviderCreateWithCFData", _REF, _REF)
        self.create_image = _bind(
            cg, "CGImageCreate", _REF,
            _SIZE, _SIZE, _SIZE, _SIZE, _SIZE, _REF, ctypes.c_uint32,
            _REF, _REF, ctypes.c_bool, ctypes.c_int,
        )
        self.create_destination = _bind(
            imageio, "CGImageDestinationCreateWithData", _REF, _REF, _REF, _SIZE, _REF,
        )
        self.add_image = _bind(imageio, "CGImageDestinationAddImage", None, _REF, _REF, _REF)
        self.finalize = _bind(imageio, "CGImageDestinationFinalize", ctypes.c_bool, _REF)
        self.create_source = _bind(imageio, "CGImageSourceCreateWithData", _REF, _REF, _REF)
        self.source_type = _bind(imageio, "CGImageSourceGetType", _REF, _REF)
        self.read_image = _bind(
            imageio, "CGImageSourceCreateImageAtIndex", _REF, _REF, _SIZE, _REF,
        )
        self.image_width = _bind(cg, "CGImageGetWidth", _SIZE, _REF)
        self.image_height = _bind(cg, "CGImageGetHeight", _SIZE, _REF)
        self.image_alpha = _bind(cg, "CGImageGetAlphaInfo", ctypes.c_uint32, _REF)
        self.create_context = _bind(
            cg, "CGBitmapContextCreate", _REF,
            _REF, _SIZE, _SIZE, _SIZE, _SIZE, _REF, ctypes.c_uint32,
        )
        self.draw_image = _bind(cg, "CGContextDrawImage", None, _REF, _CGRect, _REF)
        self.null_allocator = _REF.in_dll(cf, "kCFAllocatorNull")
        self.srgb_name = _REF.in_dll(cg, "kCGColorSpaceSRGB")
        self.quality_key = _REF.in_dll(imageio, "kCGImageDestinationLossyCompressionQuality")


@lru_cache(maxsize=1)
def _image_io():
    if sys.platform != "darwin":
        raise OSError(tr("Der HEIC-Encoder ist nur unter macOS verfügbar."))
    try:
        return _ImageIO()
    except (AttributeError, OSError, ValueError) as exc:
        raise OSError(tr("Der HEIC-Encoder von macOS ist nicht verfügbar.")) from exc


@contextmanager
def _release_scope(io, error):
    with ExitStack() as stack:
        def own(reference):
            if not reference:
                raise OSError(error)
            stack.callback(io.release, reference)
            return reference

        yield own


def encode(image: Image.Image, quality: int) -> bytes:
    """Kodiert ein vorbereitetes RGB- oder RGBA-Bild ohne Eingabemetadaten."""
    if image.mode not in ("RGB", "RGBA"):
        raise ValueError(tr("Für HEIC ist ein RGB- oder RGBA-Bild erforderlich."))
    if type(quality) is not int or not 0 <= quality <= 100:
        raise ValueError(tr("Die HEIC-Qualität muss eine ganze Zahl zwischen 0 und 100 sein."))
    width, height = image.size
    if width == 0 or height == 0:
        raise ValueError(tr("Ein leeres Bild kann nicht als HEIC gespeichert werden."))

    io = _image_io()
    has_alpha = image.mode == "RGBA"
    alpha = _CG_IMAGE_ALPHA_LAST if has_alpha else _CG_IMAGE_ALPHA_NONE_SKIP_LAST
    # ImageIO verfälscht bei 24-Bit-RGB die Farbe einzelner schmaler Bilder.
    # RGBX liefert dieselben Farbwerte in einem 32-Bit-Pixel ohne Alphakanal.
    pixels = image.tobytes("raw", "RGBA" if has_alpha else "RGBX")
    # Der Python-Puffer bleibt bis zur Freigabe des CGImage gültig.
    with _release_scope(io, tr("Der HEIC-Encoder konnte das Bild nicht vorbereiten.")) as own:
        heic_type = own(io.create_string(None, _HEIC_TYPE, _CF_STRING_ENCODING_UTF8))
        data = own(io.wrap_bytes(None, pixels, len(pixels), io.null_allocator))
        color_space = own(io.create_color_space(io.srgb_name))
        provider = own(io.create_provider(data))
        cg_image = own(io.create_image(
            width, height, 8, 32, width * 4, color_space, alpha,
            provider, None, False, _CG_RENDERING_INTENT_DEFAULT,
        ))
        quality_number = ctypes.c_double(quality / 100)
        value = _REF(own(io.create_number(None, _CF_NUMBER_DOUBLE, ctypes.byref(quality_number))))
        options = own(io.create_dictionary(
            None, ctypes.byref(io.quality_key), ctypes.byref(value), 1, None, None,
        ))
        output = own(io.create_data(None, 0))
        destination = io.create_destination(output, heic_type, 1, None)
        if not destination:
            raise OSError(tr("Der HEIC-Encoder von macOS ist nicht verfügbar."))
        io.add_image(own(destination), cg_image, options)
        if not io.finalize(destination):
            raise OSError(tr("Der HEIC-Encoder konnte das Bild ({0} × {1}) nicht speichern.", width, height))
        return ctypes.string_at(io.data_pointer(output), io.data_length(output))


def decode_preview(data: bytes) -> Image.Image:
    """Liest die Vorschau eigener HEIC-Ausgaben in sRGB zurück."""
    io = _image_io()
    error = tr("Die HEIC-Vorschau konnte nicht gelesen werden.")
    with _release_scope(io, error) as own:
        contents = own(io.wrap_bytes(None, data, len(data), io.null_allocator))
        source = own(io.create_source(contents, None))
        source_type = own(io.create_string(None, _HEIC_TYPE, _CF_STRING_ENCODING_UTF8))
        actual_type = io.source_type(source)
        if not actual_type or not io.equal(actual_type, source_type):
            raise OSError(error)
        cg_image = own(io.read_image(source, 0, None))
        width, height = io.image_width(cg_image), io.image_height(cg_image)
        has_alpha = io.image_alpha(cg_image) not in (
            _CG_IMAGE_ALPHA_NONE, _CG_IMAGE_ALPHA_NONE_SKIP_LAST, _CG_IMAGE_ALPHA_NONE_SKIP_FIRST,
        )
        alpha = _CG_IMAGE_ALPHA_PREMULTIPLIED_LAST if has_alpha else _CG_IMAGE_ALPHA_NONE_SKIP_LAST
        # Der Python-Puffer bleibt bis zur Freigabe des Bitmap-Kontexts gültig.
        pixels = ctypes.create_string_buffer(width * height * 4)
        color_space = own(io.create_color_space(io.srgb_name))
        context = own(io.create_context(
            pixels, width, height, 8, width * 4, color_space, alpha | _CG_BITMAP_BYTE_ORDER_32_BIG,
        ))
        io.draw_image(context, _CGRect(0, 0, width, height), cg_image)
        mode, raw_mode = ("RGBA", "RGBa") if has_alpha else ("RGB", "RGBX")
        return Image.frombytes(mode, (width, height), pixels, "raw", raw_mode)
