"""Isolierter Vorschauprozess; ausschließlich die gemeinsame Encoderpipeline."""
from pathlib import Path
import json
import os
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import jpegdrop
from app import finder_tags
from app.i18n import tr
from PIL import Image

MAX_SOURCE_BYTES = 256 * 1024 * 1024
MAX_SOURCE_PIXELS = 64_000_000


def source_signature(path: Path) -> tuple[int, ...]:
    if path.is_symlink():
        raise ValueError(tr("Symbolische Links werden wie bei regulären Aufträgen übersprungen. Bitte die Originaldatei wählen."))
    info = path.stat()
    if not path.is_file():
        raise ValueError(tr("Bitte eine einzelne Bilddatei wählen."))
    return _signature(info)


def _signature(info: os.stat_result) -> tuple[int, ...]:
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def render(source: Path, settings: dict, directory: Path) -> dict:
    signature = source_signature(source)
    if signature[2] > MAX_SOURCE_BYTES:
        raise ValueError(tr("Die Vorschau unterstützt Quelldateien bis 256 MiB."))
    # Beide Ansichten und der Encoder lesen dieselbe private Quellkopie.
    local = directory / ("source" + source.suffix)
    options = jpegdrop.ImageOptions.from_settings(settings)
    tag_warning = None
    with source.open("rb") as original, local.open("wb") as copy:
        if _signature(os.fstat(original.fileno())) != signature:
            raise ValueError(tr("Die Quelle wurde verändert. Bitte erneut eine Vorschau berechnen."))
        # Höchstens die zuvor geprüfte Dateigröße kopieren, auch wenn sie wächst.
        remaining = signature[2]
        while remaining:
            chunk = original.read(min(remaining, 1024 * 1024))
            if not chunk:
                break
            copy.write(chunk)
            remaining -= len(chunk)
        if options.preserve_finder_tags:
            try:
                tags = finder_tags.read_tags(original.fileno())
                if tags is not None:
                    finder_tags.write_tags(local, tags)
            except OSError as exc:
                tag_warning = finder_tags.transfer_warning(exc)
    if remaining or source_signature(source) != signature:
        raise ValueError(tr("Die Quelle wurde verändert. Bitte erneut eine Vorschau berechnen."))
    with Image.open(local) as opened:
        if opened.width * opened.height > MAX_SOURCE_PIXELS:
            raise ValueError(tr("Die Vorschau unterstützt Bilder bis 64 Megapixel."))
    codec = jpegdrop.get_codec(settings["codec"])
    result = jpegdrop.process_one(local, codec, settings["preset"], "-klein",
        options=options, output_directory=directory / "encoded")
    if tag_warning is not None and tag_warning not in result["warnings"]:
        result["warnings"].append(tag_warning)
        if result["status"] == "ok":
            result["status"] = "warning"
    result["source"] = str(source)
    if result["error"]:
        return {"result": result, "signature": signature}
    with Image.open(local) as opened:
        before = jpegdrop.normalize_image(opened, options=jpegdrop.ImageOptions(preserve_alpha=True))
        before.save(directory / "before.png", compress_level=1)
    target = Path(result["target"])
    if codec.name == "jxl":
        from app.jxl_encoder import decode
        preview = decode(target.read_bytes())
    elif codec.name == "heic":
        from app.heic_encoder import decode_preview
        preview = decode_preview(target.read_bytes())
    else:
        preview = Image.open(target)
    with preview as opened:
        opened.load()
        opened.save(directory / "after.png", format="PNG", compress_level=1)
    local.unlink()
    return {"result": result, "signature": signature,
            "before": str(directory / "before.png"), "after": str(directory / "after.png")}


if __name__ == "__main__":
    directory = Path(sys.argv[1])
    try:
        request = json.loads((directory / "request.json").read_text())
        response = render(Path(request["source"]), request["settings"], directory)
    except (OSError, ValueError, Image.DecompressionBombError, MemoryError) as error:
        response = {"error": str(error)}
    (directory / "response.json").write_text(json.dumps(response))
