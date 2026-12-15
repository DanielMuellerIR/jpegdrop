"""Echte Dateiformate, Metadaten und Ausgabelimits im gemeinsamen Konvertierungspfad."""
import io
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

    def fail(source, target):
        raise OSError("Dateisystem unterstützt keine Tags")

    monkeypatch.setattr(finder_tags, "copy_tags", fail)
    result = convert(source, "jpeg", preserve_finder_tags=True)
    assert result["status"] == "warning"
    assert result["warnings"][0]["code"] == "finder_tags_failed"
    assert Path(result["target"]).exists()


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
    result = convert(source, "avif10", max_edge=64)
    with Image.open(result["target"]) as decoded:
        assert decoded.size == (64, 64)
        assert decoded.getpixel((32, 32)) == pytest.approx((128, 128, 128), abs=3)
