"""JPEG-Koeffizienten für JPEG XL ohne private Metadatensegmente übernehmen."""
import re

from app.i18n import tr


# Standard-JFIF ohne Auflösung oder Vorschaubild, wie bei Pillow-JPEGs.
_JFIF = b"\xff\xe0\x00\x10JFIF\0\x01\x01\0\0\x01\0\x01\0\0"
_SCAN_END = re.compile(rb"(?<!\xff)\xff+(?![\xff\x00\xd0-\xd7])")


_RESTART_FILL = re.compile(rb"(?<!\xff)\xff{2,}([\xd0-\xd7])")


def clean_jpeg(data: bytes) -> bytes:
    """APP- und Kommentarsegmente auch zwischen progressiven Scans entfernen."""
    error = ValueError(tr("Für die JPEG-Rekonstruktion ist ein vollständiges JPEG erforderlich."))
    if not data.startswith(b"\xff\xd8"):
        raise error
    result = bytearray(data[:2])
    pos = 2
    while pos < len(data):
        if data[pos] != 255:
            raise error
        while pos < len(data) and data[pos] == 255:
            pos += 1
        if pos == len(data):
            raise error
        marker = data[pos]
        start = pos - 1
        if marker == 0xd9:
            result.extend(b"\xff\xd9")
            return bytes(result)
        size = int.from_bytes(data[pos + 1:pos + 3], "big")
        pos += 1 + size
        if size < 2 or pos > len(data):
            raise error
        segment = data[start:pos]
        if marker == 0xe0 and segment[4:9] == b"JFIF\0":
            result.extend(_JFIF)
        elif marker == 0xee:
            # Adobe APP14 kann die Farbauslegung ändern.
            raise ValueError(tr("Für Adobe-JPEGs bitte das Preset „Verlustfrei“ wählen."))
        elif marker != 0xfe and not 0xe0 <= marker <= 0xef:
            result.extend(segment)
        if marker == 0xda:
            end = _SCAN_END.search(data, pos)
            if not end:
                raise error
            # libjxl akzeptiert den Restart-Marker ohne die optionalen Füllbytes.
            result.extend(_RESTART_FILL.sub(b"\xff" + rb"\1", data[pos:end.start()]))
            pos = end.start()
    raise error
