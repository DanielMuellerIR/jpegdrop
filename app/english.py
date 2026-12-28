"""Englische Übersetzungen. Platzhalter werden erst nach der Sprachwahl ersetzt."""

# argparse fragt seine englischen gettext-Vorlagen ab und setzt die Werte
# anschließend selbst mit %-Formatierung ein.
ARGPARSE = {
    "Aufruf: ": "usage: ",
    "Positionsargumente": "positional arguments",
    "Optionen": "options",
    "Diese Hilfe anzeigen und beenden": "show this help message and exit",
    "Versionsnummer anzeigen und beenden": "show program's version number and exit",
    "%(prog)s: Fehler: %(message)s\n": "%(prog)s: error: %(message)s\n",
    "Argument %(argument_name)s: %(message)s": "argument %(argument_name)s: %(message)s",
    "Unbekannte Argumente: %s": "unrecognized arguments: %s",
    "nicht mit Argument %s kombinierbar": "not allowed with argument %s",
    "Mehrdeutige Option %(option)s, möglich sind %(matches)s":
        "ambiguous option: %(option)s could match %(matches)s",
    "unerwarteter Wert %r": "ignored explicit argument %r",
    "ein Wert fehlt": "expected one argument",
    "ungültiger Wert für %(type)s: %(value)r": "invalid %(type)s value: %(value)r",
    "ungültige Auswahl: %(value)r (möglich sind %(choices)s)":
        "invalid choice: %(value)r (choose from %(choices)s)",
    "ungültige Auswahl: %(value)r, war %(closest)r gemeint? (möglich sind %(choices)s)":
        "invalid choice: %(value)r, maybe you meant %(closest)r? (choose from %(choices)s)",
}

ENGLISH = {
    **ARGPARSE,
    "Maximal (q95)": "Maximum (q95)",
    "Höchste JPEG-Qualität; weiterhin verlustbehaftet, kein Archivoriginal.":
        "Highest JPEG quality. Compression is still lossy, so keep the original for archiving.",
    "Hoch (q85)": "High (q85)",
    "Sehr gute Qualität, normale Dateigröße.": "Very good quality at a moderate file size.",
    "Mittel (q70)": "Medium (q70)",
    "Guter Allround-Sweet-Spot.": "A good balance for everyday use.",
    "Klein (q55)": "Small (q55)",
    "Spürbar kleiner, fürs Web / Messenger.": "Smaller files for the web and messaging.",
    "Sehr klein (q30)": "Very small (q30)",
    "Aggressiv komprimiert, sichtbarer Verlust.": "Heavy compression with visible quality loss.",
    "Superklein (q15)": "Smallest (q15)",
    "Minimalkonvert — fast nur noch Farbflächen.": "Maximum compression. Very little detail remains.",
    "Auto (adaptive Kurve)": "Auto (adaptive quality)",
    "Klassisch: kleine Bilder hochwertig, große Bilder aggressiver komprimiert (v1.0-Verhalten).":
        "Classic behavior from version 1.0. Keeps small images at high quality and compresses larger ones more heavily.",
    "Verlustfreie PNG-Kodierung": "Lossless PNG",
    "Keine zusätzlichen Kodierverluste nach Farb-, Transparenz- und Größenoptionen.":
        "No further quality loss after color, transparency and size adjustments.",
    "Klein (256 Farben)": "Small (256 colors)",
    "Paletten-PNG mit 256 Farben; Farb- und Alphastufen können reduziert werden. Für Fotos sichtbarer Verlust, für UI-Grafiken/Illustrationen oft kaum sichtbar — und deutlich kleiner.":
        "A 256-color palette can reduce color and transparency levels. Photos lose visible detail. Interface graphics and illustrations often look similar at a much smaller file size.",
    "Auto (= PNG verlustfrei kodiert)": "Auto (lossless PNG)",
    "Identisch mit verlustfreier PNG-Kodierung nach der Bildvorbereitung.":
        "Same as lossless PNG after image preparation.",
    "Unbekanntes PNG-Preset: {0}": "Unknown PNG preset: {0}",
    "Maximal (q90)": "Maximum (q90)",
    "Höchste Qualität.": "Highest quality.",
    "Hoch (q70)": "High (q70)",
    "Sehr gute Qualität, kleiner als JPEG.": "Very good quality with smaller files than JPEG.",
    "Mittel (q55)": "Medium (q55)",
    "Klein (q40)": "Small (q40)",
    "Web-/Messenger-tauglich.": "Suitable for the web and messaging.",
    "Sehr klein (q25)": "Very small (q25)",
    "Aggressiv klein.": "Heavy compression for very small files.",
    "Minimalkonvert.": "Maximum compression.",
    "Wie bei JPEG: große Bilder aggressiver komprimieren.":
        "Compresses larger images more heavily, as with JPEG.",
    "Verlustfreies WebP": "Lossless WebP",
    "Keine Kodierverluste nach der gewählten Bildvorbereitung; auch transparente Pixel bleiben erhalten.":
        "No further quality loss after image preparation. Transparent pixels are preserved.",
    "Hoch (q75)": "High (q75)",
    "Sehr gute Qualität.": "Very good quality.",
    "Mittel (q60)": "Medium (q60)",
    "Guter Sweet-Spot.": "A good balance of size and quality.",
    "Klein (q45)": "Small (q45)",
    "Web/Messenger.": "For the web and messaging.",
    "Aggressiv.": "Heavy compression.",
    "Adaptive Qualitätskurve wie bei JPEG.": "Adaptive quality as with JPEG.",
    "Universell kompatibel. Verlustbehaftet. Kein Alpha.":
        "Widely compatible. Lossy compression without transparency.",
    "Verlustfreie Kodierung nach Bildvorbereitung; optional mit Transparenz.":
        "Lossless encoding after image preparation, with optional transparency.",
    "Modern, sehr effizient. HEIC-Ersatz. macOS Sonoma+ nativ lesbar.":
        "An efficient alternative to HEIC. Supported natively in macOS Sonoma and later.",
    "AVIF (10 Bit)": "AVIF (10-bit)",
    "10 Bit pro Kanal für feinere Tonabstufungen.": "10 bits per channel for smoother gradients.",
    "HEIC mit dem macOS-Encoder von ImageIO.": "HEIC using the macOS ImageIO encoder.",
    "Adaptive Qualität.": "Adaptive quality.",
    "Verlustbehaftete HEIC-Kodierung.": "Lossy HEIC encoding.",
    "Verlustfrei oder mit geringer Abweichung.": "Lossless or near-lossless encoding.",
    "Hohe Qualität (d 1,0)": "High quality (d 1.0)",
    "Verlustbehaftete Kodierung mit Distanz 1,0.": "Lossy encoding at distance 1.0.",
    "Verlustfrei (d 0)": "Lossless (d 0)",
    "Bewahrt die vorbereiteten Pixel.": "Preserves the prepared pixels.",
    "JPEG rekonstruierbar": "Reconstructable JPEG",
    "Übernimmt JPEG-Daten ohne private Metadaten oder Skalierung.":
        "Retains JPEG data without private metadata or resizing.",
    "Effizient, breit unterstützt. Verlustbehaftet oder verlustfrei, optional mit Transparenz.":
        "Efficient and widely supported. Lossy or lossless, with optional transparency.",
    "Unbekannter Codec '{0}'. Verfügbar: {1}": "Unknown codec '{0}'. Available codecs: {1}",
    "Unbekanntes Preset '{0}' für Codec '{1}'. Verfügbar: {2}":
        "Unknown preset '{0}' for codec '{1}'. Available presets: {2}",
    "Verfügbare Codecs und Presets:": "Available codecs and presets:",
    "Keine exklusive Umbenennung verfügbar": "Exclusive rename is unavailable",
    "Der Zielordner unterstützt keine atomare Veröffentlichung ohne Überschreiben":
        "The destination folder does not support atomic publication without overwriting existing files",
    "Die maximale Bildkante muss eine ganze Zahl ab 0 sein.":
        "The maximum edge length must be a nonnegative integer.",
    "Finder-Tags erhalten muss ein Wahrheitswert sein.": "Preserve Finder tags must be a Boolean value.",
    "Transparenz erhalten muss ein Wahrheitswert sein.":
        "Preserve transparency must be a Boolean value.",
    "Die Hintergrundfarbe muss als #RRGGBB angegeben werden.": "Enter the background color as #RRGGBB.",
    "Die Zielgröße muss eine ganze Bytezahl ab 0 sein.":
        "Target size must be a nonnegative whole number of bytes.",
    "Zusätzliche Verkleinerung muss ein Wahrheitswert sein.":
        "Additional resizing must be a Boolean value.",
    "Die Mindestkante muss eine positive ganze Pixelzahl sein.":
        "The minimum edge length must be a positive whole number of pixels.",
    "Zielgröße als Zahl mit B, KB, MB, KiB oder MiB angeben; 0 deaktiviert das Limit.":
        "Enter a target size in B, KB, MB, KiB or MiB. Use 0 to disable the limit.",
    "Ungültige Zielgröße.": "Invalid target size.",
    "Eine aktive Zielgröße muss mindestens ein Byte betragen.":
        "A nonzero target size must be at least one byte.",
    "Transparenz wurde auf weißem Hintergrund entfernt.":
        "Transparency was flattened onto a white background.",
    "Transparenz wurde auf Hintergrund {0} entfernt.":
        "Transparency was flattened onto background color {0}.",
    "Das eingebettete Farbprofil ist unlesbar oder passt nicht zum Bild.":
        "The embedded color profile is unreadable or incompatible with the image.",
    "Core Image kann diese Quelle nicht lesen. Die Farbdaten werden mit 8 Bit pro Kanal übernommen.":
        "Core Image cannot read this source. The image will use 8 bits per channel.",
    "Ungültiger ICC-Datentyp": "Invalid ICC data type",
    "Das eingebettete Farbprofil ist unlesbar oder passt nicht zum Bild. Eine verlässliche Umrechnung nach sRGB ist nicht möglich.":
        "The embedded color profile is unreadable or incompatible with the image. Reliable conversion to sRGB is unavailable.",
    "Interner Fehler: Codec '{0}' hat keinen Save-Builder.":
        "Internal error: No encoder configured for codec '{0}'.",
    "Zielgröße {0} Byte nicht erreichbar. Kleinster geprüfter Kandidat: {1} Byte; keine Ausgabe erzeugt.":
        "Cannot meet the target size of {0} bytes. The smallest candidate was {1} bytes. No file was created.",
    "Die Quelldatei wurde beim Lesen verändert.": "The source file changed while it was being read.",
    "JPEG kann keine Transparenz erhalten. PNG, AVIF, HEIC, JPEG XL oder WebP wählen.":
        "JPEG cannot preserve transparency. Choose PNG, AVIF, HEIC, JPEG XL or WebP.",
    "Datei nicht gefunden": "File not found",
    "Diese Kodierung unterstützt Quelldateien bis 256 MiB.":
        "This encoder supports source files up to 256 MiB.",
    "{0} enthält {1} Bilder/Seiten. Animationen und Mehrbilddateien werden nicht in ein Einzelbild umgewandelt.":
        "{0} contains {1} frames or pages. Animations and multi-image files cannot be converted to a single image.",
    "Unter macOS 12 wird die AVIF-Quelle mit 8 Bit pro Kanal gelesen.":
        "On macOS 12, AVIF sources are read at 8 bits per channel.",
    "Die JPEG-Rekonstruktion benötigt ein JPEG ohne Drehung, Farbprofil oder Verkleinerung. Für vorbereitete Pixel bitte „Verlustfrei“ wählen.":
        "JPEG reconstruction requires a JPEG without rotation, a color profile or resizing. Choose “Lossless” for prepared pixels.",
    "Zwischendatei konnte nicht entfernt werden: {0}": "Could not remove temporary file: {0}",
    "d 1,0": "d 1.0",
    "{0} Farben": "{0} colors",
    "verlustfrei kodiert": "losslessly encoded",
    "  – {0}: Abgebrochen, keine Ausgabe erzeugt": "  – {0}: Canceled. No file was created.",
    " · Limit {0} B eingehalten": " · Within the {0} B limit",
    " · Transparenz erhalten": " · Transparency preserved",
    " · {0} abgebrochen": " · {0} canceled",
    " · {0} übersprungen": " · {0} skipped",
    "Erzeugt neben jedem Bild ein platzsparendes, metadatenfreies JPG/PNG/AVIF/HEIC/JXL/WebP.":
        "Create a compact, metadata-free JPG, PNG, AVIF, HEIC, JXL or WebP copy beside each image.",
    "Bilddateien (HEIC/PNG/JPG/TIFF/WEBP/AVIF ...)":
        "Image files (HEIC, PNG, JPG, TIFF, WebP, AVIF, etc.)",
    "JSON-Eingabeplan mit absoluten source/output_directory-Pfaden; ersetzt Positionsargumente.":
        "JSON input plan with absolute source and output_directory paths. Replaces positional arguments.",
    "Benanntes Profil als Basis; explizite Bild-/Ablageflags haben Vorrang.":
        "Use a named profile. Explicit image and output options take precedence.",
    "Profilnamen auflisten (mit --json einschließlich Optionen).":
        "List profile names. Include options with --json.",
    "Finder-Schnellaktion für die notarisiert installierte App einrichten.":
        "Install the Finder Quick Action for the installed, notarized app.",
    "Unveränderte eigene Finder-Schnellaktion entfernen.":
        "Remove the Finder Quick Action if it belongs to JPEGdrop and is unchanged.",
    "Unterordner in Ordner-Eingaben einbeziehen.": "Include subfolders when processing folders.",
    "Zielordner; bei Ordner-Eingaben Quellstruktur unter dem Wurzelnamen erhalten.":
        "Destination folder. Preserve each input folder's structure under its original name.",
    "Ausgabe-Unterordner unter der jeweiligen Quelle.": "Output subfolder inside each source folder.",
    "Neben der Quelle ablegen, auch bei anders gespeicherter Zielablage.":
        "Save beside the source, overriding the saved destination.",
    "PIXEL": "PIXELS",
    "Pfade": "paths",
    "ungültige Ganzzahl: {0!r}": "invalid int value: {0!r}",
    "Längere Kante begrenzen, niemals vergrößern; 0 = Originalgröße.":
        "Limit the longer edge without enlarging images. Use 0 for original size.",
    "Finder-Tags auf die Ausgabedatei übertragen.": "Copy Finder tags to the output file.",
    "Transparenz für PNG, AVIF, HEIC, JPEG XL oder WebP erhalten.":
        "Preserve transparency in PNG, AVIF, HEIC, JPEG XL or WebP.",
    "Transparenz auf die Hintergrundfarbe legen.": "Flatten transparency onto the background color.",
    "Opake sRGB-Hintergrundfarbe beim Entfernen von Transparenz.":
        "Opaque sRGB background color for flattening transparency.",
    "Dateigrößengrenze, z.B. 500KB oder 1MiB; KB/MB dezimal, KiB/MiB binär, 0 = aus.":
        "File size limit, e.g. 500KB or 1MiB. KB and MB are decimal, KiB and MiB are binary. Use 0 to disable.",
    "Für das Größenlimit zusätzlich bis zur Mindestkante verkleinern.":
        "Allow further resizing down to the minimum edge length to meet the size limit.",
    "Mindestkante der optionalen zusätzlichen Verkleinerung.":
        "Minimum edge length for additional resizing.",
    "Ziel-Codec (Default: aus Settings, sonst 'jpeg').":
        "Output codec (defaults to the saved setting or 'jpeg').",
    "Preset-Name innerhalb des Codecs (Default: aus Settings, sonst 'hoch'). Mit --list-presets ansehen.":
        "Preset name for the codec (defaults to the saved setting or 'high'). See --list-presets.",
    "(Legacy) Feste JPEG-Qualität. Wenn gesetzt, wird Codec auf 'jpeg' und Preset auf 'auto' gezwungen. Besser: --codec jpeg --preset auto.":
        "(Legacy) Fixed JPEG quality. Forces the 'jpeg' codec and 'auto' preset. For adaptive quality use --codec jpeg --preset auto.",
    "Namens-Suffix bei gleichem Codec (Standard: \"{0}\").":
        "Filename suffix when the codec stays the same (default: \"{0}\").",
    "Nur die Zusammenfassungszeile ausgeben (für die Dock-Notification).":
        "Print only the summary line for the Dock notification.",
    "Maschinenlesbarer JSON-Output (für Skripte/Agenten).":
        "Print machine-readable JSON for scripts and agents.",
    "Fortschritt als JSON-Zeilen einschließlich Veröffentlichung und Ergebnis.":
        "Report progress as JSON lines, including file publication and results.",
    "Alle Codecs und ihre Presets auflisten, dann beenden.": "List all codecs and presets, then exit.",
    "Pfad zur Settings-Datei ausgeben, dann beenden.": "Print the settings file path, then exit.",
    "--events ist nicht mit --json oder --brief kombinierbar.":
        "--events cannot be combined with --json or --brief.",
    "Finder-Einrichtung ist nicht mit Konvertierung oder Profilwahl kombinierbar.":
        "Finder setup cannot be combined with conversion or profile selection.",
    "Keine Bilddateien angegeben. Tipp: --list-presets zeigt die Optionen.":
        "No image files specified. Use --list-presets to see the available options.",
    "--quality erzwingt JPEG — nicht mit --codec kombinierbar.":
        "--quality requires JPEG and cannot be combined with another codec.",
    "--quality und --preset schließen sich aus (feste Qualität ODER Preset).":
        "Choose either --quality or --preset.",
    "--quality muss zwischen 0 und 100 liegen.": "--quality must be between 0 and 100.",
    "--input-plan ersetzt Dateiliste, Rekursion und Zielablage.":
        "--input-plan replaces the file list, recursion and output options.",
    "Der Eingabeplan überschreitet 32 MiB.": "The input plan exceeds 32 MiB.",
    "Der Eingabeplan benötigt 1 bis {0} Dateien.": "The input plan must contain 1 to {0} files.",
    "Ungültige Quelldatei im Eingabeplan.": "Invalid source file in the input plan.",
    "Ungültiger Zielordner im Eingabeplan.": "Invalid destination folder in the input plan.",
    "--suffix ist zu lang: Suffix, Endung und Kollisionszähler müssen zusammen unter {0} Bytes bleiben.":
        "--suffix is too long. The suffix, extension and collision counter must total fewer than {0} bytes.",
    "Unpassende Schnittstellenversion der 10-Bit-AVIF-Bibliothek.":
        "Incompatible 10-bit AVIF library version.",
    "Die 10-Bit-AVIF-Bibliothek konnte nicht geladen werden: {0}":
        "Could not load the 10-bit AVIF library: {0}",
    "Ungültige Größe für 16-Bit-Farbpixel.": "Invalid dimensions for 16-bit color pixels.",
    "Das 16-Bit-Farbbild konnte nicht verkleinert werden.": "Could not resize the 16-bit color image.",
    "Core Image unterstützt diese Quelldatei nicht.": "Core Image does not support this source file.",
    "Core Image konnte die Farbdaten nicht in hoher Präzision lesen.":
        "Core Image could not read high-precision color data.",
    "Ungültige Qualität oder Geschwindigkeit für AVIF.": "Invalid AVIF quality or speed.",
    "Unbekannte AVIF-Farbunterabtastung: {0}": "Unknown AVIF chroma subsampling: {0}",
    "Nicht unterstützter Bildmodus für 10-Bit-AVIF: {0}": "Unsupported image mode for 10-bit AVIF: {0}",
    "AVIF-Kodierung fehlgeschlagen: {0}": "AVIF encoding failed: {0}",
    "Die AVIF-Kodierung hat keine Bilddaten geliefert.": "AVIF encoding returned no image data.",
    "Die Prüfung der installierten JPEGdrop-App hat zu lange gedauert.":
        "Verification of the installed JPEGdrop app timed out.",
    "Bitte zuerst eine gültig signierte und notarisierte JPEGdrop-App nach /Applications installieren.":
        "First install a properly signed and notarized copy of JPEGdrop in /Applications.",
    "Die vorhandene Schnellaktion ist fremd oder wurde geändert; sie bleibt erhalten.":
        "The existing Quick Action belongs to another app or has been modified. It will be kept.",
    "Die Finder-Schnellaktion wird gerade bearbeitet; bitte erneut versuchen.":
        "The Finder Quick Action is in use. Try again.",
    "Die bisherige Schnellaktion ist nur auf Deutsch verfügbar. "
    "Für beide Sprachen die Aktion entfernen und erneut einrichten.":
        "The existing Quick Action is in German only. Remove and reinstall it to enable both languages.",
    "Die JPEGdrop-Schnellaktion ist bereits eingerichtet.":
        "The JPEGdrop Quick Action is already installed.",
    "Finder-Schnellaktion eingerichtet. Falls nötig unter Systemeinstellungen → Allgemein → Anmeldeobjekte & Erweiterungen → Finder aktivieren.":
        "Finder Quick Action installed. If needed, enable it in System Settings → General → Login Items & Extensions → Finder.",
    "Die JPEGdrop-Schnellaktion ist nicht eingerichtet.": "The JPEGdrop Quick Action is not installed.",
    "Die Schnellaktion wurde inzwischen geändert; sie bleibt erhalten.":
        "The Quick Action changed during removal. It will be kept.",
    "JPEGdrop-Schnellaktion entfernt.": "JPEGdrop Quick Action removed.",
    "Finder-Tags sind nur unter macOS verfügbar.": "Finder tags are only available on macOS.",
    "Finder-Tags konnten nicht übertragen werden: {0}": "Could not copy Finder tags: {0}",
    "Der HEIC-Encoder ist nur unter macOS verfügbar.": "The HEIC encoder is only available on macOS.",
    "Der HEIC-Encoder von macOS ist nicht verfügbar.": "The macOS HEIC encoder is unavailable.",
    "Für HEIC ist ein RGB- oder RGBA-Bild erforderlich.": "HEIC requires an RGB or RGBA image.",
    "Die HEIC-Qualität muss eine ganze Zahl zwischen 0 und 100 sein.":
        "HEIC quality must be an integer between 0 and 100.",
    "Ein leeres Bild kann nicht als HEIC gespeichert werden.": "Cannot save an empty image as HEIC.",
    "Der HEIC-Encoder konnte das Bild nicht vorbereiten.":
        "The HEIC encoder could not prepare the image.",
    "Der HEIC-Encoder konnte das Bild ({0} × {1}) nicht speichern.":
        "The HEIC encoder could not save the image ({0} × {1}).",
    "Die HEIC-Vorschau konnte nicht gelesen werden.": "Could not read the HEIC preview.",
    "Unterordner einbeziehen muss ein Wahrheitswert sein.":
        "Include subfolders must be a Boolean value.",
    "Unbekannte Zielablage.": "Unknown output location.",
    "Ungültiger Zielordner.": "Invalid destination folder.",
    "Der Zielordner muss ein absoluter Pfad sein.": "The destination folder must be an absolute path.",
    "Bitte einen Zielordner wählen.": "Choose a destination folder.",
    "Der Ausgabe-Unterordner muss ein einzelner Verzeichnisname sein.":
        "Enter a single folder name for the output subfolder.",
    "Zu viele Inventurfehler; vor der Konvertierung abgebrochen.":
        "Too many errors while scanning. Conversion canceled.",
    "Die Inventur überschreitet {0} Einträge; keine Bilder wurden konvertiert.":
        "The scan exceeded {0} entries. No images were converted.",
    "Bilder": "Images",
    "Doppelte Eingabe übersprungen.": "Skipped duplicate input.",
    "Die Inventur überschreitet {0} Bilder; keine Bilder wurden konvertiert.":
        "The scan exceeded {0} images. No images were converted.",
    "Symbolische Verknüpfung übersprungen.": "Skipped symbolic link.",
    "Keine reguläre Bilddatei.": "Not a regular image file.",
    "App-Pakete und verwaltete Fotomediatheken werden übersprungen.":
        "App bundles and managed photo libraries are skipped.",
    "Verzeichnis wurde während der Inventur ersetzt.": "The folder was replaced during the scan.",
    "Doppelten Ordner übersprungen.": "Skipped duplicate folder.",
    "Gewählter Ausgabebereich wird nicht erneut eingelesen.":
        "Skipped the selected output location to avoid reprocessing files.",
    "Unterordner nicht einbezogen.": "Subfolders excluded.",
    "Kein unterstütztes Bildformat.": "Unsupported image format.",
    "Ordner konnte nicht vollständig eingelesen werden: {0}":
        "Could not finish scanning the folder: {0}",
    "Weitere {0} Einträge übersprungen.": "Additional entries skipped: {0}.",
    "Wartend": "Queued",
    "Wird eingelesen …": "Scanning…",
    "Läuft": "Running",
    "Wird abgebrochen …": "Canceling…",
    "Abgeschlossen": "Completed",
    "Teilweise fehlgeschlagen": "Partially failed",
    "Fehlgeschlagen": "Failed",
    "Abgebrochen": "Canceled",
    "Der Auftrag enthält keine Dateien.": "The job contains no files.",
    "JPEG kann keine Transparenz erhalten.": "JPEG cannot preserve transparency.",
    "JPEGdrop wird beendet und nimmt keine Aufträge mehr an.":
        "JPEGdrop is quitting and cannot accept new jobs.",
    "JPEGdrop bereitet ein Update vor. Bitte den Drop nach dem Neustart wiederholen.":
        "JPEGdrop is preparing an update. Drop the files again after it restarts.",
    "Die Warteschlange ist voll ({0} aktive Aufträge).": "The queue is full ({0} active jobs).",
    "Ausgabe unbestätigt. Vor dem Wiederholen den Zielordner prüfen.":
        "Output unconfirmed. Check the destination folder before trying again.",
    "Konvertierungsprozess ohne vollständiges Ergebnis beendet.":
        "The conversion process ended without a complete result.",
    "Datei wurde erzeugt. Die Bereinigung konnte nicht bestätigt werden.":
        "The file was created. Cleanup could not be confirmed.",
    "Ungültiges CLI-Ereignis": "Invalid CLI event",
    "Unstimmige CLI-Veröffentlichung": "Inconsistent CLI publication",
    "Unstimmiger CLI-Veröffentlichungsversuch": "Inconsistent CLI publication attempt",
    "Unstimmiger CLI-Fortschritt": "Inconsistent CLI progress",
    "Unstimmiger Optimierungsfortschritt": "Inconsistent optimization progress",
    "Größensuche: {0} / {1}": "Size search: {0} / {1}",
    "Unvollständiges CLI-Ergebnis": "Incomplete CLI result",
    "Unstimmiges CLI-Veröffentlichungsergebnis": "Inconsistent CLI publication result",
    "Unbekanntes CLI-Ereignis": "Unknown CLI event",
    "Zeitlimit der Ausgabe überschritten.": "Writing the output timed out.",
    "Zeitlimit der Konvertierung überschritten.": "Conversion timed out.",
    "CLI-Ereignis überschreitet die Größenbegrenzung": "CLI event exceeds the size limit",
    "Konvertierungsprozess beendet (Exit {0}).": "Conversion process exited with code {0}.",
    "Temporäre Auftragsdateien konnten nicht vollständig entfernt werden.":
        "Could not remove all temporary job files.",
    "Erzeugt": "Created",
    "Mit Warnung": "Warning",
    "Fehler": "Error",
    "Ausgabe unbestätigt": "Unconfirmed",
    "Übersprungen": "Skipped",
    "Unbekannt": "Unknown",
    "Nicht fertig verarbeitet; keine neue Ausgabe.":
        "Processing stopped before completion. No new file was created.",
    "JPEGdrop Aufträge": "JPEGdrop Jobs",
    "Noch keine Aufträge. Bilder auf das Dock-Icon ziehen.":
        "No jobs yet. Drop images onto the Dock icon.",
    "Auftrag": "Job",
    "Keine Auswahl": "No selection",
    "Quelldatei": "Source file",
    "Ergebnis": "Result",
    "Ausgabe / Grund": "Output / Reason",
    "Auftrag abbrechen": "Cancel Job",
    "Erzeugte Dateien im Finder": "Show Outputs in Finder",
    "Aktiv: {0} · Wartend: {1} · In dieser Sitzung: {2}":
        "Active jobs: {0} · Queued: {1} · This session: {2}",
    "Ordner und Dateien werden eingelesen …": "Scanning folders and files…",
    "{0} · Bilder verarbeitet: {1} / {2}": "{0} · Images processed: {1} / {2}",
    "Ein Ergebnis auswählen, um vollständige Pfade und Meldungen zu sehen.":
        "Select a result to see full paths and messages.",
    "Quelle: {0}\n": "Source: {0}\n",
    "Ausgabe: {0}\n": "Output: {0}\n",
    "\nAuftrag: {0}": "\nJob: {0}",
    "Profil: {0}\n": "Profile: {0}\n",
    "Für die JPEG-Rekonstruktion ist ein vollständiges JPEG erforderlich.":
        "JPEG reconstruction requires a complete JPEG file.",
    "Für Adobe-JPEGs bitte das Preset „Verlustfrei“ wählen.":
        "Choose the “Lossless” preset for Adobe JPEGs.",
    "Die JPEG-XL-Bibliothek von JPEGdrop konnte nicht geladen werden.":
        "Could not load the JPEGdrop JPEG XL library.",
    "Für JPEG XL ist ein RGB- oder RGBA-Bild erforderlich.": "JPEG XL requires an RGB or RGBA image.",
    "JPEG XL benötigt den Abstand 0,0 oder 1,0.": "JPEG XL requires a distance of 0.0 or 1.0.",
    "Die Bildgröße ist für JPEG XL ungültig.": "Invalid image dimensions for JPEG XL.",
    "Das Bild konnte nicht als JPEG XL gespeichert werden.": "Could not save the image as JPEG XL.",
    "Dieses JPEG konnte nicht ohne Neukodierung in JPEG XL gespeichert werden.":
        "Could not save this JPEG as JPEG XL without re-encoding.",
    "Das JPEG-XL-Bild konnte nicht dekodiert werden.": "Could not decode the JPEG XL image.",
    "Aus diesem JPEG-XL-Bild konnte kein JPEG rekonstruiert werden.":
        "Could not reconstruct a JPEG from this JPEG XL image.",
    "fertig": "Done",
    "Die Suche lädt den Update-Feed. Installiert wird nach Ihrer Bestätigung, sobald alle aktiven Aufträge fertig sind.":
        "Checking for updates downloads the update feed. Once you confirm, installation will wait for all active jobs to finish.",
    "Updates sind nicht verfügbar.": "Updates are unavailable.",
    "JPEGdrop Einstellungen": "JPEGdrop Settings",
    "Profil": "Profile",
    "Verwalten…": "Manage…",
    "Ziel-Codec:": "Output codec:",
    "Ziel-Codec": "Output codec",
    "Qualitäts-Preset:": "Quality preset:",
    "Qualitäts-Preset": "Quality preset",
    "Diese Einstellungen werden gespeichert und gelten ab dem nächsten Bild-Drop. Codec + Preset bestimmen das Ausgabeformat und die Komprimierung der Kopien.":
        "Saved settings apply to the next drop. The codec and preset control the format and compression of the copies.",
    "Maximale Bildkante": "Maximum edge length",
    "Pixel · 0 = Originalgröße": "pixels · 0 = original size",
    "Transparenz erhalten": "Preserve transparency",
    "Hintergrundfarbe": "Background color",
    "Zielgröße in KB": "Target size in KB",
    "KB · 1000 Byte · 0 = aus": "KB · 1,000 bytes · 0 = off",
    "Mindestkante für Zielgröße": "Minimum edge for target size",
    "Pixel · nur bei Größenlimit": "pixels · with size limit only",
    "Für Zielgröße weiter verkleinern": "Resize further to meet target size",
    "Längere Kante:": "Longer edge:",
    "Zielgröße:": "Target size:",
    "Unterordner einbeziehen": "Include subfolders",
    "Finder-Tags erhalten": "Preserve Finder tags",
    "Neben der Quelle": "Beside the source",
    "Ausgabe-Unterordner": "Output subfolder",
    "Gewählter Zielordner": "Selected destination folder",
    "Ausgabeablage": "Output location",
    "Kein Ordner gewählt": "No folder selected",
    "Ordner wählen…": "Choose Folder…",
    "Ordner werden vor der Konvertierung eingelesen. In einer anderen Ablage bleibt ihre Unterstruktur erhalten; vorhandene Dateien bleiben unverändert.":
        "JPEGdrop scans folders before conversion. Saving elsewhere preserves the folder structure. Existing files stay unchanged.",
    "Automatisch nach Updates suchen": "Automatically check for updates",
    "Abbrechen": "Cancel",
    "Speichern": "Save",
    "Auswählen": "Choose",
    "JPEG entfernt Transparenz mit der gewählten Hintergrundfarbe. Bilder werden niemals vergrößert.":
        "JPEG replaces transparency with the selected background color. Images are never enlarged.",
    "Transparenz optional erhalten; sonst wird die Hintergrundfarbe verwendet. Bilder werden niemals vergrößert.":
        "Preserve transparency or use the background color. Images are never enlarged.",
    " JPEG XL behält die gewählte Kodierung. Rekonstruierbare JPEGs werden nicht skaliert.":
        " JPEG XL keeps the selected encoding. Reconstructable JPEGs cannot be resized.",
    " Größenlimits senken die Qualität bis q15. Verlustfreie Presets bleiben verlustfrei.":
        " Size limits may reduce quality to q15. Lossless presets stay lossless.",
    "Bitte Codec und Preset wählen.": "Choose a codec and preset.",
    "Profile nicht verfügbar": "Profiles unavailable",
    "Benutzerdefiniert": "Custom",
    "„{0}“": "“{0}”",
    "Profilwahl gilt nach Speichern. Abbrechen verwirft die Formularänderungen.":
        "Save to apply the selected profile. Cancel discards changes to the form.",
    "Das Profil wurde inzwischen geändert; bitte erneut wählen.":
        "The profile has changed. Select it again.",
    "Das Update wartet auf die aktiven Aufträge. Neue Drops sind bis zum Neustart gesperrt.":
        "The update is waiting for active jobs to finish. New drops are disabled until JPEGdrop restarts.",
    "Update wartet": "Update pending",
    "Einstellungen…": "Settings…",
    "Aufträge…": "Jobs…",
    "Nach Updates suchen…": "Check for Updates…",
    "Fenster schließen": "Close Window",
    "JPEGdrop beenden": "Quit JPEGdrop",
    "Bearbeiten": "Edit",
    "Ausschneiden": "Cut",
    "Kopieren": "Copy",
    "Einsetzen": "Paste",
    "Alles auswählen": "Select All",
    "Projekt und Hilfe…": "Project and Help…",
    "Datenschutz…": "Privacy…",
    "Impressum…": "Legal Notice…",
    "AppDelegate hat keine Methode '{0}' (oder '{1}_')": "AppDelegate has no method '{0}' (or '{1}_')",
    "Über JPEGdrop (v{0})": "About JPEGdrop (v{0})",
    "Beenden": "Quit",
    "Profil „{0}“": "Profile “{0}”",
    "Aktiv: {0} · {1} · {2}": "Active: {0} · {1} · {2}",
    "Profile verwalten…": "Manage Profiles…",
    "Finder-Schnellaktion einrichten…": "Install Finder Quick Action…",
    "Finder-Schnellaktion entfernen…": "Remove Finder Quick Action…",
    "Finder-Schnellaktion": "Finder Quick Action",
    "Profil konnte nicht angewandt werden": "Could Not Apply Profile",
    "Vergleichsvorschau…": "Compare Images…",
    "Vorschau nicht verfügbar": "Preview Unavailable",
    "JPEGdrop bereitet ein Update vor oder wird beendet.":
        "JPEGdrop is preparing an update or quitting.",
    "Aktive Aufträge: {0}": "Active jobs: {0}",
    "JPEGdrop · Auftrag {0}": "JPEGdrop · Job {0}",
    "abgebrochen": "Canceled",
    "Teilerfolg": "Partially completed",
    "Aktive Aufträge abbrechen und JPEGdrop beenden?": "Cancel active jobs and quit JPEGdrop?",
    "Laufende und wartende Aufträge werden abgebrochen. Bereits erzeugte Dateien bleiben erhalten.":
        "Running and queued jobs will be canceled. Files already created will be kept.",
    "Weiterarbeiten": "Keep Working",
    "Abbrechen und beenden": "Cancel Jobs and Quit",
    "Keine unterstützten Bilddateien im Drop.": "No supported images in this drop.",
    "Datei fehlt oder das Format wird vom Droplet nicht unterstützt.":
        "The file is missing or JPEGdrop does not support its format.",
    "JPEGdrop bereitet ein Update vor oder wird beendet. Keine neue Vorschau möglich.":
        "JPEGdrop is preparing an update or quitting. New previews are unavailable.",
    "Bitte eine aktuelle, vollständig berechnete Vorschau abwarten.":
        "Wait for the current preview to finish.",
    "Die Quelle wurde verändert. Bitte die Vorschau erneut berechnen.":
        "The source has changed. Refresh the preview.",
    "Zeitlimit der Vorschau überschritten. Bitte kleinere Bildmaße wählen.":
        "Preview timed out. Try smaller image dimensions.",
    "Vorschauprozess beendet (Exit {0}).": "Preview process exited with code {0}.",
    "Temporäre Vorschau konnte nicht entfernt werden: {0}": "Could not remove temporary preview: {0}",
    "JPEGdrop Vergleichsvorschau": "JPEGdrop Image Comparison",
    "Vorschauprofil": "Preview profile",
    "Bild wählen…": "Choose Image…",
    "Optionen übernehmen": "Apply Settings",
    "Eine einzelne Bilddatei wählen.": "Choose a single image file.",
    "Profile hier wählen oder offene Formularwerte übernehmen. Es werden keine Einstellungen gespeichert.":
        "Choose a profile here or apply the values from the open settings window. No settings will be saved.",
    "Vorher · Quelle": "Before · Source",
    "Nachher · echte Kodierung": "After · Encoded image",
    "Vorher und Nachher mit gemeinsamem Ausschnitt. Ziehen verschiebt beide Bilder.":
        "Before and after with a shared view. Drag to pan both images.",
    "Einpassen": "Fit",
    "Schachbrett": "Checkerboard",
    "Weiß": "White",
    "Dunkel": "Dark",
    "Ausgabe-Hintergrund": "Output background",
    "Vergleichshintergrund": "Comparison background",
    "100 % Ausgabe": "100% Output",
    "Gleicher Ausschnitt · Ziehen verschiebt beide Bilder · Bei Skalierung wird die Quelle proportional dargestellt.":
        "Drag to pan both images together. When resized, the source is shown at the same scale as the output.",
    "Noch keine Vorschau.": "No preview yet.",
    "Berechnung abbrechen": "Cancel Preview",
    "Neu berechnen": "Refresh Preview",
    "Mit diesen Optionen konvertieren": "Convert with These Options",
    "Schließen": "Close",
    "Profil gilt nur für diesen Vergleich und dessen Konvertierung.":
        "The profile applies only to this comparison and the resulting conversion.",
    "Originalmaße": "Original dimensions",
    "max. {0} px": "max. {0} px",
    " · max. {0} Byte": " · max. {0} bytes",
    "Alpha erhalten": "Preserve alpha",
    "Hintergrund {0}": "Background {0}",
    "neben der Quelle": "beside the source",
    "Unterordner {0}": "subfolder {0}",
    " · weiter verkleinern bis {0} px": " · resize further to {0} px",
    "{0} · {1} · {2}\n{3} · Ausgabe: {4}": "{0} · {1} · {2}\n{3} · Output: {4}",
    "Vorschau wird berechnet … Quellen und Zielablage bleiben unverändert.":
        "Generating preview… Source files and the output folder remain unchanged.",
    "Ein Bild für den Vorher-/Nachher-Vergleich wählen.":
        "Choose an image to compare before and after conversion.",
    "Das Profil wurde inzwischen geändert. Bitte erneut wählen.":
        "The profile has changed. Select it again.",
    "Die Vergleichsbilder konnten nicht geladen werden.": "Could not load the comparison images.",
    "Vorher · {0} Byte · {1} × {2} px": "Before · {0} bytes · {1} × {2} px",
    "Nachher · {0} Byte · {1} × {2} px": "After · {0} bytes · {1} × {2} px",
    "Vorschau bereit. Konvertieren legt eine kollisionssichere Kopie mit genau diesen Optionen an.":
        "Preview ready. Convert creates a copy with these options and a unique filename.",
    "Vorschau abgebrochen. Keine Ausgabe angelegt.": "Preview canceled. No file was created.",
    "Auftrag mit den betrachteten Optionen eingereiht. Weitere Drops nutzen weiterhin die gespeicherten Einstellungen.":
        "Job queued with the preview options. New drops will still use your saved settings.",
    "{0:g} % Ausgabe": "{0:g}% output",
    "Symbolische Links werden wie bei regulären Aufträgen übersprungen. Bitte die Originaldatei wählen.":
        "Symbolic links are skipped, just as in regular jobs. Choose the original file.",
    "Bitte eine einzelne Bilddatei wählen.": "Choose a single image file.",
    "Die Vorschau unterstützt Quelldateien bis 256 MiB.": "Preview supports source files up to 256 MiB.",
    "Die Quelle wurde verändert. Bitte erneut eine Vorschau berechnen.":
        "The source has changed. Refresh the preview.",
    "Die Vorschau unterstützt Bilder bis 64 Megapixel.": "Preview supports images up to 64 megapixels.",
    "Der Profilname muss Text sein.": "The profile name must be text.",
    "Profilnamen benötigen 1 bis 64 Zeichen ohne Steuerzeichen.":
        "Profile names must contain 1 to 64 characters without control characters.",
    "Das Profil enthält unbekannte Optionen.": "The profile contains unknown options.",
    "Unbekannter Profil-Codec.": "Unknown profile codec.",
    "Das Preset passt nicht zum Profil-Codec.": "The preset does not match the profile codec.",
    "Website-Fotos": "Website Photos",
    "Zielordner {0}": "destination folder {0}",
    "mit Unterordnern": "include subfolders",
    "ohne Unterordner": "exclude subfolders",
    "ohne Finder-Tags": "omit Finder tags",
    "Eine verknüpfte Profilbibliothek wird nicht überschrieben.":
        "A linked profile library will not be overwritten.",
    "Die Profilbibliothek muss eine reguläre Datei sein.": "The profile library must be a regular file.",
    "Die Profilbibliothek überschreitet 1 MiB.": "The profile library exceeds 1 MiB.",
    "Unbekanntes oder ungültiges Profilschema; Datei bleibt erhalten.":
        "Unknown or invalid profile schema. The file will be kept.",
    "Ungültiger Profileintrag.": "Invalid profile entry.",
    "Ungültige oder doppelte Profil-ID.": "Invalid or duplicate profile ID.",
    "Doppelter Profilname.": "Duplicate profile name.",
    "Profilbibliothek ist unlesbar; Datei bleibt erhalten.":
        "Cannot read the profile library. The file will be kept.",
    "Profil nicht gefunden.": "Profile not found.",
    "Die Profilbibliothek wird gerade bearbeitet; bitte erneut versuchen.":
        "The profile library is in use. Try again.",
    "Höchstens {0} Profile sind erlaubt.": "A maximum of {0} profiles is allowed.",
    "Die Profilbibliothek wurde inzwischen geändert; bitte neu laden.":
        "The profile library has changed. Reload it.",
    "Ein Profil mit diesem Namen existiert bereits.": "A profile with this name already exists.",
    "Das Profil wurde inzwischen geändert; bitte neu laden.": "The profile has changed. Reload it.",
    "JPEGdrop Profile": "JPEGdrop Profiles",
    "Gespeicherte Profile": "Saved Profiles",
    "Bitte ein Profil auswählen.": "Select a profile.",
    "Profilname": "Profile name",
    "Neu aus Formular": "New from Settings",
    "Umbenennen": "Rename",
    "Aus Formular aktualisieren": "Update from Settings",
    "Im Formular anwenden": "Apply to Settings",
    "Löschen…": "Delete…",
    "Neu laden": "Reload",
    "Neu und Aktualisieren übernehmen die Bild- und Ablagewerte aus dem offenen Formular. Profiländerungen werden sofort gespeichert. Anwenden ändert nur das Formular; erst dessen Speichern macht die Auswahl für neue Drops aktiv.":
        "New and Update use the image and output options in the open settings window. Profile changes are saved immediately. Apply only changes the form. Save the settings to use them for new drops.",
    "Profil „{0}“ aktualisieren?": "Update profile “{0}”?",
    "Die gespeicherten Bild- und Ablageoptionen werden durch die aktuellen Formularwerte ersetzt.":
        "The current settings will replace the saved image and output options.",
    "Aktualisieren": "Update",
    "Profil „{0}“ löschen?": "Delete profile “{0}”?",
    "Bilder, aktuelle Bildoptionen und bereits eingereihte Aufträge bleiben erhalten.":
        "Images, current image settings and queued jobs will be kept.",
    "Löschen": "Delete",
    "Updates benötigen die gebaute JPEGdrop-App.": "Updates require the built JPEGdrop app.",
    "Das Update-Ziel ist keine JPEGdrop-App.": "The update target is not a JPEGdrop app.",
    "Sparkle konnte nicht starten.": "Sparkle could not start.",
    "Updates sind derzeit nicht verfügbar: {0}": "Updates are currently unavailable: {0}",
    "Profil:": "Profile:",
    "Transparenz:": "Transparency:",
    "Hintergrund:": "Background:",
    "Mindestkante:": "Minimum edge:",
    "Ausgabe:": "Output:",
    "Unterordner:": "Subfolder:",
    "Zielordner:": "Destination:",
    "Bilddatei": "Image file",
    "0 Bilder konvertiert": "0 images converted",
    "{0} Bild": "{0} image",
    "{0} Bilder": "{0} images",
    "{0} Fehler": "{0} errors",
    "1 Fehler": "1 error",
    "1 Warnung": "1 warning",
    "{0} Warnungen": "{0} warnings",
}
