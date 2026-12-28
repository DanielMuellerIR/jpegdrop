"""Benannte Bildoptionen und private, atomar gespeicherte Profildefinitionen."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field, fields, replace
import fcntl
import json
import os
import stat
from pathlib import Path
import tempfile
import time
import unicodedata
import uuid

import jpegdrop
from app.i18n import tr
from app.input_plan import InventoryOptions

WEBSITE_ID = "00000000000000000000000000000002"
WEBSITE_CLI_ALIAS = "Website Photos"
MAX_PROFILES = 100
MAX_BYTES = 1024 * 1024
LOCK_TIMEOUT = 2.0
OPTION_KEYS = frozenset({"codec", "preset"} | {field.name for model in (jpegdrop.ImageOptions, InventoryOptions)
                                                for field in fields(model)})


class ProfileError(ValueError):
    pass


def normalized_name(name: str) -> str:
    if not isinstance(name, str):
        raise ProfileError(tr("Der Profilname muss Text sein."))
    name = unicodedata.normalize("NFC", name.strip())
    if not 1 <= len(name) <= 64 or any(unicodedata.category(char) in {"Cc", "Cs"} for char in name):
        raise ProfileError(tr("Profilnamen benötigen 1 bis 64 Zeichen ohne Steuerzeichen."))
    return name


def canonical_options(options: dict) -> tuple[tuple[str, object], ...]:
    if not isinstance(options, dict) or set(options) - OPTION_KEYS:
        raise ProfileError(tr("Das Profil enthält unbekannte Optionen."))
    data = {key: jpegdrop.DEFAULT_SETTINGS[key] for key in OPTION_KEYS}
    data.update(options)
    codec = data["codec"]
    if not isinstance(codec, str) or codec not in jpegdrop.CODECS:
        raise ProfileError(tr("Unbekannter Profil-Codec."))
    if "preset" not in options:
        data["preset"] = jpegdrop.CODECS[codec].default_preset
    if not isinstance(data["preset"], str) or data["preset"] not in {preset.name for preset in jpegdrop.CODECS[codec].presets}:
        raise ProfileError(tr("Das Preset passt nicht zum Profil-Codec."))
    try:
        image = jpegdrop.ImageOptions.from_settings(data)
        InventoryOptions.from_settings(data)
        if codec == "jpeg" and image.preserve_alpha:
            raise ValueError(tr("JPEG kann keine Transparenz erhalten."))
    except (ValueError, TypeError) as error:
        raise ProfileError(str(error)) from error
    data = jpegdrop.validated_settings(data)
    return tuple((key, data[key]) for key in sorted(OPTION_KEYS))


@dataclass(frozen=True)
class Profile:
    id: str
    name: str
    options: tuple[tuple[str, object], ...]
    translated_name: str | None = field(default=None, compare=False)

    @property
    def display_name(self) -> str:
        return self.translated_name or self.name

    def settings(self) -> dict:
        return dict(self.options)


def start_profiles() -> tuple[Profile, ...]:
    return tuple(Profile(identifier, name, canonical_options(options)) for identifier, name, options in (
        ("00000000000000000000000000000001", "Mail", {
            "codec": "jpeg", "preset": "hoch", "max_edge": 1600, "target_bytes": 500_000}),
        (WEBSITE_ID, "Website-Fotos", {
            "codec": "webp", "preset": "hoch", "max_edge": 2000}),
        ("00000000000000000000000000000003", "Screenshots", {
            "codec": "png", "preset": "verlustfrei", "preserve_alpha": True}),
    ))


def active_profile(settings: dict, profiles: tuple[Profile, ...]) -> Profile | None:
    values = canonical_options({key: settings[key] for key in OPTION_KEYS})
    return next((profile for profile in profiles
                 if profile.id == settings.get("profile_id") and profile.options == values), None)


def apply_profile(settings: dict, profile: Profile) -> dict:
    return {**settings, **profile.settings(), "profile_id": profile.id}


def size_summary(values: dict) -> str:
    edge = tr("max. {0} px", values["max_edge"]) if values["max_edge"] else tr("Originalmaße")
    if not values["target_bytes"]:
        return edge
    limit = tr(" · max. {0} Byte", values["target_bytes"])
    can_resize = values["allow_target_resize"] and (
        not values["max_edge"] or values["max_edge"] > values["minimum_target_edge"]
    )
    resize = tr(" · weiter verkleinern bis {0} px", values["minimum_target_edge"]) if can_resize else ""
    return edge + limit + resize


def profile_summary(profile: Profile) -> str:
    values = profile.settings()
    codec = jpegdrop.CODECS[values["codec"]]
    preset = jpegdrop.get_preset(codec, values["preset"])
    alpha = tr("Transparenz erhalten") if values["preserve_alpha"] else tr("Hintergrund {0}", values['background'])
    output = {"beside": tr("neben der Quelle"), "subfolder": tr("Unterordner {0}", values['output_subdir']),
              "directory": tr("Zielordner {0}", values['output_directory'])}[values["output_mode"]]
    folders = tr("mit Unterordnern") if values["recursive"] else tr("ohne Unterordner")
    tags = tr("Finder-Tags erhalten") if values["preserve_finder_tags"] else tr("ohne Finder-Tags")
    return f"{codec.label} · {preset.label} · {size_summary(values)}\n{alpha} · {folders} · {tags}\n{output}"


class ProfileStore:
    def __init__(self, path: Path | None = None):
        self.path = path or jpegdrop.SETTINGS_DIR / "profiles.json"

    def _read(self) -> bytes | None:
        if self.path.is_symlink():
            raise ProfileError(tr("Eine verknüpfte Profilbibliothek wird nicht überschrieben."))
        try:
            descriptor = os.open(self.path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            with os.fdopen(descriptor, "rb") as source:
                if not stat.S_ISREG(os.fstat(source.fileno()).st_mode):
                    raise ProfileError(tr("Die Profilbibliothek muss eine reguläre Datei sein."))
                raw = source.read(MAX_BYTES + 1)
        except FileNotFoundError:
            return None
        if len(raw) > MAX_BYTES:
            raise ProfileError(tr("Die Profilbibliothek überschreitet 1 MiB."))
        return raw

    def _load(self) -> tuple[list[Profile], bytes | None]:
        raw = self._read()
        if raw is None:
            return list(start_profiles()), None
        try:
            data = json.loads(raw)
            if (not isinstance(data, dict) or set(data) != {"schema", "profiles"}
                    or type(data["schema"]) is not int or data["schema"] != 1
                    or not isinstance(data["profiles"], list) or len(data["profiles"]) > MAX_PROFILES):
                raise ProfileError(tr("Unbekanntes oder ungültiges Profilschema; Datei bleibt erhalten."))
            profiles = []
            ids, names = set(), set()
            for item in data["profiles"]:
                if not isinstance(item, dict) or set(item) != {"id", "name", "options"}:
                    raise ProfileError(tr("Ungültiger Profileintrag."))
                identifier = item["id"]
                if (not isinstance(identifier, str) or len(identifier) != 32
                        or any(char not in "0123456789abcdef" for char in identifier) or identifier in ids):
                    raise ProfileError(tr("Ungültige oder doppelte Profil-ID."))
                name = normalized_name(item["name"])
                if name.casefold() in names:
                    raise ProfileError(tr("Doppelter Profilname."))
                ids.add(identifier); names.add(name.casefold())
                profiles.append(Profile(identifier, name, canonical_options(item["options"])))
            return profiles, raw
        except ProfileError:
            raise
        except (ValueError, UnicodeError, TypeError, KeyError, RecursionError) as error:
            raise ProfileError(tr("Profilbibliothek ist unlesbar; Datei bleibt erhalten.")) from error

    @staticmethod
    def _localized(profiles: list[Profile]) -> tuple[Profile, ...]:
        # Den ursprünglichen Startnamen nur zur Anzeige übersetzen. Gespeicherte
        # Namen (auch gleichlautende eigene Profile) haben immer Vorrang.
        title = tr("Website-Fotos")
        if not any(p.name.casefold() == title.casefold() for p in profiles):
            for index, profile in enumerate(profiles):
                if profile.id == WEBSITE_ID and profile.name == "Website-Fotos":
                    profiles = profiles.copy()
                    profiles[index] = replace(profile, translated_name=title)
                    break
        return tuple(profiles)

    def list(self) -> tuple[Profile, ...]:
        return self._localized(self._load()[0])

    @classmethod
    def _check_name(cls, profiles: list[Profile], name: str, identifier: str | None = None) -> None:
        for other in cls._localized(profiles):
            if other.id != identifier and name.casefold() in (other.name.casefold(), other.display_name.casefold()):
                raise ProfileError(tr("Ein Profil mit diesem Namen existiert bereits."))

    def by_name(self, name: str) -> Profile:
        name = normalized_name(name).casefold()
        profiles = self.list()
        for profile in profiles:
            if profile.name.casefold() == name:
                return profile
        # Neben dem stabilen CLI-Namen auch die Ausgabe von --list-profiles
        # akzeptieren. Gespeicherte Namen haben in beiden Fällen Vorrang.
        for profile in profiles:
            if (profile.id == WEBSITE_ID and profile.name == "Website-Fotos"
                    and name in (WEBSITE_CLI_ALIAS.casefold(), profile.display_name.casefold())):
                return profile
        raise ProfileError(tr("Profil nicht gefunden."))

    @contextmanager
    def _locked(self):
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        descriptor = os.open(self.path.with_suffix(".json.lock"), os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        with os.fdopen(descriptor, "r+") as lock:
            deadline = time.monotonic() + LOCK_TIMEOUT
            while True:
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    if time.monotonic() >= deadline:
                        raise ProfileError(tr("Die Profilbibliothek wird gerade bearbeitet; bitte erneut versuchen.")) from None
                    time.sleep(0.01)
            yield

    def _save(self, profiles: list[Profile], original: bytes | None) -> None:
        if len(profiles) > MAX_PROFILES:
            raise ProfileError(tr("Höchstens {0} Profile sind erlaubt.", MAX_PROFILES))
        data = {"schema": 1, "profiles": [{"id": profile.id, "name": profile.name,
                    "options": profile.settings()} for profile in profiles]}
        raw = (json.dumps(data, ensure_ascii=True, indent=2, sort_keys=True) + "\n").encode()
        if len(raw) > MAX_BYTES:
            raise ProfileError(tr("Die Profilbibliothek überschreitet 1 MiB."))
        descriptor, name = tempfile.mkstemp(prefix=".profiles-", dir=self.path.parent)
        temporary = Path(name)
        try:
            with os.fdopen(descriptor, "wb") as target:
                target.write(raw); target.flush(); os.fsync(target.fileno())
            current = self._read()
            if current != original:
                raise ProfileError(tr("Die Profilbibliothek wurde inzwischen geändert; bitte neu laden."))
            os.replace(temporary, self.path)
        finally:
            temporary.unlink(missing_ok=True)

    def create(self, name: str, options: dict) -> Profile:
        name = normalized_name(name)
        values = canonical_options(options)
        with self._locked():
            profiles, original = self._load()
            self._check_name(profiles, name)
            profile = Profile(uuid.uuid4().hex, name, values)
            self._save([*profiles, profile], original)
            return profile

    def update(self, identifier: str, *, name: str | None = None, options: dict | None = None,
               expected: Profile | None = None) -> Profile:
        with self._locked():
            profiles, original = self._load()
            index = next((index for index, profile in enumerate(profiles) if profile.id == identifier), None)
            if index is None:
                raise ProfileError(tr("Profil nicht gefunden."))
            old = profiles[index]
            if expected is not None and expected != old:
                raise ProfileError(tr("Das Profil wurde inzwischen geändert; bitte neu laden."))
            profile = Profile(old.id, normalized_name(name) if name is not None else old.name,
                              canonical_options(options) if options is not None else old.options)
            self._check_name(profiles, profile.name, identifier)
            if profile != old:
                profiles[index] = profile
                self._save(profiles, original)
            return profile

    def delete(self, identifier: str, *, expected: Profile | None = None) -> None:
        with self._locked():
            profiles, original = self._load()
            remaining = [profile for profile in profiles if profile.id != identifier]
            if len(remaining) == len(profiles):
                raise ProfileError(tr("Profil nicht gefunden."))
            if expected is not None and expected not in profiles:
                raise ProfileError(tr("Das Profil wurde inzwischen geändert; bitte neu laden."))
            self._save(remaining, original)
