<p align="center">
  <img src="docs/images/logo.png" width="104" alt="">
</p>

<h1 align="center">Bildschirmmanager</h1>

<p align="center"><a href="README.md">English</a></p>

Unter GNOME mit Wayland kannst du Anzeigen anordnen, das Bild auf mehrere Monitore spiegeln und Anordnungen als lokale Profile speichern. Der Bildschirmmanager verwendet GTK 3 und kommuniziert über den Sitzungsbus mit Mutter.

<p align="center">
  <a href="docs/images/layout-de.png"><img src="docs/images/layout-de.png" width="48%" alt="Zwei getrennte Anzeigen mit 1920 × 1200 und 1600 × 900 nebeneinander"></a>
  <a href="docs/images/mirror-de.png"><img src="docs/images/mirror-de.png" width="48%" alt="Zwei Monitore spiegeln eine Anzeige mit 1600 × 900 und unterschiedlichen Bildwiederholfrequenzen"></a>
</p>

*Demo mit zwei Monitoren. Links erweitern sie den Desktop. Rechts zeigen sie dasselbe Bild mit 75 Hz und 59,94 Hz.*

## Schnellstart

Unter Ubuntu lassen sich fehlende Pakete mit folgendem Befehl installieren.

```sh
sudo apt install python3 python3-gi gir1.2-gtk-3.0 librsvg2-common
```

Zum Ausprobieren mit zwei simulierten Monitoren im Projektordner starten.

```sh
/usr/bin/python3 bildschirmmanager.py --demo
```

Die Demo lässt die Monitoreinstellungen und lokalen Profile unverändert.
Für die Verwaltung angeschlossener Geräte die Anwendung in der grafischen
GNOME-Sitzung öffnen.

```sh
/usr/bin/python3 bildschirmmanager.py
```

Für die Installation im App-Menü oder eine Aktualisierung genügt
`bash install.sh` ohne Administratorrechte. Die Anwendung folgt der
Sprachreihenfolge der Sitzung. Sie unterstützt Deutsch und Englisch und
verwendet Englisch als Ersatzsprache.

## Anzeigen verschieben

Die Geräteliste ist nach Anzeigenummer sortiert. Geräte einer Spiegelgruppe
stehen zusammen, ausgeschaltete Geräte am Ende. Beim Ziehen behalten die
Anzeigen ihre Nummer. Die Beschriftung zeigt die gewählte Auflösung in
Pixeln. Für die Größe der Rechtecke und die Position der Kanten gelten
die skalierten Maße der Arbeitsfläche.

Eine Anzeige mit der linken Maustaste ziehen und an der gewünschten Kante
loslassen. Die Vorschau zeigt die Zielposition während des Ziehens.
In einer Reihe lassen sich Anzeigen durch Ziehen über die Nachbaranzeige
tauschen. **Esc** bricht die Bewegung ab. Für genaue Koordinaten steht
weiterhin **Position** zur Verfügung.

Bei Überlappungen markieren Schatten und goldene Ränder die betroffenen
Anzeigen. Über den nummerierten Reiter lässt sich auch eine verdeckte Anzeige
auswählen und herausziehen. Bei kleinen Rechtecken zeigt der Reiter die
Auflösung. Ein Positionskonflikt muss vor dem Anwenden aufgelöst werden.
Eine Spiegelgruppe mit mehreren Geräten wird als Einheit verschoben.
Änderungen bleiben bis **Anwenden** im Entwurf.

## Anzeigen einrichten

Jede Gerätekarte steht für einen physischen Ausgang. Die nummerierten
Rechtecke zeigen die logischen Anzeigen im Entwurf. Geräte mit derselben
Nummer zeigen dasselbe Bild. Ein Stern kennzeichnet die Hauptanzeige.

1. Ein Gerät auswählen und unter **Zuordnung** eine eigene Anzeige, eine
   Spiegelgruppe oder **Aus** wählen. **Eigene Anzeige** löst das Gerät
   wieder aus einer Gruppe.
2. Auflösung, Skalierung und Ausrichtung festlegen. Diese Einstellungen
   gelten für die gesamte Gruppe. Die Bildwiederholfrequenz ist für jedes
   Gerät einzeln wählbar.
3. Über **Position** benachbarte Anzeigen an einer Kante ausrichten.
   **In Reihe** ordnet aktive Anzeigen nebeneinander an.
4. Mit **Prüfen** den Entwurf von GNOME prüfen lassen. **Anwenden** öffnet
   eine Zusammenfassung. Vor **Weiter** auch die deaktivierten Ausgänge
   kontrollieren.
5. Die Änderung in GNOME nur bei einwandfreiem Bild auf allen Geräten
   bestätigen. Andernfalls die automatische Rückstellung abwarten.

Getrennte Anzeigen erweitern den Desktop. Eine Spiegelgruppe vervielfältigt
das Bild. Eine einzelne Panorama-Vollbildfläche aus unabhängigen Monitoren
unterstützt die Anwendung nicht.

### Verfügbare Modi

**Alle Modi anzeigen** listet die von GNOME gemeldeten Auflösungen,
Frequenzen, Skalierungen und Modus-IDs. **Aktiv** bezeichnet den aktuellen
Systemzustand. Die Gerätekarten zeigen den Entwurf.

**Modi mit GNOME prüfen** prüft für das ausgewählte aktive Gerät eine
Konfiguration pro Modus. In einer Spiegelgruppe muss die Auflösung für alle
Mitglieder verfügbar sein. Die Auswahl einer Zeile zeigt die geprüften
Frequenzen oder den Grund für die Ablehnung. Eine erfolgreiche Prüfung
garantiert kein stabiles Bildsignal.

### Profile

**Profil speichern** sichert den Entwurf lokal. **Profile** lädt eine
gespeicherte Anordnung in den Editor. Die Anwendung prüft vorher die
angeschlossenen Geräte und Modus-IDs. Nach einem Gerätewechsel verwirft
**Neu einlesen** den Entwurf nach Bestätigung und liest die Anzeigen neu ein.

Profile enthalten Anschlussnamen und Gerätekennungen, darunter gegebenenfalls
Seriennummern. Diese Dateien sollten privat bleiben. Standardmäßig liegen
sie unter `~/.config/bildschirmmanager/`. Die Anwendung berücksichtigt
`XDG_CONFIG_HOME`.

## Terminal

```sh
/usr/bin/python3 bildschirmmanager.py status
/usr/bin/python3 bildschirmmanager.py modi
/usr/bin/python3 bildschirmmanager.py --help
```

Die Befehle für Status und Modi ändern keine Einstellungen und unterstützen
`--demo`.

## Tests

Die Tests nutzen simulierte Daten und eine nachgebildete Monitorschnittstelle.
Sie können im Projektordner ohne laufende GNOME-Sitzung ausgeführt werden.

```sh
/usr/bin/python3 -m unittest discover -v
```

## Deinstallation

Die Anwendung schließen und die folgenden Installationspfade entfernen.
Gespeicherte Profile bleiben dabei erhalten.

- `~/.local/share/bildschirmmanager/`
- `~/.local/share/applications/bildschirmmanager.desktop`
