"""Prüft die JPEG-XL-Brücke mit der für JPEGdrop gebauten libjxl."""

from io import BytesIO
import random

from PIL import Image
import pytest

from app import jxl_encoder


@pytest.fixture(scope="module")
def native_jxl():
    if not jxl_encoder._library_path().is_file():
        pytest.skip("Die JPEG-XL-Brücke wurde noch nicht gebaut.")
    return jxl_encoder


@pytest.mark.parametrize("mode", ["RGB", "RGBA"])
def test_lossless_preserves_every_sample(native_jxl, mode):
    size = 257, 193
    pixels = random.Random(7).randbytes(size[0] * size[1] * len(mode))
    image = Image.frombytes(mode, size, pixels)

    encoded = native_jxl.encode(image, distance=0.0)
    assert len(encoded) > 65536
    decoded = native_jxl.decode(encoded)
    assert (decoded.mode, decoded.size) == (mode, size)
    assert decoded.tobytes() == pixels


@pytest.mark.parametrize("opaque", [False, True])
def test_lossy_color_preserves_alpha(native_jxl, opaque):
    size = 63, 49
    pixels = random.Random(7).randbytes(size[0] * size[1] * 4)
    image = Image.frombytes("RGBA", size, pixels)
    if opaque:
        image.putalpha(255)

    decoded = native_jxl.decode(native_jxl.encode(image, distance=1.0))
    assert (decoded.mode, decoded.size) == ("RGBA", size)
    assert decoded.getchannel("A").tobytes() == image.getchannel("A").tobytes()
    assert decoded.convert("RGB").tobytes() != image.convert("RGB").tobytes()


@pytest.mark.parametrize("progressive", [False, True])
def test_transcode_reconstructs_jpeg_byte_for_byte(native_jxl, progressive):
    size = 401, 303
    image = Image.frombytes("RGB", size, random.Random(7).randbytes(size[0] * size[1] * 3))
    stream = BytesIO()
    image.save(stream, format="JPEG", quality=94, progressive=progressive)
    jpeg = stream.getvalue()
    assert len(jpeg) > 65536

    encoded = native_jxl.transcode(jpeg)
    assert native_jxl.reconstruct(encoded) == jpeg
    decoded = native_jxl.decode(encoded)
    assert (decoded.mode, decoded.size) == ("RGB", size)


def test_incomplete_stream_and_missing_reconstruction_are_errors(native_jxl):
    encoded = native_jxl.encode(Image.new("RGB", (37, 29)), distance=0.0)

    with pytest.raises(native_jxl.JXLError, match="dekodiert"):
        native_jxl.decode(encoded[:3])
    with pytest.raises(native_jxl.JXLError, match="rekonstruiert"):
        native_jxl.reconstruct(encoded)


def test_bundle_build_publishes_verified_codec_to_development_cache(tmp_path, monkeypatch):
    from tools import build_jxl

    app = tmp_path / "JPEGdrop.app"
    contents = app / "Contents"
    contents.mkdir(parents=True)
    cache = tmp_path / "cache"

    def prepare(workspace):
        for name in ("LICENSE", "PATENTS", "AUTHORS"):
            (workspace / name).write_text(name)
        return workspace

    def build(cmake, workspace, source):
        library = workspace / build_jxl.LIBRARY
        library.write_bytes(b"verified codec")
        return library

    monkeypatch.setattr("sys.argv", ["build_jxl.py", "--app", str(app)])
    monkeypatch.setattr(build_jxl, "CACHE", cache)
    monkeypatch.setattr(build_jxl, "bundle_contents", lambda _: contents)
    monkeypatch.setattr(build_jxl.shutil, "which", lambda _: "/usr/bin/cmake")
    monkeypatch.setattr(build_jxl, "prepare_sources", prepare)
    monkeypatch.setattr(build_jxl, "build_codec", build)
    build_jxl.main()

    assert (cache / build_jxl.LIBRARY).read_bytes() == b"verified codec"
    assert (contents / "Frameworks" / build_jxl.LIBRARY).read_bytes() == b"verified codec"
    assert not list(cache.glob("bundle-*"))
