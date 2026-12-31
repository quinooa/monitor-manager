#!/usr/bin/python3
"""Command-line entry point for Monitor Manager."""
import argparse
import locale
import sys
from i18n import tr
from gi.repository import GLib
from monitore import Layout, Mutter, pixels


def demo():
    """Build a synthetic GNOME state with two independent displays."""
    devices = {
        "SIM-A": [(1920, 1200, 75), (1600, 900, 75), (1600, 900, 60), (1280, 720, 60)],
        "SIM-B": [(1600, 900, 59.94), (1600, 900, 85), (1280, 720, 60)],
    }
    monitors = []
    logical = []
    x = 0
    for connector, modes in devices.items():
        name = tr("Sample display {letter}").format(letter=connector[-1])
        spec = (connector, "Demo", connector, "")
        items = []
        for i, (width, height, rate) in enumerate(modes):
            mode_id = f"{width}x{height}@{rate}"
            flags = {"is-current": i == 0, "is-preferred": i == 0}
            scales = [1.0, 2.0] if width >= 1600 else [1.0]
            items.append((mode_id, width, height, rate, 1.0, scales, flags))
        monitors.append((spec, items, {"display-name": name}))
        logical.append((x, 0, 1.0, 0, x == 0, [spec], {}))
        x += modes[0][0]
    return Layout((1, monitors, logical, {}))


class CommandLine(argparse.ArgumentParser):
    def format_help(self):
        return "\n".join([
            self.description, "",
            f'{tr("Usage")}  {self.prog} [--demo] [gui | status | modes | modi]',
            tr("Show the layout (status), list display modes (modes) or open the app (gui)."),
            "", tr("Options"),
            "  --demo      " + tr("Use sample data without accessing the display settings"),
            "  -h, --help  " + tr("Show this help and exit"), ""
        ])

    def error(self, message):
        self.exit(2, tr("Invalid command or option.") + "\n" + self.format_help())


def main():
    try:
        locale.setlocale(locale.LC_MESSAGES, "")
    except locale.Error:
        pass
    parser = CommandLine(description=tr("Manage displays in your GNOME session."))
    parser.add_argument("command",nargs="?",choices=["status","modes","modi","gui"],default="gui")
    parser.add_argument("--demo",action="store_true")
    args = parser.parse_args()
    if args.command=="gui":
        import oberflaeche
        oberflaeche.start(demo if args.demo else None)
        return
    state = demo() if args.demo else Mutter().read()
    print((tr("DEMO · Sample data\n") if args.demo else "")+state.summary())
    if args.command in ("modi","modes"):
        for c in state.modes:
            print(f"\n{state.name(c)} · {c}")
            for m in state.options(c):
                print(f"  {pixels(m.size)} · {m.label}   [{m.id}]  "
                      + (tr("active ") if m.current else "")+(tr("preferred") if m.preferred else ""))


if __name__=="__main__":
    try:
        main()
    except (GLib.Error,ValueError,ImportError) as exc:
        sys.exit(tr("Start the app in a graphical GNOME session.\n{error}").format(error=exc))
