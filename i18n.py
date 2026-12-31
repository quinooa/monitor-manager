"""Follow the GNOME language preference list, with English as fallback."""
import os
try:
    from gi.repository import GLib
except ImportError:
    # The installer also runs before GTK is available.
    GLib = None


def choose_language(preferences):
    for item in preferences:
        base = item.lower().replace("-", "_").split("_")[0].split(".")[0].split("@")[0]
        if base in ("en", "de"):
            return base
        if base in ("c", "posix"):
            return "en"
    return "en"


def session_languages():
    if GLib is not None:
        return GLib.get_language_names()
    for key in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        if os.environ.get(key):
            return os.environ[key].split(":")
    return ["en"]


LANGUAGE = choose_language(session_languages())

GERMAN = {
    "Drag a numbered tab to separate overlapping displays.": "Zum Trennen überlappender Anzeigen die nummerierten Reiter ziehen.",
    "Drag displays to arrange them. Edges snap together. Esc cancels.": "Anzeigen mit der Maus ziehen. Kanten rasten ein. Esc bricht ab.",
    "Sample display {letter}": "Beispielanzeige {letter}",
    "No saved profiles": "Keine gespeicherten Profile",
    "Use “Save profile” to save your current layout.": "»Profil speichern« sichert die aktuelle Anordnung.",
    "Monitor Manager": "Bildschirmmanager",
    "DEMO · Sample data": "DEMO · Beispieldaten",
    "Reload": "Neu einlesen",
    "Profiles": "Profile",
    "Save profile": "Profil speichern",
    "Check": "Prüfen",
    "Apply": "Anwenden",
    "Cancel": "Abbrechen",
    "Continue": "Weiter",
    "GNOME reports no connected displays.": "GNOME meldet keine angeschlossenen Bildschirme.",
    "Current layout · Changes stay in your draft until you apply them": "Aktuelle Konfiguration · Änderungen zunächst als Entwurf",
    "Discard draft?": "Entwurf verwerfen?",
    "This will reload the current display settings from GNOME.": "Der aktuelle GNOME-Zustand wird neu geladen.",
    "Could not read display settings": "Einlesen fehlgeschlagen",
    "GNOME detected a change. Reload the display settings.": "GNOME hat Änderungen gemeldet. Bitte neu einlesen.",
    "GNOME updated the displays.": "GNOME hat die Anzeigen aktualisiert.",
    "Display connection changed. Reload the display settings.": "Verbindung geändert. Bitte neu einlesen.",
    "Could not make this change": "Änderung nicht möglich",
    "Devices  ·  {count}": "Geräte  ·  {count}",
    "Off": "Aus",
    "Display {index}": "Anzeige {index}",
    "Show all modes": "Alle Modi anzeigen",
    "★  Primary display\nDevices with the same number show the same image.": "★  Hauptanzeige\nGleiche Nummer bedeutet gleiches Bild.",
    "Logical displays  ·  {count}": "Logische Anzeigen  ·  {count}",
    "Arrange in a row": "In Reihe",
    "Install librsvg2-common to see the preview.": "Vorschau benötigt librsvg2-common.",
    "Separate display": "Eigene Anzeige",
    "Mirror display {index}  ·  {title}": "Mit Anzeige {index} spiegeln  ·  {title}",
    "Mirror group {index}  ·  {title}": "Spiegelgruppe {index}  ·  {title}",
    "Display mode": "Zuordnung",
    "Choose “Separate display” or a mirror group to enable this device.": "Wähle »Eigene Anzeige« oder eine Spiegelgruppe, um das Gerät zu aktivieren.",
    "Draft · Changes not applied": "Entwurf · Noch nicht angewendet",
    "Current layout": "Aktuelle Konfiguration",
    "Resolution": "Auflösung",
    "Refresh rate · {connector}": "Frequenz {connector}",
    "Scale": "Skalierung",
    "Orientation": "Ausrichtung",
    "★  Primary display": "★  Hauptanzeige",
    "Set as primary": "Als Hauptanzeige",
    "Resolution and scale are shared. Choose a refresh rate for each device.": "Gemeinsame Auflösung und Skalierung. Die Frequenz lässt sich je Gerät wählen.",
    "Move display": "Anzeige verschieben",
    "Relative to": "Bezug",
    "Left": "Links",
    "Right": "Rechts",
    "Above": "Darüber",
    "Below": "Darunter",
    "Adjacent displays must touch along an edge. Coordinates will shift automatically to remove negative values.": "Die Kanten benachbarter Anzeigen müssen sich berühren. Negative Koordinaten werden beim Einordnen ausgeglichen.",
    "Move": "Einordnen",
    "All modes · ": "Alle Modi · ",
    "These are all modes GNOME reports for this device. The check uses your draft and selects a refresh rate for each mirrored device when the resolution changes. It leaves your displays unchanged.": "Alle von GNOME gemeldeten Modi für dieses Gerät. Die Prüfung gilt für den Entwurf. Bei neuer Auflösung wird pro Spiegelpartner eine passende Frequenz vorausgewählt. Es wird nichts umgeschaltet.",
    "Refresh rate": "Frequenz",
    "Draft": "Entwurf",
    "Mode ID": "Modus-ID",
    "Active": "Aktiv",
    "Preferred": "Bevorzugt",
    "Unchecked": "Offen",
    "Not shared": "Nicht gemeinsam",
    "Select a row to use that mode in your draft.": "Zeile wählen, um den Modus in den Entwurf zu übernehmen.",
    "Enable this device in your draft to check its modes.": "Zum Prüfen erst das Gerät im Entwurf einschalten.",
    "The layout changed. Reload the display settings.": "Konfiguration hat sich geändert. Bitte neu einlesen.",
    "At least one device in this group lacks this resolution.": "Auflösung fehlt bei mindestens einem Gerät der Gruppe.",
    "Session changed. Reload the display settings.": "Sitzung geändert. Bitte neu einlesen.",
    "Check complete. Select a row for details. A successful check cannot guarantee a stable signal.": "Prüfung abgeschlossen. Zeile wählen für Details. Die Prüfung garantiert kein stabiles Signal.",
    "Accepted": "Akzeptiert",
    "Check layout": "Layout prüfen",
    "Rejected": "Abgelehnt",
    "Check failed": "Prüffehler",
    "Checking {index} of {count} …": "Prüfe {index} von {count} …",
    "Check modes with GNOME": "Modi mit GNOME prüfen",
    "Close": "Schließen",
    "Use in draft": "In Entwurf übernehmen",
    "Mode unavailable": "Modus nicht verfügbar",
    "Display profiles": "Bildschirmprofile",
    "Loading a profile replaces your draft. Your displays change only after you click “Apply”.": "Ein Profil ersetzt den Entwurf. Die Bildschirme ändern sich erst mit »Anwenden«.",
    "Load draft": "Entwurf laden",
    "Save draft as a profile": "Entwurf als Profil speichern",
    "Profile name": "Profilname",
    "The profile stores the connectors and attached devices. Your displays will stay unchanged.": "Das Profil merkt sich die Anschlüsse und angeschlossenen Geräte. Die Anzeigen bleiben unverändert.",
    "Save": "Speichern",
    "Reload the display settings.": "Bitte neu einlesen.",
    "Profile names cannot contain a slash.": "Kein Schrägstrich im Namen.",
    "Replace profile?": "Profil ersetzen?",
    "Profile saved · ": "Profil gespeichert · ",
    "Could not save profile": "Profil nicht gespeichert",
    "Demo · Layout passed local checks. GNOME was not queried.": "Demo · Layout lokal gültig. Keine GNOME-Prüfung.",
    "Apply display settings?": "Anzeigeeinstellungen anwenden?",
    "\n\nConfirm in GNOME only if all displays look right. Otherwise, wait for the previous settings to return.": "\n\nNur bei einwandfreiem Bild in GNOME bestätigen. Sonst die Rückstellung abwarten.",
    "The session changed. Reload the display settings.": "Die Sitzung hat sich geändert. Bitte neu einlesen.",
    "Confirm in GNOME if all displays look right.": "Bei einwandfreiem Bild in GNOME bestätigen.",
    "GNOME accepted the draft. The video signal is untested.": "GNOME akzeptiert den Entwurf. Das Bildsignal bleibt ungetestet.",
    "Could not apply or read display settings": "Umschalten oder Einlesen fehlgeschlagen",
    "Could not check the layout": "Prüfung fehlgeschlagen",
    "No graphical session found.": "Keine grafische Sitzung gefunden.",
    "Monitor Manager could not start": "Bildschirmmanager konnte nicht starten",
    "Open the app in your GNOME session.\n\n": "Bitte in der GNOME-Sitzung öffnen.\n\n",
    "Flipped": "Gespiegelt",
    "90° flipped": "90° gespiegelt",
    "180° flipped": "180° gespiegelt",
    "270° flipped": "270° gespiegelt",
    "{connector} reports no active mode. Reload the display settings.": "{connector} meldet keinen aktiven Modus. Bitte neu einlesen.",
    "{connector} is not connected.": "{connector} ist nicht angeschlossen.",
    "Mode {mode} is unavailable on {connector}.": "Modus {mode} fehlt an {connector}.",
    "{connector} currently offers no {size} mode.": "{connector} bietet {size} momentan nicht an.",
    "No shared scale for {title} at these refresh rates.": "Keine gemeinsame Skalierung für {title} bei diesen Frequenzen.",
    "{connector} offers no {size} mode.": "{connector} bietet {size} nicht an.",
    "{connector} is reserved.": "{connector} ist reserviert.",
    "At least one display must stay on.": "Mindestens ein Bildschirm muss eingeschaltet bleiben.",
    "No modes available for {connector}.": "Keine Modi für {connector}.",
    "{connector} and {target} have no resolution in common.": "{connector} und {target} bieten keine gemeinsame Auflösung an.",
    "No active display.": "Keine aktive Anzeige.",
    "Choose exactly one primary display.": "Genau eine Hauptanzeige wählen.",
    "Invalid display group.": "Ungültige Gruppe.",
    "The profile contains a negative position.": "Negative Position im Profil.",
    "{connector} is assigned twice.": "{connector} ist doppelt zugeordnet.",
    "Resolutions differ in {title}.": "Unterschiedliche Auflösungen in {title}.",
    "Scale unavailable for {title}.": "Skalierung für {title} nicht verfügbar.",
    "Choose the same scale for all displays.": "Bitte überall dieselbe Skalierung wählen.",
    "Displays overlap. Move a display or choose “Arrange in a row”.": "Anzeigen überlappen sich. Position ändern oder »In Reihe« wählen.",
    "There is a gap between displays. Move a display or choose “Arrange in a row”.": "Zwischen Anzeigen ist eine Lücke. Position ändern oder »In Reihe« wählen.",
    " · Primary display": " · Hauptanzeige",
    "Off   {connector}  {name}": "Aus   {connector}  {name}",
    "Devices or connectors changed. Create the profile again.": "Geräte oder Anschlüsse haben sich geändert. Profil bitte neu erstellen.",
    "GNOME changed the coordinate system.": "GNOME hat den Koordinatenmodus geändert.",
    "Use 1 to 64 characters without a slash.": "Bitte 1 bis 64 Zeichen ohne Schrägstrich verwenden.",
    "Use sample data without accessing the display settings": "Mit Beispieldaten, ohne Systemzugriff",
    "DEMO · Sample data\n": "DEMO · Beispieldaten\n",
    "active ": "aktiv ",
    "preferred": "bevorzugt",
    "Start the app in a graphical GNOME session.\n{error}": "Bitte in einer grafischen GNOME-Sitzung starten.\n{error}",
    "Usage": "Aufruf",
    "Options": "Optionen",
    "Show this help and exit": "Diese Hilfe anzeigen und beenden",
    "Invalid command or option.": "Ungültiger Befehl oder ungültige Option.",
    "Manage displays in your GNOME session.": "Bildschirme in der GNOME-Sitzung verwalten.",
    "Show the layout (status), list display modes (modes) or open the app (gui).": "Anordnung anzeigen (status), Modi auflisten (modi) oder die App öffnen (gui).",
}


def tr(message):
    """Return the localized template for a static message."""
    return GERMAN.get(message, message) if LANGUAGE == "de" else message
