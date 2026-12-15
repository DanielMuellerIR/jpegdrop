import io
import random
import sys

import pytest
from PIL import Image, ImageCms
from pi_heif import open_heif

from app.heic_encoder import decode_preview, encode


requires_macos = pytest.mark.skipif(sys.platform != "darwin", reason="macOS ImageIO required")


@requires_macos
@pytest.mark.parametrize("top,bottom", [
    ((225, 86, 24), (18, 63, 209)),
    ((225, 86, 24, 63), (18, 63, 209, 204)),
])
def test_heic_keeps_pixel_geometry_color_and_alpha_without_source_metadata(top, bottom):
    mode = "RGBA" if len(top) == 4 else "RGB"
    image = Image.new(mode, (127, 131), top)
    image.paste(bottom, (0, 64, 127, 131))
    exif = Image.Exif()
    exif[274] = 6
    exif[315] = "Private author"
    image.info["exif"] = exif.tobytes()
    image.info["xmp"] = b"<x:xmpmeta>Private data</x:xmpmeta>"
    source_profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("LAB")).tobytes()
    image.info["icc_profile"] = source_profile

    encoded = encode(image, 85)
    assert encoded[4:12] == b"ftypheic"
    heif = open_heif(io.BytesIO(encoded))
    assert len(heif) == 1
    decoded = heif.to_pillow()
    assert decoded.size == image.size
    assert decoded.mode == mode
    for location, expected in (((63, 16), top), ((63, 115), bottom)):
        pixel = decoded.getpixel(location)
        assert pixel[:3] == pytest.approx(expected[:3], abs=12)
        assert pixel[3:] == pytest.approx(expected[3:], abs=3)
    assert not decoded.info.get("exif")
    assert not decoded.info.get("xmp")
    assert not decoded.info.get("metadata")
    assert not decoded.info.get("original_orientation")
    assert decoded.info.get("icc_profile") != source_profile


@requires_macos
def test_heic_honors_quality():
    size = (320, 256)
    pixels = random.Random(72).randbytes(3 * size[0] * size[1])
    image = Image.frombytes("RGB", size, pixels)

    assert len(encode(image, 15)) < len(encode(image, 95))


@requires_macos
def test_heic_preview_preserves_one_pixel_wide_color():
    # libheif verweigert bei sehr kleinen Bildern die gepolsterten HEVC-Ebenen.
    original = Image.new("RGB", (1, 3), (225, 86, 24))

    decoded = decode_preview(encode(original, 85))

    assert decoded.mode == original.mode
    assert decoded.size == original.size
    assert decoded.getpixel((0, 1)) == pytest.approx((225, 86, 24), abs=12)


@requires_macos
def test_heic_preview_preserves_rgba_and_pixel_order():
    top = (225, 86, 24, 63)
    bottom = (18, 63, 209, 204)
    original = Image.new("RGBA", (127, 131), top)
    original.paste(bottom, (0, 64, 127, 131))

    decoded = decode_preview(encode(original, 85))

    assert decoded.mode == original.mode
    assert decoded.size == original.size
    assert decoded.getpixel((63, 16)) == pytest.approx(top, abs=8)
    assert decoded.getpixel((63, 115)) == pytest.approx(bottom, abs=8)


@requires_macos
def test_heic_preview_rejects_other_formats():
    payload = io.BytesIO()
    Image.new("RGB", (64, 64)).save(payload, "PNG")

    with pytest.raises(OSError, match="HEIC-Vorschau"):
        decode_preview(payload.getvalue())


@pytest.mark.parametrize("mode,quality", [("L", 85), ("RGB", -1), ("RGB", 101), ("RGB", True)])
def test_heic_validates_pixel_format_and_quality(mode, quality):
    with pytest.raises(ValueError):
        encode(Image.new(mode, (64, 64)), quality)
