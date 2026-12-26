"""Sprachwahl beim Start für Oberfläche, Kommandozeile und Hintergrundprozesse."""

import os
import re
import subprocess
import sys

from app.english import ENGLISH


def language_for(identifier: str) -> str:
    """Nur die erste Sprache zählt, unabhängig von Land und weiteren Sprachen."""
    return "de" if re.split(r"[-_.@]", identifier.lower(), maxsplit=1)[0] == "de" else "en"


def _startup_language() -> str:
    # Der native Launcher und die App übergeben ihre Wahl auch an Python -I.
    inherited = os.environ.get("JPEGDROP_LANGUAGE")
    if inherited in ("de", "en"):
        return inherited
    if sys.platform == "darwin":
        try:
            from Foundation import NSLocale
        except ImportError:
            # Die reine CLI setzt PyObjC nicht voraus. LANG beschreibt im
            # Terminal oft nur die Region und kann von der Sprache abweichen.
            try:
                raw = subprocess.check_output(
                    ["/usr/bin/defaults", "read", "-g", "AppleLanguages"],
                    stderr=subprocess.DEVNULL, text=True, timeout=2)
            except (OSError, subprocess.SubprocessError):
                return "en"
            first = re.search(r'[a-zA-Z][a-zA-Z0-9_-]*', raw)
            return language_for(first.group()) if first else "en"
        languages = NSLocale.preferredLanguages()
        return language_for(languages[0]) if languages else "en"
    return language_for(os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES")
                        or os.environ.get("LANG", ""))


LANGUAGE = _startup_language()


def tr(message: str, *args: object) -> str:
    """Nur feste Texte übersetzen, danach Dateinamen und andere Werte einsetzen."""
    template = ENGLISH[message] if LANGUAGE == "en" else message
    return template.format(*args) if args else template
