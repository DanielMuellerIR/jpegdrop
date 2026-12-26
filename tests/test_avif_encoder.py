from array import array
from ctypes import CDLL, POINTER, c_char_p, c_int, c_size_t, c_uint16, c_void_p, cast
from io import BytesIO
from pathlib import Path
import struct
import zlib

from PIL import Image, ImageCms, _avif
import pytest

import jpegdrop as jd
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

    assert _luma_row(encoded, 1024) == list(range(1024))


def _luma_row(encoded, width):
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
        assert plane
        return list(cast(plane, POINTER(c_uint16 * width)).contents)
    finally:
        lib.avifImageDestroy(image)
        lib.avifDecoderDestroy(decoder)


def _color_ramp(alpha=False):
    # Pillow kann selbst kein 16-Bit-RGB-PNG schreiben. Jede Stufe dieses
    # dunklen Verlaufs erhöht R, G und B um genau einen 10-Bit-Schritt.
    def chunk(name, data):
        return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))

    header = struct.pack(">IIBBBBB", 128, 32, 16, 6 if alpha else 2, 0, 0, 0)
    row = b"\0" + b"".join(struct.pack(">HHH", x * 64 + 128, x * 64 + 512, x * 64 + 1024)
                           + (b"\x80\x00" if alpha else b"") for x in range(128))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(row * 32)) + chunk(b"IEND", b""))


@pytest.mark.parametrize("alpha", [False, True])
def test_color_gradient_survives_conversion_and_size_limit(tmp_path, alpha):
    source = tmp_path / "ramp.png"
    source.write_bytes(_color_ramp(alpha))
    result = jd.process_one(source, jd.CODECS["avif10"], "maximal", "-out",
                            options=jd.ImageOptions(preserve_alpha=alpha, target_bytes=5000))
    assert result["size_limit_met"], result
    encoded = Path(result["target"]).read_bytes()
    assert _depths(encoded) == ([10, 10] if alpha else [10])
    samples = _luma_row(encoded, 128)
    assert len(set(samples)) > 100
    assert sum(abs(value - (x + 7)) for x, value in enumerate(samples)) / 128 < 0.6
    with Image.open(BytesIO(encoded)) as decoded:
        assert decoded.mode == ("RGBA" if alpha else "RGB")
        if alpha:
            assert decoded.getpixel((64, 16))[3] == pytest.approx(128, abs=1)


def test_native_color_orientation_profile_and_resized_alpha(tmp_path):
    source = tmp_path / "color.png"
    exif = Image.Exif()
    exif[274] = 6
    exif[315] = "Private author"
    profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    image = Image.new("RGBA", (128, 96), (220, 30, 40, 128))
    image.paste((10, 70, 180, 255), (0, 48, 128, 96))
    image.save(source, exif=exif, icc_profile=profile)
    for alpha in (False, True):
        result = jd.process_one(source, jd.CODECS["avif10"], "maximal", "-out",
                                options=jd.ImageOptions(preserve_alpha=alpha, max_edge=64, background="#102030"))
        assert result["error"] is None
        assert result["alpha_preserved"] == alpha
        assert [w["code"] for w in result["warnings"]] == ([] if alpha else ["transparency_flattened"])
        with Image.open(result["target"]) as decoded:
            assert decoded.size == (48, 64)
            assert not decoded.getexif() and "icc_profile" not in decoded.info
            assert decoded.getpixel((8, 24))[:3] == pytest.approx((10, 70, 180), abs=4)
            expected = (220, 30, 40, 128) if alpha else (118, 31, 44)
            assert decoded.getpixel((40, 24)) == pytest.approx(expected, abs=4)


def test_invalid_profile_not_silently_discarded_by_core_image(tmp_path):
    source = tmp_path / "invalid.png"
    Image.new("RGB", (4, 4)).save(source, icc_profile=b"invalid profile")
    result = jd.process_one(source, jd.CODECS["avif10"], "hoch", "-out")
    assert result["error_code"] == "invalid_color_profile"
    assert result["target"] is None


@pytest.mark.parametrize("fmt", ["PNG", "JPEG", "TIFF"])
def test_avif10_does_not_publish_partial_color_images(tmp_path, fmt):
    source = tmp_path / "incomplete"
    Image.effect_noise((128, 128), 50).convert("RGB").save(source, fmt)
    data = source.read_bytes()
    source.write_bytes(data[:len(data) // 2])
    result = jd.process_one(source, jd.CODECS["avif10"], "hoch", "-out")
    assert result["status"] == "error"
    assert list(tmp_path.iterdir()) == [source]


def test_legacy_avif_reader_warns_about_8_bit_input(tmp_path, monkeypatch):
    source = tmp_path / "source.avif"
    Image.new("RGB", (32, 32), "orange").save(source)
    monkeypatch.setattr("platform.mac_ver", lambda: ("12.7.6", (), "arm64"))
    result = jd.process_one(source, jd.CODECS["avif10"], "hoch", "-out")
    assert result["status"] == "warning"
    assert result["warnings"][0]["code"] == "avif_input_8bit"
    assert _depths(Path(result["target"]).read_bytes()) == [10]


def test_avif10_tiff_falls_back_to_pillow_when_core_image_cannot_decode(tmp_path):
    source = tmp_path / "source.tif"
    Image.new("RGB", (32, 32), "orange").save(source, compression="lzma")
    result = jd.process_one(source, jd.CODECS["avif10"], "hoch", "-out")
    assert result["status"] == "warning", result
    assert result["warnings"][0]["code"] == "avif_input_8bit"
    assert _depths(Path(result["target"]).read_bytes()) == [10]
    with Image.open(result["target"]) as decoded:
        assert decoded.getpixel((16, 16)) == pytest.approx((255, 165, 0), abs=4)
