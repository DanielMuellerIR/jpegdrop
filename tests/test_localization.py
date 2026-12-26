"""Sprache beim Prozessstart, übersetzte Cocoa-Controls und stabile Dateiformate."""

import ast
import json
import os
from pathlib import Path
import string
import subprocess
import sys
import textwrap

from PIL import Image
import pytest

from app.english import ENGLISH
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
    assert ENGLISH.keys() == messages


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
