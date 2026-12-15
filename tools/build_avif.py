#!/usr/bin/env python3
"""10-Bit-AVIF-Bibliothek aus geprüften Quellen bauen und optional einbetten."""

import argparse
import fcntl
import hashlib
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import tarfile
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
BRIDGE = ROOT / "tools/avif_bridge"
CACHE = ROOT / ".cache/avif"
LIBRARY = "libjpegdrop_avif.dylib"
MIN_MACOS = "12.0"
AOM = (
    "libaom-3.15.3",
    "https://storage.googleapis.com/aom-releases/libaom-3.15.3.tar.gz",
    "12c01dc731ed7b5a999e28120b45bf58a002ba3435a4ba2cfbc1e084a27c9c04",
)
AVIF = (
    "libavif-1.4.2",
    "https://codeload.github.com/AOMediaCodec/libavif/tar.gz/refs/tags/v1.4.2",
    "2b645287340ba5a631d268b551dc2d72bd73ac33335962dd36dcdb6d8366921d",
)
LICENSES = {
    f"{AOM[0]}/LICENSE": "libaom-LICENSE.txt",
    f"{AOM[0]}/PATENTS": "libaom-PATENTS.txt",
    f"{AOM[0]}/third_party/fastfeat/LICENSE": "libaom-fastfeat-LICENSE.txt",
    f"{AOM[0]}/third_party/vector/LICENSE": "libaom-vector-LICENSE.txt",
    f"{AVIF[0]}/LICENSE": "libavif-LICENSE.txt",
}


def sha256(path: Path) -> str:
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def unpack(package: tuple[str, str, str], working: Path) -> Path:
    name, url, expected_digest = package
    archive = CACHE / f"{name}.tar.gz"
    if not archive.is_file() or sha256(archive) != expected_digest:
        temporary = working / archive.name
        request = Request(url, headers={"User-Agent": "JPEGdrop-build"})
        with urlopen(request, timeout=60) as source, temporary.open("wb") as target:
            shutil.copyfileobj(source, target)
        if sha256(temporary) != expected_digest:
            raise ValueError(f"{name}: unerwartete SHA256-Prüfsumme.")
        temporary.replace(archive)
    with tarfile.open(archive, "r:gz") as source:
        source.extractall(working, filter="data")
    return working / name


def output(*args: str | Path) -> str:
    return subprocess.check_output(args, text=True).strip()


def verify(library: Path) -> None:
    if output("xcrun", "lipo", "-archs", library) != "arm64":
        raise ValueError("Die 10-Bit-AVIF-Bibliothek enthält keinen reinen arm64-Build.")
    identity, *dependencies = output("xcrun", "otool", "-L", library).splitlines()[1:]
    if identity.strip().split()[0] != f"@rpath/{LIBRARY}":
        raise ValueError("Die 10-Bit-AVIF-Bibliothek enthält eine ungültige Einbindungsadresse.")
    for dependency in dependencies:
        path = dependency.strip().split()[0]
        if not path.startswith(("/usr/lib/", "/System/Library/")):
            raise ValueError(f"Externe Laufzeitabhängigkeit der 10-Bit-AVIF-Bibliothek: {path}")
    commands = output("xcrun", "otool", "-l", library)
    minimum = re.search(r"^\s*minos\s+(\S+)", commands, re.MULTILINE)
    if not minimum or minimum[1] != MIN_MACOS or "LC_RPATH" in commands:
        raise ValueError(f"Die 10-Bit-AVIF-Bibliothek benötigt die Zielversion macOS {MIN_MACOS} ohne RPATH.")
    binary = library.read_bytes()
    if any(path in binary for path in (os.fsencode(ROOT), b"/Users/", b"/opt/homebrew/")):
        raise ValueError("Die 10-Bit-AVIF-Bibliothek enthält Pfade des Build-Rechners.")


def build() -> None:
    stamp = CACHE / "build.sha256"
    source_files = [Path(__file__), BRIDGE / "CMakeLists.txt", BRIDGE / "encoder.c"]
    fingerprint = hashlib.sha256("".join(sha256(file) for file in source_files).encode()).hexdigest()
    if (
        stamp.is_file()
        and (CACHE / LIBRARY).is_file()
        and all((CACHE / filename).is_file() for filename in LICENSES.values())
        and stamp.read_text() == f"{fingerprint} {sha256(CACHE / LIBRARY)}\n"
    ):
        return
    with TemporaryDirectory(prefix="build-", dir=CACHE) as directory:
        working = Path(directory)
        aom = unpack(AOM, working)
        avif = unpack(AVIF, working)
        build_dir = working / "output"
        sdk = output("xcrun", "--sdk", "macosx", "--show-sdk-path")
        clang = output("xcrun", "--find", "clang")
        clangxx = output("xcrun", "--find", "clang++")
        subprocess.run(
            [
                "cmake", "-S", str(BRIDGE), "-B", str(build_dir),
                "-G", "Unix Makefiles", "-DCMAKE_MAKE_PROGRAM=/usr/bin/make",
                "-DCMAKE_BUILD_TYPE=Release",
                f"-DCMAKE_C_COMPILER={clang}",
                f"-DCMAKE_CXX_COMPILER={clangxx}",
                "-DCMAKE_C_FLAGS=", "-DCMAKE_CXX_FLAGS=", "-DCMAKE_SHARED_LINKER_FLAGS=",
                "-DCMAKE_OSX_ARCHITECTURES=arm64",
                f"-DCMAKE_OSX_DEPLOYMENT_TARGET={MIN_MACOS}",
                f"-DCMAKE_OSX_SYSROOT={sdk}",
                f"-DAOM_SOURCE={aom}", f"-DAVIF_SOURCE={avif}",
            ],
            check=True,
        )
        jobs = str(min(8, os.cpu_count() or 1))
        subprocess.run(["cmake", "--build", str(build_dir), "--target", "jpegdrop_avif", "--parallel", jobs], check=True)
        library = build_dir / LIBRARY
        verify(library)
        digest = sha256(library)
        for license_source, filename in LICENSES.items():
            license_file = working / filename
            shutil.copyfile(working / license_source, license_file)
            license_file.replace(CACHE / filename)
        library.replace(CACHE / LIBRARY)
        temporary_stamp = working / stamp.name
        temporary_stamp.write_text(f"{fingerprint} {digest}\n")
        temporary_stamp.replace(stamp)


def embed(app: Path) -> None:
    frameworks = app / "Contents/Frameworks"
    licenses = app / "Contents/Resources/Licenses"
    frameworks.mkdir(parents=True, exist_ok=True)
    licenses.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(CACHE / LIBRARY, frameworks / LIBRARY)
    for filename in LICENSES.values():
        shutil.copyfile(CACHE / filename, licenses / filename)


def validate_app(app: Path) -> None:
    contents = app.resolve() / "Contents"
    targets = [
        contents / "Frameworks" / LIBRARY,
        *(contents / "Resources/Licenses" / name for name in LICENSES.values()),
    ]
    for target in targets:
        if target.resolve().parts[1:2] in (("Applications",), ("System",)):
            raise ValueError(f"Geschütztes Build-Ziel: {target}")
    if app.suffix != ".app" or not contents.is_dir():
        raise ValueError("--app benötigt ein vorhandenes .app-Bundle mit Contents-Verzeichnis.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", type=Path)
    args = parser.parse_args()
    try:
        if platform.system() != "Darwin" or platform.machine() != "arm64":
            raise ValueError("Der 10-Bit-AVIF-Build benötigt einen nativen arm64-Prozess unter macOS.")
        if args.app is not None:
            validate_app(args.app)
        CACHE.mkdir(parents=True, exist_ok=True)
        with (CACHE / "build.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            build()
            if args.app is not None:
                embed(args.app)
    except (OSError, ValueError, tarfile.TarError, subprocess.CalledProcessError) as exc:
        parser.exit(2, f"10-Bit-AVIF konnte nicht gebaut werden: {exc}\n")
    print(f"10-Bit-AVIF: {CACHE / LIBRARY}")


if __name__ == "__main__":
    main()
