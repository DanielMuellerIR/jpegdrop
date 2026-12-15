#!/usr/bin/env python3
"""JPEG-XL-Brücke für arm64 ab macOS 12 bauen und optional ins Bundle legen."""
from __future__ import annotations

import argparse
import ctypes
import fcntl
import hashlib
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import tarfile
import tempfile
from typing import NamedTuple
from urllib.request import urlopen


REPO = Path(__file__).resolve().parents[1]
CACHE = REPO / ".cache/jxl"
VERSION = "0.13.0"
MIN_MACOS = "12.0"
LIBRARY = "libjpegdrop_jxl.dylib"


class Source(NamedTuple):
    repository: str
    revision: str
    sha256: str

    @property
    def name(self) -> str:
        return self.repository.rsplit("/", 1)[-1]

    @property
    def directory(self) -> str:
        return f"{self.name}-{self.revision.removeprefix('refs/tags/v')}"


LIBJXL = Source("libjxl/libjxl", f"refs/tags/v{VERSION}",
                "24d18c9af2d1f5a17730b3f8d3f70a5c16e5ac303f5d9d5fe9dc00cf7ca82af2")
# Abhängigkeiten aus deps.sh desselben libjxl-Tags.
DEPENDENCIES = (
    Source("google/brotli", "db24a98aed38a16de78cc05ca15cdd8dc2a0d92d",
           "113b9685dfc14dd2f3360d077283266eec2fbdfb0fe3e5600f11be151da0d68e"),
    Source("google/highway", "457c891775a7397bdb0376bb1031e6e027af1c48",
           "5124b0501c98d9930dbb065bfa1a5bbbd59ce0f12facb7e1e33aaef01a5f1f1a"),
    Source("google/skcms", "96d9171c94b937a1b5f0293de7309ac16311b722",
           "9bb4b5bba0b7c04f6c2bce9ff713d61e23c9a20c4945161ae16290498ad74627"),
)

CMAKE_PROJECT = """\
cmake_minimum_required(VERSION 3.16...3.27)
project(JPEGdropJXL LANGUAGES C CXX)
add_compile_options("-ffile-prefix-map=${JPEGDROP_SOURCE_DIR}=.")
add_subdirectory("${LIBJXL_SOURCE_DIR}" libjxl EXCLUDE_FROM_ALL)

add_library(jpegdrop_jxl SHARED "${JPEGDROP_SOURCE_DIR}/app/jxl_bridge.cc")
target_compile_features(jpegdrop_jxl PRIVATE cxx_std_17)
target_link_libraries(jpegdrop_jxl PRIVATE jxl)
target_link_options(jpegdrop_jxl PRIVATE "LINKER:-dead_strip"
    "LINKER:-exported_symbol,_jpegdrop_jxl_*")
set_target_properties(jpegdrop_jxl PROPERTIES
    CXX_VISIBILITY_PRESET hidden
    VISIBILITY_INLINES_HIDDEN ON
    BUILD_WITH_INSTALL_NAME_DIR ON
    INSTALL_NAME_DIR "@rpath"
    SKIP_BUILD_RPATH ON)
"""


def sha256(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def verified_archive(source: Source, downloads: Path) -> Path:
    archive = downloads / f"{source.directory}.tar.gz"
    if not archive.exists():
        url = f"https://codeload.github.com/{source.repository}/tar.gz/{source.revision}"
        print(f"Lade {source.directory} …", flush=True)
        with tempfile.TemporaryDirectory(prefix="download-", dir=downloads) as temporary:
            download = Path(temporary) / archive.name
            with urlopen(url, timeout=60) as response, download.open("wb") as file:
                shutil.copyfileobj(response, file)
            if sha256(download) != source.sha256:
                raise ValueError(f"SHA-256 stimmt nicht: {source.directory}")
            download.replace(archive)
    elif sha256(archive) != source.sha256:
        raise ValueError(f"SHA-256 stimmt nicht: {archive}. Archiv entfernen und erneut bauen.")
    return archive


def prepare_sources() -> Path:
    downloads = CACHE / "downloads"
    downloads.mkdir(exist_ok=True)
    sources = (LIBJXL, *DEPENDENCIES)
    archives = {source: verified_archive(source, downloads) for source in sources}
    key = hashlib.sha256("".join(source.sha256 for source in sources).encode("ascii"))
    destination = CACHE / f"{LIBJXL.directory}-{key.hexdigest()[:16]}"
    if destination.exists():
        return destination

    with tempfile.TemporaryDirectory(prefix="sources-", dir=CACHE) as temporary:
        root = Path(temporary)
        for source in sources:
            with tarfile.open(archives[source]) as archive:
                archive.extractall(root, filter="data")
        libjxl = root / LIBJXL.directory
        for source in DEPENDENCIES:
            submodule = libjxl / "third_party" / source.name
            if submodule.exists():
                submodule.rmdir()
            (root / source.directory).rename(submodule)
        libjxl.rename(destination)
    return destination


def output(*args: str | Path) -> str:
    return subprocess.check_output(args, text=True).strip()


def configure(cmake: str, source: Path, build: Path) -> None:
    project = CACHE / "project"
    project.mkdir(exist_ok=True)
    cmakelists = project / "CMakeLists.txt"
    if not cmakelists.exists() or cmakelists.read_text() != CMAKE_PROJECT:
        cmakelists.write_text(CMAKE_PROJECT)

    disabled = ("BENCHMARK", "COVERAGE", "DEVTOOLS", "DOXYGEN", "EXAMPLES", "FUZZERS",
                "JNI", "MANPAGES", "OPENEXR", "PLUGINS", "SJPEG", "TCMALLOC", "TOOLS",
                "VIEWERS")
    subprocess.run([
        cmake, "-S", project, "-B", build, "-G", "Unix Makefiles",
        f"-DJPEGDROP_SOURCE_DIR={REPO}", f"-DLIBJXL_SOURCE_DIR={source}",
        "-DCMAKE_BUILD_TYPE=Release", "-DCMAKE_MAKE_PROGRAM=/usr/bin/make",
        f"-DCMAKE_C_COMPILER={output('xcrun', '--find', 'clang')}",
        f"-DCMAKE_CXX_COMPILER={output('xcrun', '--find', 'clang++')}",
        "-DCMAKE_C_FLAGS=", "-DCMAKE_CXX_FLAGS=", "-DCMAKE_SHARED_LINKER_FLAGS=",
        "-DCMAKE_OSX_ARCHITECTURES=arm64", f"-DCMAKE_OSX_DEPLOYMENT_TARGET={MIN_MACOS}",
        f"-DCMAKE_OSX_SYSROOT={output('xcrun', '--sdk', 'macosx', '--show-sdk-path')}",
        "-DCMAKE_DISABLE_FIND_PACKAGE_PNG=ON", "-DCMAKE_DISABLE_FIND_PACKAGE_PkgConfig=ON",
        "-DBUILD_SHARED_LIBS=OFF", "-DBUILD_TESTING=OFF", "-DPROVISION_DEPENDENCIES=OFF",
        "-DJPEGXL_BUNDLE_LIBPNG=OFF",
        "-DJPEGXL_ENABLE_SKCMS=ON", "-DJPEGXL_ENABLE_TRANSCODE_JPEG=ON",
        f"-DJPEGXL_VERSION={VERSION}",
        *(f"-DJPEGXL_ENABLE_{option}=OFF" for option in disabled),
    ], check=True)


def verify(library: Path) -> None:
    if output("xcrun", "lipo", "-archs", library) != "arm64":
        raise ValueError("JPEG-XL-Bibliothek enthält keinen reinen arm64-Build.")

    identity, *dependencies = output("xcrun", "otool", "-L", library).splitlines()[1:]
    if identity.strip().split()[0] != f"@rpath/{LIBRARY}":
        raise ValueError("JPEG-XL-Bibliothek enthält eine ungültige Einbindungsadresse.")
    for dependency in dependencies:
        path = dependency.strip().split()[0]
        if not path.startswith(("/usr/lib/", "/System/Library/")):
            raise ValueError(f"Externe Laufzeitabhängigkeit der JPEG-XL-Bibliothek: {path}")

    load_commands = output("xcrun", "otool", "-l", library)
    minimum = re.search(r"^\s*minos\s+(\S+)", load_commands, re.MULTILINE)
    if not minimum or minimum[1] != MIN_MACOS or "LC_RPATH" in load_commands:
        raise ValueError(f"JPEG-XL-Bibliothek benötigt die Zielversion macOS {MIN_MACOS} ohne RPATH.")
    binary = library.read_bytes()
    if any(path in binary for path in (os.fsencode(REPO), b"/Users/", b"/opt/homebrew/")):
        raise ValueError("JPEG-XL-Bibliothek enthält Pfade des Build-Rechners.")

    ctypes.CDLL(str(library))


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


def embed(contents: Path, library: Path, source: Path) -> None:
    frameworks = contents / "Frameworks"
    notices = contents / "Resources/Licenses"
    for path in (frameworks, notices):
        path.mkdir(parents=True, exist_ok=True)

    place_file(library, frameworks / LIBRARY)
    for name in ("LICENSE", "PATENTS", "AUTHORS"):
        place_file(source / name, notices / f"libjxl-{name}.txt")
    for dependency in DEPENDENCIES:
        directory = source / "third_party" / dependency.name
        for notice in sorted(directory.glob("LICENSE*")):
            place_file(notice, notices / f"{dependency.name}-{notice.name}.txt")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", type=Path, help="Unsigniertes App-Bundle im Build-Verzeichnis")
    args = parser.parse_args()
    try:
        if platform.system() != "Darwin" or platform.machine() != "arm64":
            raise ValueError("Der JPEG-XL-Build benötigt einen nativen arm64-Prozess unter macOS.")
        cmake = shutil.which("cmake")
        if cmake is None:
            raise ValueError("CMake fehlt im PATH.")
        contents = bundle_contents(args.app) if args.app is not None else None

        CACHE.mkdir(parents=True, exist_ok=True)
        with (CACHE / "build.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            source = prepare_sources()
            build = CACHE / "build"
            configure(cmake, source, build)
            subprocess.run([cmake, "--build", build, "--target", "jpegdrop_jxl", "--parallel",
                            str(min(os.cpu_count() or 1, 8))], check=True)
            library = build / LIBRARY
            verify(library)
            published = CACHE / LIBRARY
            place_file(library, published)
            if contents is not None:
                embed(contents, published, source)
        print(f"JPEG-XL-Bibliothek geprüft: {published}")
    except (OSError, ValueError, tarfile.TarError, subprocess.CalledProcessError) as error:
        parser.exit(2, f"FEHLER: {error}\n")


if __name__ == "__main__":
    main()
