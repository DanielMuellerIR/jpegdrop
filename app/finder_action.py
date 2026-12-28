"""Finder-Schnellaktion mit überprüfbarer Herkunft und sicherer Dateiübergabe."""
from __future__ import annotations

from contextlib import ExitStack, contextmanager
import ctypes
import fcntl
import hashlib
import json
import os
from pathlib import Path
import plistlib
import shutil
import stat
import subprocess
import tempfile

from app.i18n import tr

WORKFLOW_NAME = "Mit JPEGdrop konvertieren.workflow"
INSTALLED_APP = Path("/Applications/JPEGdrop.app")
BUNDLE_ID = "de.dm0.jpegdrop"
RECEIPT = "Contents/jpegdrop-receipt.json"
BASE_FILES = {"Contents/Info.plist", "Contents/document.wflow"}
SERVICE_STRINGS = {lang: f"Contents/Resources/{lang}.lproj/ServicesMenu.strings" for lang in ("de", "en")}
CURRENT_FILES = BASE_FILES | set(SERVICE_STRINGS.values())
MAX_FILE_BYTES = 1024 * 1024
DIRECTORY_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


def _directories(files) -> set[Path]:
    return {parent for name in files for parent in Path(name).parents if parent != Path(".")}


def _read_workflow_file(directory: int, name: str) -> bytes:
    descriptor = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
    with os.fdopen(descriptor, "rb") as source:
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise ValueError()
        data = source.read(MAX_FILE_BYTES + 1)
        if len(data) > MAX_FILE_BYTES:
            raise ValueError()
        return data


SCRIPT = '''set -eu
app=/Applications/JPEGdrop.app
[ "$#" -gt 0 ] || exit 0
/usr/bin/codesign --verify --deep --strict -R='anchor apple generic and identifier "de.dm0.jpegdrop"' "$app"
/usr/bin/xcrun stapler validate "$app" >/dev/null
/usr/sbin/spctl --assess --type exec "$app"
# Finder liefert absolute Pfade als Argumente, niemals als Shell-Quelltext.
/usr/bin/open -g -a "$app" -- "$@"
'''


def workflow_files() -> dict[str, bytes]:
    action = {
        "AMAccepts": {"Container": "List", "Optional": True, "Types": ["com.apple.cocoa.string"]},
        "AMProvides": {"Container": "List", "Types": ["com.apple.cocoa.string"]},
        "AMActionVersion": "2.0.3", "AMApplication": ["Automator"],
        "AMParameterProperties": {key: {} for key in ("COMMAND_STRING", "CheckedForUserDefaultShell", "inputMethod", "shell", "source")},
        "ActionBundlePath": "/System/Library/Automator/Run Shell Script.action",
        "ActionName": "Run Shell Script", "BundleIdentifier": "com.apple.RunShellScript",
        "CFBundleVersion": "2.0.3", "Class Name": "RunShellScriptAction",
        "ActionParameters": {"COMMAND_STRING": SCRIPT, "CheckedForUserDefaultShell": True,
                             "inputMethod": 1, "shell": "/bin/bash", "source": ""},
        "CanShowSelectedItemsWhenRun": False, "CanShowWhenRun": True,
        "UUID": "A9922B72-FCB4-4DC7-AC52-635B9E014B88", "isViewVisible": True,
    }
    metadata = {
        "serviceApplicationBundleID": "com.apple.finder",
        "serviceApplicationPath": "/System/Library/CoreServices/Finder.app",
        "serviceInputTypeIdentifier": "com.apple.Automator.fileSystemObject",
        "serviceOutputTypeIdentifier": "com.apple.Automator.nothing",
        "serviceProcessesInput": False, "workflowTypeIdentifier": "com.apple.Automator.servicesMenu",
        "useAutomaticInputType": False, "presentationMode": 15,
    }
    # Der Dateiname bleibt stabil, damit die Aktion auch nach einem
    # Sprachwechsel erkannt und nur anhand ihres Belegs entfernt wird.
    german = "Mit JPEGdrop konvertieren"
    english = "Convert with JPEGdrop"
    info = {"CFBundleDevelopmentRegion": "en", "NSServices": [{"NSMenuItem": {"default": english},
        "NSMessage": "runWorkflowAsService", "NSRequiredContext": {"NSApplicationIdentifier": "com.apple.finder"},
        "NSSendFileTypes": ["public.item"]}]}
    files = {
        "Contents/Info.plist": plistlib.dumps(info),
        "Contents/document.wflow": plistlib.dumps({"AMDocumentVersion": "2", "AMApplicationBuild": "523",
            "AMApplicationVersion": "2.10", "actions": [{"action": action}], "connectors": {}, "workflowMetaData": metadata}),
    }
    for language, title in (("de", german), ("en", english)):
        files[SERVICE_STRINGS[language]] = plistlib.dumps({english: title, "default": title})
    files[RECEIPT] = (json.dumps({"owner": BUNDLE_ID, "schema": 1,
        "files": {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}}, sort_keys=True) + "\n").encode()
    return files


def verify_installed_app() -> None:
    commands = [
        ["/usr/bin/codesign", "--verify", "--deep", "--strict", "-R=anchor apple generic and identifier \"de.dm0.jpegdrop\"", str(INSTALLED_APP)],
        ["/usr/bin/xcrun", "stapler", "validate", str(INSTALLED_APP)],
        ["/usr/sbin/spctl", "--assess", "--type", "exec", str(INSTALLED_APP)],
    ]
    for command in commands:
        try:
            result = subprocess.run(command, capture_output=True, timeout=30)
        except subprocess.TimeoutExpired as error:
            raise ValueError(tr("Die Prüfung der installierten JPEGdrop-App hat zu lange gedauert.")) from error
        if result.returncode:
            raise ValueError(tr("Bitte zuerst eine gültig signierte und notarisierte JPEGdrop-App nach /Applications installieren."))


def rename_exclusive(source: Path, destination: Path) -> None:
    # rename(2) dürfte ein fremdes leeres Verzeichnis ersetzen. RENAME_EXCL
    # schützt auch dann, wenn zwischen Prüfung und Veröffentlichung jemand anlegt.
    libc = ctypes.CDLL("/usr/lib/libSystem.B.dylib", use_errno=True)
    rename = libc.renamex_np
    rename.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint]
    rename.restype = ctypes.c_int
    if rename(os.fsencode(source), os.fsencode(destination), 0x00000004):
        number = ctypes.get_errno()
        raise OSError(number, os.strerror(number), str(destination))


def _verify_unchanged(name, parent, original, initial_directories, files, directories):
    if files != original or directories.keys() != initial_directories.keys():
        raise ValueError(tr("Die Schnellaktion wurde inzwischen geändert; sie bleibt erhalten."))
    for relative, descriptor in directories.items():
        identity = os.fstat(descriptor)
        initial = os.fstat(initial_directories[relative])
        entry = os.stat(relative.name if relative.parts else name,
                        dir_fd=directories[relative.parent] if relative.parts else parent,
                        follow_symlinks=False)
        if not (os.path.samestat(identity, initial) and os.path.samestat(identity, entry)):
            raise ValueError(tr("Die Schnellaktion wurde inzwischen geändert; sie bleibt erhalten."))


class FinderAction:
    def __init__(self, services: Path | None = None):
        self.services = services if services is not None else Path.home() / "Library/Services"
        self.path = self.services / WORKFLOW_NAME

    @contextmanager
    def _owned_files(self, root: Path, parent: int | None = None):
        with ExitStack() as opened:
            def open_directory(path, directory):
                descriptor = os.open(path, DIRECTORY_FLAGS, dir_fd=directory)
                opened.callback(os.close, descriptor)
                return descriptor

            try:
                # Links auf Paket- und Unterordnerebene werden nicht verfolgt.
                # Die geprüften Deskriptoren bleiben bis zum Entfernen geöffnet.
                directories = {Path("."): open_directory(root if parent is None else root.name, parent)}
                allowed = CURRENT_FILES | {RECEIPT}
                parents = _directories(allowed)
                pending = [Path(".")]
                names = set()
                while pending:
                    folder = pending.pop()
                    descriptor = directories[folder]
                    with os.scandir(descriptor) as entries:
                        for entry in entries:
                            relative = folder / entry.name
                            if relative in parents and entry.is_dir(follow_symlinks=False):
                                directories[relative] = open_directory(entry.name, descriptor)
                                pending.append(relative)
                            elif relative.as_posix() in allowed and entry.is_file(follow_symlinks=False):
                                names.add(relative.as_posix())
                            else:
                                raise ValueError()
                if (names not in (BASE_FILES | {RECEIPT}, allowed)
                        or directories.keys() != _directories(names) | {Path(".")}):
                    raise ValueError()
                files = {}
                for name in names:
                    relative = Path(name)
                    files[name] = _read_workflow_file(directories[relative.parent], relative.name)
                receipt = json.loads(files[RECEIPT])
                if (not isinstance(receipt, dict) or set(receipt) != {"schema", "owner", "files"}
                        or type(receipt["schema"]) is not int
                        or receipt["schema"] != 1 or receipt["owner"] != BUNDLE_ID
                        or not isinstance(receipt["files"], dict) or set(receipt["files"]) != names - {RECEIPT}
                        or any(hashlib.sha256(files[name]).hexdigest() != digest
                               for name, digest in receipt["files"].items())):
                    raise ValueError()
            except (ValueError, KeyError, TypeError, RecursionError, OSError) as error:
                raise ValueError(tr("Die vorhandene Schnellaktion ist fremd oder wurde geändert; sie bleibt erhalten.")) from error
            yield files, directories

    def _lock(self):
        self.services.mkdir(mode=0o700, parents=True, exist_ok=True)
        descriptor = os.open(self.services / ".jpegdrop-finder.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        lock = os.fdopen(descriptor, "r+")
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            lock.close()
            raise ValueError(tr("Die Finder-Schnellaktion wird gerade bearbeitet; bitte erneut versuchen.")) from None
        return lock

    def install(self) -> str:
        verify_installed_app()
        with self._lock():
            if self.path.exists() or self.path.is_symlink():
                with self._owned_files(self.path) as (existing, _):
                    if SERVICE_STRINGS["en"] not in existing:
                        return tr("Die bisherige Schnellaktion ist nur auf Deutsch verfügbar. "
                                  "Für beide Sprachen die Aktion entfernen und erneut einrichten.")
                    return tr("Die JPEGdrop-Schnellaktion ist bereits eingerichtet.")
            temporary = Path(tempfile.mkdtemp(prefix=".jpegdrop-finder-", dir=self.services))
            try:
                files = workflow_files()
                for folder in sorted(_directories(files)):
                    (temporary / folder).mkdir(mode=0o700)
                for name, data in files.items():
                    target = temporary / name
                    with target.open("xb") as output:
                        os.chmod(target, 0o600)
                        output.write(data)
                rename_exclusive(temporary, self.path)
            finally:
                if temporary.exists():
                    shutil.rmtree(temporary)
        return tr("Finder-Schnellaktion eingerichtet. Falls nötig unter Systemeinstellungen → Allgemein → Anmeldeobjekte & Erweiterungen → Finder aktivieren.")

    def remove(self) -> str:
        with self._lock():
            if not self.path.exists() and not self.path.is_symlink():
                return tr("Die JPEGdrop-Schnellaktion ist nicht eingerichtet.")
            with self._owned_files(self.path) as (original, initial_directories):
                temporary = Path(tempfile.mkdtemp(prefix=".jpegdrop-finder-", dir=self.services))
                moved = temporary / WORKFLOW_NAME
                try:
                    with ExitStack() as opened:
                        parent = os.open(temporary, DIRECTORY_FLAGS)
                        opened.callback(os.close, parent)
                        rename_exclusive(self.path, moved)
                        removing = False
                        try:
                            with self._owned_files(moved, parent) as (files, directories):
                                _verify_unchanged(moved.name, parent, original, initial_directories,
                                                 files, directories)
                                removing = True
                                for name in files:
                                    relative = Path(name)
                                    os.unlink(relative.name, dir_fd=directories[relative.parent])
                                for folder in sorted(_directories(files), reverse=True):
                                    os.rmdir(folder.name, dir_fd=directories[folder.parent])
                                os.rmdir(moved.name, dir_fd=parent)
                        except (ValueError, OSError):
                            if not removing:
                                rename_exclusive(moved, self.path)
                            raise
                finally:
                    if not os.path.lexists(moved):
                        temporary.rmdir()
        return tr("JPEGdrop-Schnellaktion entfernt.")
