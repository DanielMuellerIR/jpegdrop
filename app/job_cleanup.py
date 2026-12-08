"""Entfernt nur die Ausgabereste eines beendeten Konvertierungsprozesses."""

import json
from pathlib import Path
import sys


def main(job_id: str, plan: Path) -> int:
    if len(job_id) != 32 or any(char not in "0123456789abcdef" for char in job_id):
        return 2
    entries = json.loads(plan.read_bytes())
    parents = {Path(entry["output_directory"]) if entry["output_directory"] is not None
               else Path(entry["source"]).parent for entry in entries}
    failed = False
    # Andere CLI-Läufe können im selben Ordner eigene Arbeitsdateien haben.
    for parent in parents:
        try:
            for path in parent.iterdir():
                if path.name.startswith(f".jpegdrop-{job_id}-"):
                    try:
                        path.unlink(missing_ok=True)
                    except OSError:
                        failed = True
        except FileNotFoundError:
            pass  # Der Auftrag konnte vor dem Anlegen des Zielordners enden.
        except OSError:
            failed = True
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1], Path(sys.argv[2])))
