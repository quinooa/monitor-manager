"""Display layouts and the GNOME Mutter D-Bus interface."""
from copy import deepcopy
from dataclasses import dataclass, asdict
import json
import os
from pathlib import Path
import tempfile

from i18n import tr, LANGUAGE
from gi.repository import Gio, GLib

BUS = "org.gnome.Mutter.DisplayConfig"
PATH = "/org/gnome/Mutter/DisplayConfig"
SIGNATURE = "(uua(iiduba(ssa{sv}))a{sv})"
ROTATIONS = ["Normal", "90°", "180°", "270°", tr("Flipped"), tr("90° flipped"),
             tr("180° flipped"), tr("270° flipped")]


class Problem(ValueError):
    pass


def require(ok, msg):
    if not ok:
        raise Problem(msg)


def pixels(size):
    return f"{size[0]} × {size[1]}"


def number(value):
    return f"{value:.3f}".rstrip("0").rstrip(".").replace(".", "," if LANGUAGE == "de" else ".")


@dataclass
class Mode:
    id: str
    w: int
    h: int
    hz: float
    preferred_scale: float
    scales: list
    props: dict

    @property
    def size(self):
        return self.w, self.h

    @property
    def special(self):
        return (" · VRR" if self.props.get("refresh-rate-mode") == "variable"
                or "+vrr" in self.id.lower() else "") + (
                " · Interlaced" if self.props.get("is-interlaced")
                or "i@" in self.id.lower() else "")

    @property
    def label(self):
        return number(self.hz) + " Hz" + self.special

    @property
    def current(self):
        return bool(self.props.get("is-current"))

    @property
    def preferred(self):
        return bool(self.props.get("is-preferred"))


@dataclass
class Group:
    x: int
    y: int
    scale: float
    rotation: int
    primary: bool
    outputs: dict  # connector name -> GNOME mode ID

    @property
    def title(self):
        return " + ".join(self.outputs)


class Layout:
    def __init__(self, state):
        self.serial, monitors, logical, self.props = state
        self.specs, self.meta, self.modes, self.groups = {}, {}, {}, []
        for spec, raw, props in monitors:
            c = spec[0]
            self.specs[c] = list(spec)
            self.meta[c] = props
            self.modes[c] = {m[0]: Mode(*m) for m in raw}
        for x, y, scale, rot, main, members, *_ in logical:
            ids = {}
            for spec in members:
                c = spec[0]
                current = next((m for m in self.modes[c].values() if m.current), None)
                require(current, tr("{connector} reports no active mode. Reload the display settings.").format(connector=c))
                ids[c] = current.id
            self.groups.append(Group(x, y, scale, rot, main, ids))
        self.groups.sort(key=lambda g: (g.x, g.y))

    def copy(self):
        from copy import copy
        layout = copy(self)
        layout.groups = deepcopy(self.groups)
        return layout

    def device_order(self):
        """Keep mirrored outputs together, followed by inactive connectors."""
        active = [c for group in self.groups for c in group.outputs]
        return active + [c for c in self.modes if c not in active]

    def name(self, c):
        return self.meta[c].get("display-name") or self.specs[c][2] or c

    def group(self, c):
        return next((g for g in self.groups if c in g.outputs), None)

    def options(self, c, size=None):
        require(c in self.modes, tr("{connector} is not connected.").format(connector=c))
        return sorted((m for m in self.modes[c].values() if not size or m.size == size),
                      key=lambda m: (m.w, m.h, m.hz, not m.special), reverse=True)

    def sizes(self, members):
        common = set.intersection(*[{m.size for m in self.options(c)} for c in members])
        return sorted(common, key=lambda s: (s[0]*s[1], s), reverse=True)

    def mode(self, g, c=None):
        c = c or next(iter(g.outputs))
        mid = g.outputs[c]
        require(mid in self.modes.get(c, {}), tr("Mode {mode} is unavailable on {connector}.").format(mode=mid, connector=c))
        return self.modes[c][mid]

    def scales(self, g):
        return sorted(set.intersection(*[set(self.mode(g, c).scales) for c in g.outputs]))

    def dimensions(self, g):
        w, h = self.mode(g).size
        if g.rotation % 2:
            w, h = h, w
        if self.props.get("layout-mode", 1) == 1:
            w, h = round(w / g.scale), round(h / g.scale)
        return w, h

    def best(self, c, size, target):
        choices = self.options(c, size)
        require(choices, tr("{connector} currently offers no {size} mode.").format(connector=c, size=pixels(size)))
        return min(choices, key=lambda m: (abs(m.hz-target), bool(m.special)))

    def fit_scale(self, g):
        scales = self.scales(g)
        require(scales, tr("No shared scale for {title} at these refresh rates.").format(title=g.title))
        if g.scale not in scales:
            g.scale = min(scales, key=lambda s: abs(s-g.scale))

    def resolution(self, g, size):
        for c in g.outputs:
            old = self.mode(g, c)
            if old.size != size:
                options = self.options(c, size)
                require(options, tr("{connector} offers no {size} mode.").format(connector=c, size=pixels(size)))
                g.outputs[c] = min(options, key=lambda m: (
                    m.special != old.special, abs(m.hz-old.hz), not m.preferred)).id
        self.fit_scale(g)

    def row(self):
        x = 0
        for g in sorted(self.groups, key=lambda group: (group.x, group.y)):
            g.x, g.y = x, 0
            x += self.dimensions(g)[0]

    def in_row(self):
        ordered = sorted(self.groups, key=lambda group: group.x)
        return all(g.y == 0 for g in ordered) and all(
            a.x + self.dimensions(a)[0] == b.x for a, b in zip(ordered, ordered[1:]))

    def normalize(self):
        if self.groups:
            dx, dy = min(g.x for g in self.groups), min(g.y for g in self.groups)
            for g in self.groups:
                g.x -= dx
                g.y -= dy

    def primary(self, g):
        for other in self.groups:
            other.primary = other is g

    def assign(self, c, dest):
        """Move a connector to an existing group, a new display or the off state."""
        old = self.group(c)
        if old is dest:
            return
        require(not self.meta[c].get("is-for-lease"), tr("{connector} is reserved.").format(connector=c))
        oldmode = self.mode(old, c) if old else None
        was_main = False
        if old:
            del old.outputs[c]
            if not old.outputs:
                was_main = old.primary
                self.groups.remove(old)
        if dest == "off":
            require(self.groups, tr("At least one display must stay on."))
            if was_main:
                self.primary(self.groups[0])
        elif dest == "new":
            choices = self.options(c)
            require(choices, tr("No modes available for {connector}.").format(connector=c))
            m = oldmode or next((m for m in choices if m.preferred), choices[0])
            x = max((g.x + self.dimensions(g)[0] for g in self.groups), default=0)
            y = next((g.y for g in self.groups if g.x+self.dimensions(g)[0] == x), 0)
            g = Group(x, y, old.scale if old else m.preferred_scale,
                      old.rotation if old else 0, was_main or not self.groups, {c:m.id})
            self.fit_scale(g)
            self.groups.append(g)
        else:
            sizes = self.sizes([*dest.outputs, c])
            require(sizes, tr("{connector} and {target} have no resolution in common.").format(connector=c, target=dest.title))
            size = self.mode(dest).size
            if size not in sizes:
                size = sizes[0]
            self.resolution(dest, size)
            dest.outputs[c] = (oldmode if oldmode and oldmode.size == size
                               else self.best(c, size, self.mode(dest).hz)).id
            self.fit_scale(dest)
            if was_main:
                self.primary(dest)
        self.normalize()

    def validate(self):
        require(self.groups, tr("No active display."))
        require(sum(g.primary for g in self.groups) == 1, tr("Choose exactly one primary display."))
        used, rects = set(), []
        for g in self.groups:
            require(g.outputs and g.rotation in range(8) and g.scale > 0, tr("Invalid display group."))
            require(min(g.x,g.y) >= 0, tr("The profile contains a negative position."))
            for c in g.outputs:
                require(c not in used, tr("{connector} is assigned twice.").format(connector=c))
                used.add(c)
                require(self.mode(g,c).size == self.mode(g).size,
                        tr("Resolutions differ in {title}.").format(title=g.title))
                require(not self.meta[c].get("is-for-lease"), tr("{connector} is reserved.").format(connector=c))
            require(g.scale in self.scales(g), tr("Scale unavailable for {title}.").format(title=g.title))
            if self.props.get("global-scale-required"):
                require(g.scale == self.groups[0].scale, tr("Choose the same scale for all displays."))
            w,h = self.dimensions(g)
            rects.append((g.x,g.y,g.x+w,g.y+h))
        links = [set() for _ in rects]
        for i,(l,t,r,b) in enumerate(rects):
            for j,(x,y,u,v) in enumerate(rects[:i]):
                dx,dy = min(r,u)-max(l,x), min(b,v)-max(t,y)
                require(dx <= 0 or dy <= 0, tr("Displays overlap. Move a display or choose “Arrange in a row”."))
                if (dx == 0 and dy > 0) or (dy == 0 and dx > 0):
                    links[i].add(j)
                    links[j].add(i)
        seen, todo = set(), [0]
        while todo:
            i = todo.pop()
            seen.add(i)
            todo.extend(links[i]-seen)
        require(len(seen) == len(rects), tr("There is a gap between displays. Move a display or choose “Arrange in a row”."))

    def variant(self, method):
        self.validate()
        groups, props = [], {}
        if self.props.get("supports-changing-layout-mode"):
            props["layout-mode"] = GLib.Variant("u",self.props.get("layout-mode",1))
        leased = [tuple(self.specs[c]) for c,p in self.meta.items() if p.get("is-for-lease")]
        if leased:
            props["monitors-for-lease"] = GLib.Variant("a(ssss)",leased)
        for g in self.groups:
            outputs = []
            for c, mid in g.outputs.items():
                p, config = self.meta[c], {}
                if "is-underscanning" in p:
                    config["underscanning"] = GLib.Variant("b",p["is-underscanning"])
                if "color-mode" in p:
                    config["color-mode"] = GLib.Variant("u",p["color-mode"])
                outputs.append((c,mid,config))
            groups.append((g.x,g.y,g.scale,g.rotation,g.primary,outputs))
        return GLib.Variant(SIGNATURE,(self.serial,method,groups,props))

    def summary(self):
        lines = []
        for i,g in enumerate(self.groups,1):
            lines.append(f"{i}  {pixels(self.mode(g).size)} · {number(g.scale*100)} % · "
                         f"{ROTATIONS[g.rotation]} · ({g.x}, {g.y})" + (tr(" · Primary display") if g.primary else ""))
            for c in g.outputs:
                lines.append(f"    {c}  {self.name(c)}  ·  {self.mode(g,c).label}")
        for c in self.modes:
            if not self.group(c):
                lines.append(tr("Off   {connector}  {name}").format(connector=c, name=self.name(c)))
        return "\n".join(lines)

    def export(self):
        return dict(version=1, devices=self.specs, layout=self.props.get("layout-mode",1),
                    groups=[asdict(g) for g in self.groups])

    def restore(self, data):
        require(data.get("version")==1 and self.specs==data["devices"],
                tr("Devices or connectors changed. Create the profile again."))
        require(data["layout"]==self.props.get("layout-mode",1), tr("GNOME changed the coordinate system."))
        tmp = self.copy()
        tmp.groups = [Group(**g) for g in data["groups"]]
        tmp.validate()
        self.groups = tmp.groups


class Mutter:
    def __init__(self):
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION,None)

    def call(self, method, params=None):
        return self.bus.call_sync(BUS,PATH,BUS,method,params,None,
                                  Gio.DBusCallFlags.NONE,12000,None).unpack()

    def read(self):
        return Layout(self.call("GetCurrentState"))

    def watch(self, callback):
        return self.bus.signal_subscribe(BUS,BUS,"MonitorsChanged",PATH,None,
            Gio.DBusSignalFlags.NONE,lambda *args: callback())

    def check(self, layout, apply=False):
        for method in ([0,2] if apply else [0]):
            self.call("ApplyMonitorsConfig",layout.variant(method))


def profile_dir():
    return Path(os.getenv("XDG_CONFIG_HOME") or Path.home()/".config")/"bildschirmmanager"


def save_profile(folder, name, layout):
    layout.validate()
    require(name and len(name)<=64 and "/" not in name and "\0" not in name,
            tr("Use 1 to 64 characters without a slash."))
    folder.mkdir(mode=0o700,parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w",dir=folder,delete=False,encoding="utf-8") as f:
        json.dump(layout.export(),f,ensure_ascii=False,indent=2)
    os.replace(f.name,folder/(name+".json"))

