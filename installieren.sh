#!/usr/bin/env bash
# Install for the current user without changing display settings.
set -euo pipefail
cd -- "$(dirname -- "$0")"
language=$(/usr/bin/python3 -B -c 'from i18n import LANGUAGE; print(LANGUAGE)')
say() {
    if [[ $language == de ]]; then
        printf '%s\n' "$2"
    else
        printf '%s\n' "$1"
    fi
}
if [[ $EUID -eq 0 ]]; then
    say 'Run this installer as your regular user without sudo.' 'Bitte ohne sudo als normaler Benutzer starten.' >&2
    exit 1
fi
if ! /usr/bin/python3 -c 'import gi; gi.require_version("Gtk","3.0"); from gi.repository import Gtk, Gio, GLib, GdkPixbuf'; then
    say 'Install the required packages with sudo apt install python3-gi gir1.2-gtk-3.0 librsvg2-common' 'Pakete nachinstallieren mit sudo apt install python3-gi gir1.2-gtk-3.0 librsvg2-common' >&2
    exit 1
fi
app="$HOME/.local/share/bildschirmmanager"
launcher="$HOME/.local/share/applications/bildschirmmanager.desktop"
if [[ -L "$app" || -L "$launcher" ]]; then
    say "Installation stopped because the target is a symbolic link." "Installation abgebrochen. Ziel ist eine symbolische Verknüpfung." >&2
    exit 1
fi
/usr/bin/python3 -B bildschirmmanager.py --demo status >/dev/null
mkdir -p "$app" "$(dirname "$launcher")"
for file in i18n.py monitore.py preview.py oberflaeche.py bildschirmmanager.py README.md README.de.md; do
    install -m 644 -- "$file" "$app/$file"
done
/usr/bin/python3 - "$app" "$launcher" <<'PY'
from pathlib import Path
import sys
exe = str(Path(sys.argv[1]) / "bildschirmmanager.py")
exe = exe.replace('\\','\\\\\\\\').replace('"','\\\\"').replace('%','%%').replace('$','\\\\$').replace('`','\\\\`')
Path(sys.argv[2]).write_text(f"""[Desktop Entry]
Type=Application
Name=Monitor Manager
Name[de]=Bildschirmmanager
Comment=Arrange displays, mirror screens and manage profiles
Comment[de]=Anzeigen anordnen, spiegeln und Profile verwalten
Exec=/usr/bin/python3 "{exe}"
Icon=video-display
Terminal=false
Categories=Settings;HardwareSettings;
Keywords=Displays;Monitors;Resolution;Mirroring;Wayland;
Keywords[de]=Monitore;Bildschirme;Auflösung;Spiegelung;Wayland;
""",encoding="utf-8")
PY
say 'Done. Open Monitor Manager from the app menu.' 'Fertig. Öffne den Bildschirmmanager in der App-Suche.'
say "Launch with /usr/bin/python3 \"$app/bildschirmmanager.py\"" "Direktstart mit /usr/bin/python3 \"$app/bildschirmmanager.py\""
