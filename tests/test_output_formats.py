"""Echte Dateiformate, Metadaten und Ausgabelimits im gemeinsamen Konvertierungspfad."""
import io
import os
from pathlib import Path
import plistlib
import subprocess

from PIL import Image, ImageCms
import pytest

import jpegdrop as jd
from app.jpeg_reconstruction import clean_jpeg


TAGS = "com.apple.metadata:_kMDItemUserTags"


def convert(source, codec, preset="hoch", **options):
    return jd.process_one(source, jd.CODECS[codec], preset, "-klein", options=jd.ImageOptions(**options))


def test_finder_tags_opt_in_without_unrelated_attributes(tmp_path):
    source = tmp_path / "Bild mit Umlaut ä.png"
    Image.new("RGB", (64, 64), "orange").save(source)
    raw = plistlib.dumps(["Blau\n4", "Auswahl"], fmt=plistlib.FMT_BINARY)
    subprocess.run(["xattr", "-wx", TAGS, raw.hex(), source], check=True)
    subprocess.run(["xattr", "-w", "example.private", "secret", source], check=True)
    original = source.read_bytes()
    plain = convert(source, "jpeg")
    tagged = convert(source, "jpeg", preserve_finder_tags=True)
    assert tagged["status"] == "ok"
    assert plain["target"] != tagged["target"]
    assert TAGS not in subprocess.check_output(["xattr", plain["target"]], text=True)
    assert "example.private" not in subprocess.check_output(["xattr", tagged["target"]], text=True)
    for path in (source, tagged["target"]):
        assert bytes.fromhex(subprocess.check_output(["xattr", "-px", TAGS, path], text=True)) == raw
    assert source.read_bytes() == original


def test_missing_tags_and_failed_transfer(tmp_path, monkeypatch):
    from app import finder_tags
    source = tmp_path / "a.png"
    Image.new("RGB", (8, 8)).save(source)
    assert convert(source, "jpeg", preserve_finder_tags=True)["status"] == "ok"

    def fail(source_fd):
        raise OSError("Dateisystem unterstützt keine Tags")

    monkeypatch.setattr(finder_tags, "read_tags", fail)
    result = convert(source, "jpeg", preserve_finder_tags=True)
    assert result["status"] == "warning"
    assert result["warnings"][0]["code"] == "finder_tags_failed"
    assert Path(result["target"]).exists()


def test_replaced_source_path_does_not_change_encoded_image_tags(tmp_path, monkeypatch):
    from app import finder_tags
    source = tmp_path / "source.png"
    replacement = tmp_path / "replacement.png"
    Image.new("RGB", (8, 8), "red").save(source)
    Image.new("RGB", (16, 16), "blue").save(replacement)
    original_tags = plistlib.dumps(["Original"], fmt=plistlib.FMT_BINARY)
    finder_tags.write_tags(source, original_tags)
    finder_tags.write_tags(replacement, plistlib.dumps(["Replacement"], fmt=plistlib.FMT_BINARY))
    encode = jd.encode_with_limit

    def replace_before_encoding(*args, **kwargs):
        replacement.replace(source)
        return encode(*args, **kwargs)

    monkeypatch.setattr(jd, "encode_with_limit", replace_before_encoding)
    result = convert(source, "jpeg", preserve_finder_tags=True)
    assert result["status"] == "ok", result
    assert (result["output_width"], result["output_height"]) == (8, 8)
    with Path(result["target"]).open("rb") as copy:
        assert finder_tags.read_tags(copy.fileno()) == original_tags


@pytest.mark.parametrize("progressive", [True, False])
def test_reconstruct_clean_jpeg_without_source_metadata(tmp_path, progressive):
    from app.jxl_encoder import reconstruct
    source = tmp_path / "photo.jpg"
    image = Image.effect_noise((128, 96), 50).convert("RGB")
    clean = io.BytesIO()
    image.save(clean, "JPEG", progressive=progressive)
    exif = Image.Exif()
    exif[315] = "Private author"
    image.save(source, exif=exif, comment=b"Secret", progressive=progressive)
    original = source.read_bytes()
    assert clean_jpeg(original + b"trailing info") == clean.getvalue()
    result = convert(source, "jxl", "jpeg")
    assert result["status"] == "ok", result
    assert reconstruct(Path(result["target"]).read_bytes()) == clean.getvalue()
    assert source.read_bytes() == original
    limited = convert(source, "jxl", "jpeg", target_bytes=1, allow_target_resize=True)
    assert limited["error_code"] == "target_size_unreachable"
    assert limited["target"] is None
    assert all(limited[key] is None for key in ("output_width", "output_height", "max_edge"))


@pytest.mark.parametrize("progressive", [True, False])
def test_reconstruct_restart_markers_with_fill_bytes(tmp_path, progressive):
    from app.jxl_encoder import reconstruct
    source = tmp_path / "restart.jpg"
    Image.effect_noise((128, 96), 50).save(source, restart_marker_blocks=1, progressive=progressive)
    original = source.read_bytes()
    marker = original.index(b"\xff\xd0")
    source.write_bytes(original[:marker] + b"\xff\xff" + original[marker:])
    result = convert(source, "jxl", "jpeg")
    assert result["status"] == "ok", result
    assert reconstruct(Path(result["target"]).read_bytes()) == clean_jpeg(original)


@pytest.mark.parametrize("codec,preset,extension", [("avif10", "hoch", "avif"), ("jxl", "jpeg", "jpg")])
def test_native_encoding_rejects_oversized_source_before_pillow(tmp_path, codec, preset, extension, monkeypatch):
    source = tmp_path / f"source.{extension}"
    Image.new("RGB", (32, 32)).save(source)
    with source.open("r+b") as file:
        file.truncate(1024 * 1024 * 1024)
    monkeypatch.setattr(jd.Image, "open", lambda *args: pytest.fail("Pillow wurde aufgerufen"))
    monkeypatch.setattr(jd, "_source_bytes", lambda *args: pytest.fail("Datei wurde eingelesen"))
    result = convert(source, codec, preset)
    assert result["error_code"] == "source_too_large", result
    assert result["target"] is None


def test_reconstruction_uses_validated_snapshot(tmp_path, monkeypatch):
    from app.jxl_encoder import reconstruct

    source = tmp_path / "source.jpg"
    Image.new("RGB", (32, 24), "red").save(source)
    checked = source.read_bytes()
    replacement = io.BytesIO()
    Image.new("RGB", (32, 24), "blue").save(replacement, "JPEG")
    other = replacement.getvalue()
    size = max(len(checked), len(other))
    source.write_bytes(checked.ljust(size, b"\0"))
    initial = source.stat()
    pillow_open = jd.Image.open

    def open_then_overwrite(*args, **kwargs):
        image = pillow_open(*args, **kwargs)
        source.write_bytes(other.ljust(size, b"\0"))
        os.utime(source, ns=(initial.st_atime_ns, initial.st_mtime_ns))
        return image

    monkeypatch.setattr(jd.Image, "open", open_then_overwrite)
    result = convert(source, "jxl", "jpeg")
    assert result["status"] == "ok", result
    assert reconstruct(Path(result["target"]).read_bytes()) == checked


def test_reconstruction_refuses_pixel_changes(tmp_path):
    source = tmp_path / "a.jpg"
    image = Image.new("RGB", (120, 80))
    exif = Image.Exif()
    exif[274] = 6
    profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    for kwargs in ({"exif": exif}, {"icc_profile": profile}, {}):
        image.save(source, **kwargs)
        result = convert(source, "jxl", "jpeg", max_edge=0 if kwargs else 60)
        assert result["error_code"] == "jpeg_reconstruction_unavailable"
        assert not list(tmp_path.glob("*.jxl"))


@pytest.mark.parametrize("codec,preset", [("avif10", "superklein"), ("heic", "superklein"),
                                          ("jxl", "verlustfrei"), ("jxl", "hoch")])
def test_new_formats_respect_limit_without_replacing_files(tmp_path, codec, preset):
    source = tmp_path / "image.png"
    Image.new("RGB", (128, 128), (12, 21, 33)).save(source)
    failed = convert(source, codec, preset, target_bytes=1)
    assert failed["error_code"] == "target_size_unreachable", failed
    assert list(tmp_path.iterdir()) == [source]
    result = convert(source, codec, preset, target_bytes=100000)
    assert result["size_limit_met"] and result["encoding_attempts"] == 1
    assert Path(result["target"]).stat().st_size == result["out_bytes"] <= 100000


def test_avif10_preserves_big_endian_tiff_tones_when_resizing(tmp_path):
    source = tmp_path / "gray.tif"
    image = Image.new("I;16B", (128, 128), 32768)
    image.save(source)
    result = convert(source, "avif10", max_edge=16)
    with Image.open(result["target"]) as decoded:
        assert decoded.size == (16, 16)
        assert decoded.getpixel((8, 8)) == pytest.approx((128, 128, 128), abs=3)
