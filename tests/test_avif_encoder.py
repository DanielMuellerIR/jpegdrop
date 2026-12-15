from array import array
from ctypes import CDLL, POINTER, c_char_p, c_int, c_size_t, c_uint16, c_void_p, cast
from io import BytesIO

from PIL import Image, _avif
import pytest

from app.avif_encoder import encode


def _depths(encoded: bytes) -> list[int]:
    # libavif schreibt für jeden AV1-Bilditem eine av1C-Konfiguration.
    # Das dritte Byte enthält die AV1-Flags high_bitdepth und twelve_bit.
    offsets = (
        offset for offset in range(4, len(encoded) - 7)
        if encoded[offset - 4:offset + 5] == b"\0\0\0\x0cav1C\x81"
    )
    return [12 if encoded[offset + 6] & 0x20 else 10 if encoded[offset + 6] & 0x40 else 8 for offset in offsets]


@pytest.mark.parametrize(
    ("mode", "pixel", "depths"),
    [("RGB", (37, 166, 219), [10]), ("RGBA", (37, 166, 219, 131), [10, 10])],
)
def test_encodes_ten_bit_color_and_alpha_without_source_metadata(mode, pixel, depths):
    source = Image.new(mode, (31, 21), pixel)
    source.info["xmp"] = b"JPEGdrop test metadata"
    encoded = encode(source, quality=90)

    assert _depths(encoded) == depths
    with Image.open(BytesIO(encoded)) as decoded:
        assert decoded.format == "AVIF"
        assert decoded.mode == mode
        assert decoded.size == source.size
        decoded_pixel = decoded.getpixel((15, 10))
        assert all(abs(a - b) <= 3 for a, b in zip(pixel[:3], decoded_pixel[:3]))
        assert decoded_pixel[3:] == pixel[3:]
        assert "xmp" not in decoded.info
        assert not decoded.getexif()


def test_gray16_preserves_all_1024_tones_at_lossless_quality():
    ramp = array("H", (round(value * 65535 / 1023) for value in range(1024)))
    source = Image.frombytes("I;16", (1024, 8), ramp.tobytes() * 8)
    encoded = encode(source, quality=100)
    assert _depths(encoded) == [10]

    # Pillows Python-Decoder erzeugt 8-Bit-RGB. Die dav1d-Dekodierung im
    # Pillow-Wheel liest direkt die 10-Bit-Werte aus dem AV1-Bilditem.
    lib = CDLL(_avif.__file__)
    for name, argument_types, return_type in (
        ("avifImageCreateEmpty", [], c_void_p),
        ("avifImageDestroy", [c_void_p], None),
        ("avifDecoderCreate", [], c_void_p),
        ("avifDecoderDestroy", [c_void_p], None),
        ("avifDecoderReadMemory", [c_void_p, c_void_p, c_char_p, c_size_t], c_int),
        ("avifImagePlane", [c_void_p, c_int], c_void_p),
    ):
        function = getattr(lib, name)
        function.argtypes = argument_types
        function.restype = return_type
    decoder = lib.avifDecoderCreate()
    image = lib.avifImageCreateEmpty()
    try:
        assert lib.avifDecoderReadMemory(decoder, image, encoded, len(encoded)) == 0
        plane = lib.avifImagePlane(image, 0)
        samples = cast(plane, POINTER(c_uint16 * 1024)).contents
        assert list(samples) == list(range(1024))
    finally:
        lib.avifImageDestroy(image)
        lib.avifDecoderDestroy(decoder)
