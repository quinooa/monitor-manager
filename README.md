<p align="center">
  <img src="docs/images/logo.png" width="104" alt="">
</p>

<h1 align="center">Monitor Manager</h1>

<p align="center"><a href="README.de.md">Deutsch</a></p>

Arrange displays on GNOME Wayland, mirror a screen across multiple monitors and save layouts as local profiles. Monitor Manager uses GTK 3 and talks to Mutter over the session bus.

<p align="center">
  <a href="docs/images/layout-en.png"><img src="docs/images/layout-en.png" width="48%" alt="Two separate displays arranged side by side, at 1920 × 1200 and 1600 × 900"></a>
  <a href="docs/images/mirror-en.png"><img src="docs/images/mirror-en.png" width="48%" alt="Two monitors mirroring one display at 1600 × 900 with separate refresh rates"></a>
</p>

*Demo with two monitors. On the left they extend the desktop. On the right they show the same image at 75 Hz and 59.94 Hz.*

## Quick start

On Ubuntu, install the runtime dependencies if needed.

```sh
sudo apt install python3 python3-gi gir1.2-gtk-3.0 librsvg2-common
```

From the project directory, try the interface with two simulated monitors.

```sh
/usr/bin/python3 bildschirmmanager.py --demo
```

Demo mode leaves the desktop configuration and local profiles untouched.
To edit real displays, run the application in a graphical GNOME session.

```sh
/usr/bin/python3 bildschirmmanager.py
```

For an application menu entry, run `bash install.sh` as your regular user.
Run the same command to update. The interface follows the session’s language
preferences, supports English and German, and defaults to English.

## Drag displays

The device list follows display numbers. Mirrored outputs appear together
and inactive devices come last. Numbers stay attached to displays during a
move. Labels show the selected resolution in pixels. The rectangles and
their edges follow the scaled desktop dimensions.

Drag a rectangle with the left mouse button. The preview shows where the
display will snap when released. Drag past a neighboring display to reorder
a row. Press **Esc** to cancel a drag. Use **Position** for exact coordinates.

Shadows and gold borders identify overlapping displays. Drag a numbered tab
above the map to pull a hidden display out of the stack. Tabs also show the
resolution of displays too small for a label. Resolve overlaps before applying
changes. A mirror group moves as one display. Changes remain in the draft
until you choose **Apply**.

## Configure displays

Each device card represents a physical output. Numbered rectangles show the
logical displays in the draft. Devices with the same number show the same
image. A star marks the primary display.

1. Select a device. Choose **Separate display**, **Off**, or **Mirror display**
   with the target display number. Choose **Separate display** to remove a
   device from a mirror group.
2. Set the resolution, scale and orientation. Mirrored devices share those
   settings. Each device has its own refresh rate selector.
3. Use **Position** to align displays along an edge, or **Arrange in a row**
   to place all active displays side by side.
4. Choose **Check** to verify the draft with GNOME. **Apply** opens a summary.
   Review the active and disabled outputs before choosing **Continue**.
5. Confirm the change in GNOME only if all displays work correctly.
   Otherwise, wait for GNOME to restore the previous settings.

Separate displays extend the desktop. Mirroring duplicates an image across
outputs. The application does not create a single panoramic full-screen
surface from independent monitors.

### Inspect available modes

**Show all modes** lists resolutions, refresh rates, scales and mode IDs
reported by GNOME. **Active** describes the current system state. The device
cards show the draft.

**Check modes with GNOME** tests one draft configuration per candidate for the
selected active device. A mirror group requires a common resolution. Select a
row to see the rates chosen for the group or the reason a check failed.
A successful check cannot guarantee a stable video signal.

### Save and restore layouts

**Save profile** stores the draft locally. **Profiles** loads a saved layout
into the editor. The app checks connected devices and mode IDs before loading.
If the hardware changes while editing, **Reload** reads the new state and
discards the draft after confirmation.

Profile files contain connector names and device identifiers, which may
include serial numbers. Keep these files private. The default profile
directory is `~/.config/bildschirmmanager/`. The application respects
`XDG_CONFIG_HOME`.

## Command line

```sh
/usr/bin/python3 bildschirmmanager.py status
/usr/bin/python3 bildschirmmanager.py modes
/usr/bin/python3 bildschirmmanager.py --help
```

The status and mode commands are read-only and accept `--demo`.

## Tests

Run the test suite from the project directory. It uses synthetic data and a
mock display service, so no running GNOME session is needed.

```sh
/usr/bin/python3 -m unittest discover -v
```

## Uninstall

Close the app and remove the following installation paths. This leaves saved
profiles in place.

- `~/.local/share/bildschirmmanager/`
- `~/.local/share/applications/bildschirmmanager.desktop`
