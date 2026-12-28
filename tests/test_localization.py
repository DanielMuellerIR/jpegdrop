"""Sprache beim Prozessstart, übersetzte Cocoa-Controls und stabile Dateiformate."""

import ast
import json
import os
from pathlib import Path
import re
import shutil
import site
import string
import subprocess
import sys
import sysconfig
import textwrap

from PIL import Image
import pytest

from app.english import ARGPARSE, ENGLISH
from app.i18n import language_for

ROOT = Path(__file__).resolve().parents[1]


def test_catalog_covers_all_messages_and_preserves_format_fields():
    messages = set()
    for path in [ROOT / "jpegdrop.py", *(ROOT / "app").glob("*.py")]:
        for node in ast.walk(ast.parse(path.read_text())):
            if not isinstance(node, ast.Call) or getattr(node.func, "id", None) != "tr":
                continue
            message = ast.literal_eval(node.args[0])
            messages.add(message)
            fields = sorted(part[1:] for part in string.Formatter().parse(message) if part[1] is not None)
            assert sorted(part[1:] for part in string.Formatter().parse(ENGLISH[message])
                          if part[1] is not None) == fields, message
            assert {int(field[0]) for field in fields} == set(range(len(node.args) - 1)), message
    assert ENGLISH.keys() == messages | ARGPARSE.keys()
    for german, english in ARGPARSE.items():
        fields = r"%(?:\(\w+\))?[sr]"
        assert sorted(re.findall(fields, german)) == sorted(re.findall(fields, english))


@pytest.mark.parametrize("tag,expected", [
    ("de", "de"), ("de-AT", "de"), ("de_CH.UTF-8", "de"),
    ("en-DE", "en"), ("fr-CH", "en"), ("ja", "en"), ("", "en"), ("deu", "en"),
])
def test_language_is_independent_of_region(tag, expected):
    assert language_for(tag) == expected


def run_python(home, language, *args):
    env = dict(os.environ, HOME=str(home))
    env.pop("JPEGDROP_LANGUAGE", None)
    if language:
        env["JPEGDROP_LANGUAGE"] = language
    return subprocess.run([sys.executable, "-I", "-B", *args], env=env, cwd=ROOT,
                          text=True, capture_output=True, timeout=20)


@pytest.mark.parametrize("languages,title,preset,edge", [
    ("(de-CH,en)", "JPEGdrop Einstellungen", "Hoch (q85)", "Maximale Bildkante"),
    ("(en-GB,de)", "JPEGdrop Settings", "High (q85)", "Maximum edge length"),
    ("(fr,de,en)", "JPEGdrop Settings", "High (q85)", "Maximum edge length"),
])
def test_native_startup_and_settings(tmp_path, languages, title, preset, edge):
    result = run_python(tmp_path, None, "-c", textwrap.dedent("""
        import sys, json
        sys.path.insert(0, ".")
        import AppKit as A
        from app.menu_app import SettingsWindowController
        app = A.NSApplication.sharedApplication()
        app.setActivationPolicy_(A.NSApplicationActivationPolicyProhibited)
        form = SettingsWindowController.alloc().init()
        form._populate_from_settings()
        form._target_size.setStringValue_("75.5")
        print(json.dumps([form._window.title(), form._preset_popup.titleOfSelectedItem(),
                          form._max_edge.accessibilityLabel(), form._form_settings()["preset"],
                          form._form_settings()["target_bytes"]]))
        form._window.close()
    """), "-AppleLanguages", languages)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == [title, preset, edge, "hoch", 75500]


def test_launcher_and_native_bundle_agree_on_first_language(tmp_path):
    # Der direkte Python-Start testet weder den Launcher noch Foundations
    # Sprachwahl beim ersten Zugriff auf das Hauptbundle.
    contents = tmp_path / "JPEGdrop.app/Contents"
    executable = contents / "MacOS/JPEGdrop"
    resources = contents / "Resources"
    executable.parent.mkdir(parents=True)
    (resources / "app").mkdir(parents=True)
    shutil.copy(ROOT / "app/Info.plist", contents)
    for language in ("de", "en"):
        shutil.copytree(ROOT / f"app/{language}.lproj", resources / f"{language}.lproj")
    (resources / "python").symlink_to(sys.base_prefix)
    subprocess.run([
        "xcrun", "clang", ROOT / "app/launcher.m", "-framework", "Foundation",
        "-I", sysconfig.get_path("include"), "-L", sysconfig.get_config_var("LIBDIR"),
        "-lpython" + sysconfig.get_python_version(), "-o", executable,
    ], check=True, timeout=30)
    (resources / "app/menu_app.py").write_text(textwrap.dedent(f"""
        import json, sys
        sys.path[:0] = {[str(ROOT), *site.getsitepackages()]!r}
        from Foundation import NSBundle
        from app.i18n import LANGUAGE
        title = NSBundle.mainBundle().localizedStringForKey_value_table_(
            "Images and Folders", "missing", "InfoPlist")
        print(json.dumps([LANGUAGE, title, sys.argv[-1]]))
    """))
    for languages, expected in (("(fr,de,en)", "en"), ("(de-CH,en)", "de"), ("(en-GB,de)", "en")):
        result = subprocess.run([executable, "-AppleLanguages", languages, "extra"],
                                env=dict(os.environ, HOME=str(tmp_path)), text=True,
                                capture_output=True, timeout=10)
        assert result.returncode == 0, result.stderr
        title = "Bilder und Ordner" if expected == "de" else "Images and Folders"
        assert json.loads(result.stdout) == [expected, title, "extra"]


@pytest.mark.parametrize("language,usage,heading,help_text,error", [
    ("de", "Aufruf:", "Positionsargumente:", "Diese Hilfe anzeigen", "ungültige Ganzzahl"),
    ("en", "usage:", "positional arguments:", "show this help message", "invalid int value"),
])
def test_cli_parser_language(tmp_path, monkeypatch, language, usage, heading, help_text, error):
    monkeypatch.setenv("LC_ALL", "C")
    cli = str(ROOT / "jpegdrop.py")
    help_result = run_python(tmp_path, language, cli, "--help")
    assert help_result.returncode == 0
    assert help_result.stdout.startswith(usage)
    assert heading in help_result.stdout and help_text in help_result.stdout
    invalid = run_python(tmp_path, language, cli, "--max-edge", "abc")
    assert invalid.returncode == 2 and invalid.stderr.startswith(usage)
    assert "--max-edge" in invalid.stderr and error in invalid.stderr and "'abc'" in invalid.stderr


@pytest.mark.parametrize("arguments,diagnostic", [
    (["--codec", "other"], "ungültige Auswahl"),
    (["--codec", "jpg"], "ungültige Auswahl"),
    (["--max-edge"], "ein Wert fehlt"),
    (["--unknown"], "Unbekannte Argumente"),
    (["--recursive", "--no-recursive"], "nicht mit Argument --recursive kombinierbar"),
])
def test_parser_errors_do_not_change_other_parsers(arguments, diagnostic, capsys):
    import argparse
    import jpegdrop
    before = argparse.ArgumentParser(prog="other").format_help()
    parser = jpegdrop.build_parser()
    if arguments == ["--codec", "jpg"]:
        parser.suggest_on_error = True
    with pytest.raises(SystemExit) as error:
        parser.parse_args(arguments)
    assert error.value.code == 2
    message = capsys.readouterr().err
    assert diagnostic in message
    if arguments == ["--codec", "jpg"]:
        assert "war 'jpeg' gemeint?" in message
    assert argparse.ArgumentParser(prog="other").format_help() == before


def test_parser_tracks_language_when_built_again(monkeypatch):
    import jpegdrop
    from app import i18n
    for language, heading in (("de", "Aufruf:"), ("en", "usage:")):
        monkeypatch.setattr(i18n, "LANGUAGE", language)
        assert jpegdrop.build_parser().format_help().startswith(heading)


def test_cli_uses_english_labels_and_accepts_both_sets_of_names(tmp_path):
    source = tmp_path / "Bild {0}.png"
    Image.new("RGBA", (16, 16), (90, 30, 20, 128)).save(source)
    cli = str(ROOT / "jpegdrop.py")
    presets = run_python(tmp_path, "en", cli, "--list-presets")
    assert "Available codecs and presets" in presets.stdout
    assert "lossless" in presets.stdout and "verlustfrei" not in presets.stdout
    for language, preset in (("en", "hoch"), ("de", "high")):
        result = run_python(tmp_path, language, cli, "--codec", "jpeg", "--preset", preset, "--json", source)
        assert result.returncode == 0, result.stderr
        row, = json.loads(result.stdout)
        assert row["preset"] == "hoch" and row["quality"] == 85
        assert row["warnings"][0]["message"].startswith("Transparency" if language == "en" else "Transparenz")
    result = run_python(tmp_path, "en", cli, "--codec", "png", "--preset", "high", source)
    assert result.returncode == 2
    assert "Unknown preset 'high'" in result.stderr and "hoch" not in result.stderr
    result = run_python(tmp_path, "en", cli, "--quality", "101", source)
    assert result.returncode == 2 and "--quality must be between 0 and 100" in result.stderr


def test_starter_profile_names_survive_language_switch_and_name_collisions(tmp_path, monkeypatch):
    from app import i18n
    from app.profiles import ProfileStore
    store = ProfileStore(tmp_path / "profiles.json")
    store.create("Privat", {})
    original = store.path.read_bytes()
    monkeypatch.setattr(i18n, "LANGUAGE", "en")
    translated = store.by_name("Website Photos")
    assert translated.display_name == "Website Photos"
    assert translated == store.by_name("Website-Fotos")
    assert store.path.read_bytes() == original
    with pytest.raises(ValueError, match="already exists"):
        store.create("Website Photos", {})
    with pytest.raises(ValueError, match="already exists"):
        store.update(store.by_name("Privat").id, name="Website Photos")
    # Vorhandene Bibliotheken können beide Namen enthalten.
    monkeypatch.setattr(i18n, "LANGUAGE", "de")
    custom = store.create("Website Photos", {})
    monkeypatch.setattr(i18n, "LANGUAGE", "en")
    assert store.by_name("Website Photos") == custom
    assert store.by_name("Website-Fotos").display_name == "Website-Fotos"
    assert store.by_name("Privat").display_name == "Privat"


def test_profile_cli_alias_survives_catalog_edit(tmp_path, monkeypatch):
    from app import i18n
    from app.profiles import ProfileStore
    monkeypatch.setitem(ENGLISH, "Website-Fotos", "Photos for the Web")
    monkeypatch.setattr(i18n, "LANGUAGE", "en")
    store = ProfileStore(tmp_path / "profiles.json")
    starter = store.by_name("Website Photos")
    assert starter.display_name == "Photos for the Web"
    assert store.by_name(starter.display_name) == starter
    custom = store.create("Website Photos", {})
    assert store.by_name("Website Photos") == custom
    assert store.by_name(starter.display_name) == starter


def test_workers_keep_startup_language_if_environment_changes(tmp_path):
    source = tmp_path / "source.png"
    Image.new("RGBA", (16, 16), (90, 30, 20, 128)).save(source)
    result = run_python(tmp_path, "en", "-c", textwrap.dedent("""
        import os, sys, time
        sys.path.insert(0, ".")
        import jpegdrop
        from app.jobs import JobManager
        from app.preview import PreviewManager

        os.environ["JPEGDROP_LANGUAGE"] = "de"
        jobs = JobManager(sys.executable, jpegdrop.__file__)
        preview = PreviewManager(sys.executable, debounce=0)
        try:
            preview.request(sys.argv[1], jpegdrop.DEFAULT_SETTINGS)
            jobs.submit([sys.argv[1]], jpegdrop.DEFAULT_SETTINGS)
            assert jobs.wait_idle(8)
            deadline = time.monotonic() + 8
            while preview.has_active_jobs and time.monotonic() < deadline:
                time.sleep(.02)
            job = jobs.snapshot()[1][0]
            assert job.state == "completed", job.problem
            warning = job.results[0]["warnings"][0]
            assert warning["message"].startswith("Transparency")
            assert preview.snapshot()["result"]["warnings"][0] == warning
        finally:
            preview.shutdown()
            jobs.shutdown()
    """), source)
    assert result.returncode == 0, result.stderr
