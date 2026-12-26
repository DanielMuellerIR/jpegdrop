"""Gemeinsame Pfadprüfung und Veröffentlichung nativer Bundle-Dateien."""

from pathlib import Path
import shutil
import tempfile


def bundle_contents(app: Path) -> Path:
    app = app.resolve()
    contents = app / "Contents"
    if app.suffix != ".app" or not contents.is_dir():
        raise ValueError("--app benötigt ein vorhandenes .app-Bundle mit Contents-Verzeichnis.")
    if any(app.is_relative_to(Path(root)) for root in ("/Applications", "/System")):
        raise ValueError(f"Geschütztes Build-Ziel: {app}")
    for path in (contents / "Frameworks", contents / "Resources/Licenses"):
        if not path.resolve().is_relative_to(app):
            raise ValueError(f"Build-Ziel liegt außerhalb des Bundles: {path}")
    return contents


def place_file(source: Path, destination: Path) -> None:
    # Erst nach vollständiger Kopie veröffentlichen, auch bei erneutem Aufruf.
    with tempfile.TemporaryDirectory(prefix="stage-", dir=destination.parent) as temporary:
        staged = Path(temporary) / destination.name
        shutil.copyfile(source, staged)
        staged.replace(destination)
