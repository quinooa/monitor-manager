"""GTK 3 user interface for editing and verifying display layouts."""
import json
import gi
gi.require_version("Gtk","3.0")
from i18n import tr
from preview import Preview, drop_layout
from gi.repository import Gtk, Gdk, GLib, Gio, GdkPixbuf, Pango
from monitore import Mutter, ROTATIONS, number, pixels, profile_dir, save_profile, require

CSS = b"""
.manager-title { font-size: 15pt; font-weight: bold; }
.section { font-size: 11pt; font-weight: bold; }
.subtle { opacity: 0.78; }
.device { padding: 10px 12px; border-radius: 9px; }
.device.active-device { background: #373265; color: white; border-color: #675f9c;
                       box-shadow:none; text-shadow:none; }
.apply:not(:disabled) { background: #c44817; color: white; border-color: #af3b0d; text-shadow:none; font-weight:bold; }
.footer { padding: 12px 18px; }
"""


def style(widget, name):
    widget.get_style_context().add_class(name)
    return widget


def box(vertical=False, spacing=10):
    return Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL,
                   spacing=spacing)


def pack(parent, child, fill=False):
    parent.pack_start(child,fill,fill,0)
    return child


def label(text, cls=None, limit=0):
    w = Gtk.Label(label=text, xalign=0)
    if cls:
        style(w,cls)
    if limit:
        w.set_max_width_chars(limit)
        w.set_ellipsize(Pango.EllipsizeMode.END)
        w.set_tooltip_text(text)
    return w


def button(text, cb):
    b = Gtk.Button.new_with_label(text)
    b.connect("clicked",lambda *_: cb())
    return b


def choice(items, active, cb=None):
    combo = Gtk.ComboBoxText()
    for item in items:
        combo.append_text(str(item))
    combo.set_active(active)
    if cb:
        def changed(widget):
            i = widget.get_active()
            if i>=0:
                cb(i)
        combo.connect("changed",changed)
    return combo


def wrap(text, width=48):
    w = label(text)
    w.set_max_width_chars(width)
    w.set_line_wrap(True)
    w.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
    return w


def field(parent, title, control):
    line = pack(parent,box())
    key = pack(line,label(title))
    key.set_size_request(165,-1)
    pack(line,control,True)
    return control


class DisplayMap(Gtk.EventBox):
    """Edit a temporary layout until the pointer is released."""

    def __init__(self, layout, selected, finish):
        super().__init__()
        self.layout = layout
        self.selected = selected
        self.finish = finish
        self.view = Preview(layout, selected)
        self.image = Gtk.Image()
        self.add(self.image)
        self.set_halign(Gtk.Align.CENTER)
        self.set_can_focus(True)
        self.set_size_request(self.view.width, self.view.height)
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK
                        | Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.LEAVE_NOTIFY_MASK)
        self.connect("button-press-event", self.press)
        self.connect("motion-notify-event", self.motion)
        self.connect("button-release-event", self.release)
        self.connect("key-press-event", self.key)
        self.connect("grab-broken-event", self.cancel)
        self.connect("leave-notify-event", self.leave)
        self.start = None
        self.proposal = None
        self.cursor_name = None
        self.paint(self.view)

    def paint(self, view, ghost=None):
        svg = view.svg(ghost is not None)
        if ghost is not None:
            x, y, index = ghost
            x = max(24, min(view.width - 24, x))
            y = max(17, min(view.height - 17, y))
            drag_badge = (f'<g transform="translate({x},{y})">'
                     '<rect x="-18" y="-13" width="36" height="26" rx="5" '
                     'fill="#201e34" stroke="white" opacity="0.88"/>'
                     '<text x="0" y="5" font-size="14" font-family="sans-serif" '
                     f'fill="white" text-anchor="middle">{index+1}</text></g>')
            svg = svg.replace("</svg>", drag_badge + "</svg>")
        loader = GdkPixbuf.PixbufLoader.new_with_type("svg")
        loader.write(svg.encode("utf-8"))
        loader.close()
        self.image.set_from_pixbuf(loader.get_pixbuf())

    def cursor(self, name):
        if self.cursor_name != name and self.get_window():
            self.cursor_name = name
            cursor = Gdk.Cursor.new_from_name(self.get_display(), name) if name else None
            self.get_window().set_cursor(cursor)

    def leave(self, widget, event):
        if self.start is None:
            self.cursor(None)
        return False

    def press(self, widget, event):
        if event.button != 1 or self.start is not None:
            return False
        index = self.view.hit(event.x, event.y)
        if index is None:
            return False
        group = self.layout.groups[index]
        self.connector = (self.selected if self.selected in group.outputs
                          else next(iter(group.outputs)))
        self.grab_focus()
        self.start = (event.x, event.y, index)
        self.from_tab = index in self.view.tabs and self.view.tabs[index].contains(event.x, event.y)
        self.paint(Preview(self.layout, self.connector))
        self.cursor("grabbing")
        return True

    def update_drag(self, x, y):
        sx, sy, index = self.start
        dx, dy = x - sx, y - sy
        if len(self.layout.groups) < 2:
            return
        if self.proposal is None and max(abs(dx), abs(dy)) < 5:
            return
        group = self.layout.groups[index]
        factor = self.view.factor
        # Always calculate deltas in the original viewport. The live preview
        # recenters when displays change sides or the desktop bounds grow.
        left, top = group.x + dx / factor, group.y + dy / factor
        if self.from_tab:
            w, h = self.layout.dimensions(group)
            left = (x - self.view.ox) / factor - w / 2
            top = group.y if y < self.view.tabs[index].bottom + 7 else (
                (y - self.view.oy) / factor - h / 2)
        self.proposal = drop_layout(self.layout, index, left, top, round(8 / factor))
        self.paint(Preview(self.proposal, self.connector), (x, y, index))

    def motion(self, widget, event):
        if self.start is None:
            hit = self.view.hit(event.x, event.y)
            self.cursor("grab" if hit is not None and len(self.layout.groups) > 1 else None)
            return False
        self.update_drag(event.x, event.y)
        return True

    def release(self, widget, event):
        if self.start is None or event.button != 1:
            return False
        self.update_drag(event.x, event.y)
        proposal = self.proposal
        self.start = self.proposal = None
        self.cursor(None)
        self.finish(self.layout, self.connector, proposal)
        return True

    def key(self, widget, event):
        if event.keyval == Gdk.KEY_Escape and self.start is not None:
            return self.cancel()
        return False

    def cancel(self, *args):
        if self.start is not None:
            self.start = self.proposal = None
            self.cursor(None)
            self.paint(self.view)
        return True


class Window(Gtk.Window):
    def __init__(self, backend, demo):
        super().__init__(title=tr("Monitor Manager"))
        self.set_default_size(900,760)
        self.connect("destroy",lambda *_: Gtk.main_quit())
        self.backend, self.demo = backend, demo
        self.stale = self.dirty = False
        self.selected = None
        self.folder = profile_dir()
        header = Gtk.HeaderBar(title=tr("Monitor Manager"), show_close_button=True)
        header.set_subtitle(tr("DEMO · Sample data") if demo else "Ubuntu · GNOME")
        header.pack_start(button(tr("Reload"),self.reload))
        profiles = button(tr("Profiles"), self.profiles)
        profiles.set_sensitive(not demo)
        header.pack_end(profiles)
        self.save = button(tr("Save profile"),self.save_as)
        self.save.set_sensitive(not demo)
        header.pack_end(self.save)
        self.set_titlebar(header)
        outer = box(True,0)
        self.add(outer)
        scroll = pack(outer,Gtk.ScrolledWindow(),True)
        body = box(False,20)
        body.set_border_width(18)
        scroll.add(body)
        self.left = pack(body,box(True,9))
        self.left.set_size_request(237,-1)
        pack(body,Gtk.Separator(orientation=Gtk.Orientation.VERTICAL))
        self.right = pack(body,box(True,9),True)
        pack(outer,Gtk.Separator())
        foot = pack(outer,style(box(),"footer"))
        self.info = pack(foot,wrap("",46),True)
        self.verify = pack(foot,button(tr("Check"),self.check))
        self.apply = pack(foot,style(button(tr("Apply"),lambda:self.check(True)),"apply"))
        self.load()
        if backend:
            backend.watch(self.changed)

    def message(self, title, text, ask=False):
        dialog = Gtk.MessageDialog(transient_for=self,modal=True,
            message_type=Gtk.MessageType.QUESTION if ask else Gtk.MessageType.INFO,
            buttons=Gtk.ButtonsType.NONE,text=title)
        dialog.format_secondary_text(str(text))
        if ask:
            dialog.add_button(tr("Cancel"),Gtk.ResponseType.CANCEL)
            dialog.add_button(tr("Continue"),Gtk.ResponseType.OK)
            dialog.set_default_response(Gtk.ResponseType.CANCEL)
        else:
            dialog.add_button(tr("Close"), Gtk.ResponseType.CLOSE)
        result = dialog.run()
        dialog.destroy()
        return result==Gtk.ResponseType.OK

    def load(self, note=None):
        state = self.demo() if self.demo else self.backend.read()
        require(state.modes, tr("GNOME reports no connected displays."))
        if hasattr(self, "layout"):
            # Preserve the numbering across a refresh with unchanged groups.
            previous = {frozenset(g.outputs): i for i, g in enumerate(self.layout.groups)}
            if set(previous) == {frozenset(g.outputs) for g in state.groups}:
                state.groups.sort(key=lambda g: previous[frozenset(g.outputs)])
        self.layout = state
        self.original = state.export()
        self.stale = self.dirty = False
        if self.selected not in state.modes:
            self.selected = state.device_order()[0]
        self.render(note or tr("Current layout · Changes stay in your draft until you apply them"))

    def reload(self):
        if self.dirty and not self.message(tr("Discard draft?"),tr("This will reload the current display settings from GNOME."),True):
            return
        try:
            self.load()
        except Exception as e:
            self.message(tr("Could not read display settings"),e)

    def changed(self):
        self.stale = True
        self.apply.set_sensitive(False)
        self.verify.set_sensitive(False)
        self.save.set_sensitive(False)
        if self.dirty:
            self.info.set_text(tr("GNOME detected a change. Reload the display settings."))
        else:
            try:
                self.load(tr("GNOME updated the displays."))
            except Exception:
                self.info.set_text(tr("Display connection changed. Reload the display settings."))

    def edit(self, action, keep_row=True, note=None):
        draft = self.layout.copy()
        try:
            row = self.layout.in_row()
            action(draft,draft.group(self.selected))
            if row and keep_row:
                draft.row()
            draft.normalize()
            self.layout = draft
            self.dirty = draft.export()!=self.original
        except Exception as exc:
            self.message(tr("Could not make this change"),exc)
        self.render(note)

    def select(self,c):
        self.selected = c
        self.render()

    def map_finished(self, original, connector, proposal):
        if self.layout is not original:
            return
        self.selected = connector
        if proposal is not None and not self.stale:
            self.layout = proposal
            self.dirty = proposal.export() != self.original
        self.render()

    def render(self,note=None):
        for side in [self.left,self.right]:
            for child in side.get_children():
                side.remove(child)
        d,c = self.layout,self.selected
        g = d.group(c)
        pack(self.left,label(tr("Devices  ·  {count}").format(count=len(d.modes)),"manager-title"))
        for key in d.device_order():
            group = d.group(key)
            b = style(Gtk.Button(),"device")
            if key==c:
                style(b,"active-device")
            inner = box(True,4)
            b.add(inner)
            pack(inner,label(d.name(key),"section",22))
            detail = tr("Off")
            if group:
                idx = d.groups.index(group)+1
                detail = tr("Display {index}").format(index=idx) + ("  ★" if group.primary else "")
            pack(inner,label(f"{key}   ·   {detail}","subtle",26))
            if group:
                m = d.mode(group,key)
                pack(inner,label(f"{pixels(m.size)}   {m.label}",None,27))
            b.connect("clicked",lambda _,k=key:self.select(k))
            pack(self.left,b)
        pack(self.left,button(tr("Show all modes"),self.inventory))
        pack(self.left,style(wrap(tr("★  Primary display\nDevices with the same number show the same image."),24),"subtle"))
        top = pack(self.right,box())
        pack(top,label(tr("Logical displays  ·  {count}").format(count=len(d.groups)),"manager-title"),True)
        pack(top,button(tr("Arrange in a row"),lambda:self.edit(lambda a,_:a.row())))
        if d.groups:
            try:
                display_map = DisplayMap(d, c, self.map_finished)
                pack(self.right, display_map)
                if len(d.groups) > 1:
                    tip = (tr("Drag a numbered tab to separate overlapping displays.")
                           if display_map.view.conflicts else
                           tr("Drag displays to arrange them. Edges snap together. Esc cancels."))
                    pack(self.right, style(wrap(tip, 58), "subtle"))
            except GLib.Error:
                pack(self.right,label(tr("Install librsvg2-common to see the preview.")))
        pack(self.right,label(f"{d.name(c)}  ·  {c}","section",48))
        targets = ["off","new"] + [other for other in d.groups if other is not g]
        descriptions = [tr("Off"),tr("Separate display")]+[
            tr("Mirror display {index}  ·  {title}").format(index=d.groups.index(t)+1, title=t.title) for t in targets[2:]]
        current = int(bool(g))
        if g and len(g.outputs)>1:
            targets.append(g)
            descriptions.append(tr("Mirror group {index}  ·  {title}").format(index=d.groups.index(g)+1, title=g.title))
            current = len(targets)-1
        def assign(i):
            dest = targets[i]
            if dest is g and g:
                return
            self.edit(lambda a,_:a.assign(c,dest if isinstance(dest,str)
                                         else a.group(next(iter(dest.outputs)))))
        field(self.right,tr("Display mode"),choice(descriptions,current,assign))
        if g:
            self.settings(d,g,c)
        else:
            pack(self.right,wrap(tr("Choose “Separate display” or a mirror group to enable this device.")))
        valid = True
        try:
            d.validate()
        except ValueError as exc:
            valid,note = False,str(exc)
        if self.stale:
            note = tr("GNOME detected a change. Reload the display settings.")
        self.apply.set_sensitive(valid and self.dirty and not self.stale and not self.demo)
        self.verify.set_sensitive(valid and not self.stale)
        self.save.set_sensitive(valid and not self.stale and not self.demo)
        self.info.set_text(note or (tr("Draft · Changes not applied") if self.dirty else tr("Current layout")))
        self.show_all()

    def settings(self,d,g,c):
        sizes = d.sizes(g.outputs)
        size = d.mode(g).size
        field(self.right,tr("Resolution"),choice([pixels(s) for s in sizes],sizes.index(size),
              lambda i:self.edit(lambda a,t:a.resolution(t,sizes[i]))))
        for key in g.outputs:
            opts = d.options(key,size)
            values = [m.label for m in opts]
            names = [v if values.count(v)==1 else f"{v}  ·  {m.id}" for v,m in zip(values,opts)]
            def hz(i,k=key,modes=opts):
                def change(a,t):
                    t.outputs[k] = modes[i].id
                    a.fit_scale(t)
                self.edit(change)
            field(self.right,tr("Refresh rate · {connector}").format(connector=key),choice(names,opts.index(d.mode(g,key)),hz))
        scales = d.scales(g)
        field(self.right,tr("Scale"),choice([number(s*100)+" %" for s in scales],
            scales.index(g.scale) if g.scale in scales else -1,
            lambda i:self.edit(lambda a,t:setattr(t,"scale",scales[i]))))
        field(self.right,tr("Orientation"),choice(ROTATIONS,g.rotation,
            lambda i:self.edit(lambda a,t:setattr(t,"rotation",i))))
        line = pack(self.right,box())
        pack(line,button(f"Position  ({g.x}, {g.y}) …",self.position),True)
        main = pack(line,button(tr("★  Primary display") if g.primary else tr("Set as primary"),
                              lambda:self.edit(lambda a,t:a.primary(t))),True)
        main.set_sensitive(not g.primary)
        if len(g.outputs)>1:
            pack(self.right,style(wrap(tr("Resolution and scale are shared. Choose a refresh rate for each device.")),"subtle"))

    def dialog(self,title):
        dialog = Gtk.Dialog(title=title,transient_for=self,modal=True)
        area = dialog.get_content_area()
        area.set_border_width(16)
        area.set_spacing(10)
        return dialog,area

    def position(self):
        d = self.layout
        g = d.group(self.selected)
        dialog,area = self.dialog(tr("Move display"))
        others = [t for t in d.groups if t is not g]
        x,y = [Gtk.SpinButton.new_with_range(-100000,100000,1) for _ in range(2)]
        if others:
            target = field(area,tr("Relative to"),choice([t.title for t in others],0))
            line = pack(area,box())
            def align(i):
                t = others[target.get_active()]
                w,h = d.dimensions(g)
                u,v = d.dimensions(t)
                x.set_value([t.x-w,t.x+u,t.x,t.x][i])
                y.set_value([t.y,t.y,t.y-h,t.y+v][i])
            for i,name in enumerate([tr("Left"),tr("Right"),tr("Above"),tr("Below")]):
                pack(line,button(name,lambda n=i:align(n)),True)
        x.set_value(g.x)
        y.set_value(g.y)
        field(area,"X",x)
        field(area,"Y",y)
        pack(area,wrap(tr("Adjacent displays must touch along an edge. Coordinates will shift automatically to remove negative values.")))
        dialog.add_button(tr("Cancel"),Gtk.ResponseType.CANCEL)
        dialog.add_button(tr("Move"),Gtk.ResponseType.OK)
        dialog.show_all()
        if dialog.run()==Gtk.ResponseType.OK and self.layout is d:
            def move(a,t):
                t.x,t.y = x.get_value_as_int(),y.get_value_as_int()
            self.edit(move,False)
        dialog.destroy()

    def inventory(self):
        d,c = self.layout,self.selected
        dialog,area = self.dialog(tr("All modes · ")+c)
        dialog.set_default_size(790,500)
        pack(area,label(d.name(c)+"  ·  "+c,"manager-title"))
        pack(area,wrap(tr("These are all modes GNOME reports for this device. The check uses your draft and selects a refresh rate for each mirrored device when the resolution changes. It leaves your displays unchanged."),85))
        store = Gtk.ListStore(str,str,str,str,str,str)
        view = Gtk.TreeView(model=store)
        for col,name in enumerate([tr("Resolution"),tr("Refresh rate"),"GNOME",tr("Scale"),tr("Draft"),tr("Mode ID")]):
            column = Gtk.TreeViewColumn(name,Gtk.CellRendererText(xpad=7,ypad=5),text=col)
            column.set_resizable(True)
            view.append_column(column)
        scroll = pack(area,Gtk.ScrolledWindow(),True)
        scroll.set_min_content_height(220)
        scroll.add(view)
        modes = d.options(c)
        g = d.group(c)
        common = d.sizes(g.outputs) if g else []
        for m in modes:
            flags = [s for s,ok in ((tr("Active"),m.current),(tr("Preferred"),m.preferred)) if ok]
            store.append([pixels(m.size),m.label,", ".join(flags),
                          " / ".join(number(s*100)+" %" for s in m.scales),
                          tr("Off") if not g else (tr("Unchecked") if m.size in common else tr("Not shared")),m.id])
        status = pack(area,wrap(tr("Select a row to use that mode in your draft.") if g
                                else tr("Enable this device in your draft to check its modes."),85))
        def candidate(index):
            require(self.layout is d and not self.stale,tr("The layout changed. Reload the display settings."))
            a = d.copy()
            t = a.group(c)
            m = modes[index]
            require(m.size in common, tr("At least one device in this group lacks this resolution."))
            t.outputs[c] = m.id
            a.resolution(t,m.size)
            if d.in_row():
                a.row()
            a.normalize()
            return a
        results = {}
        def selected(*_):
            model,it = view.get_selection().get_selected()
            if it is not None:
                idx = model.get_path(it).get_indices()[0]
                status.set_text(results.get(idx,modes[idx].id))
                take.set_sensitive(bool(g and modes[idx].size in common))
        def scan():
            test.set_sensitive(False)
            work = iter(range(len(modes)))
            def step():
                if self.layout is not d or self.stale:
                    status.set_text(tr("Session changed. Reload the display settings."))
                    return False
                i = next(work,None)
                if i is None:
                    status.set_text(tr("Check complete. Select a row for details. A successful check cannot guarantee a stable signal."))
                    selected()
                    return False
                if modes[i].size in common:
                    try:
                        a = candidate(i)
                        self.backend.check(a)
                        store[i][4] = tr("Accepted")
                        t = a.group(c)
                        results[i] = " · ".join(f"{key}  {a.mode(t,key).label}" for key in t.outputs)
                        results[i] += " · "+number(t.scale*100)+" %"
                    except ValueError as exc:
                        store[i][4] = tr("Check layout")
                        results[i] = str(exc)
                    except GLib.Error as exc:
                        rejected = exc.matches(Gio.dbus_error_quark(), Gio.DBusError.INVALID_ARGS)
                        store[i][4] = tr("Rejected") if rejected else tr("Check failed")
                        results[i] = str(exc)
                        if not rejected:
                            status.set_text(str(exc))
                            return False
                status.set_text(tr("Checking {index} of {count} …").format(index=i+1, count=len(modes)))
                return True
            tasks.append(GLib.timeout_add(45,step))
        tasks = []
        test = pack(area,button(tr("Check modes with GNOME"),scan))
        test.set_sensitive(bool(g and self.backend and not self.stale))
        dialog.add_button(tr("Close"),Gtk.ResponseType.CANCEL)
        take = dialog.add_button(tr("Use in draft"),Gtk.ResponseType.OK)
        take.set_sensitive(False)
        view.get_selection().connect("changed",selected)
        dialog.show_all()
        result = dialog.run()
        for task in tasks:
            if GLib.MainContext.default().find_source_by_id(task):
                GLib.source_remove(task)
        if result==Gtk.ResponseType.OK:
            model,it = view.get_selection().get_selected()
            if it is not None:
                try:
                    self.layout = candidate(model.get_path(it).get_indices()[0])
                    self.dirty = self.layout.export()!=self.original
                    self.render()
                except Exception as exc:
                    self.message(tr("Mode unavailable"),exc)
        dialog.destroy()

    def profiles(self):
        if self.demo:
            return
        files = sorted(path for path in self.folder.glob("*.json") if path.is_file())
        if not files:
            self.message(
                tr("No saved profiles"),
                tr("Use “Save profile” to save your current layout."),
            )
            return
        dialog, area = self.dialog(tr("Display profiles"))
        pack(area, wrap(tr("Loading a profile replaces your draft. Your displays change only after you click “Apply”.")))
        select = pack(area, choice([p.stem for p in files], 0))
        dialog.add_button(tr("Cancel"), Gtk.ResponseType.CANCEL)
        dialog.add_button(tr("Load draft"), Gtk.ResponseType.OK)
        dialog.show_all()
        response = dialog.run()
        index = select.get_active()
        dialog.destroy()
        if response == Gtk.ResponseType.OK and index >= 0:
            def load(layout, _):
                data = json.loads(files[index].read_text(encoding="utf-8"))
                layout.restore(data)

            self.edit(load, False)

    def save_as(self):
        dialog,area = self.dialog(tr("Save draft as a profile"))
        entry = pack(area,Gtk.Entry())
        entry.set_placeholder_text(tr("Profile name"))
        entry.set_max_length(64)
        pack(area,wrap(tr("The profile stores the connectors and attached devices. Your displays will stay unchanged.")))
        dialog.add_button(tr("Cancel"),Gtk.ResponseType.CANCEL)
        dialog.add_button(tr("Save"),Gtk.ResponseType.OK)
        dialog.show_all()
        if dialog.run()==Gtk.ResponseType.OK:
            name = entry.get_text().strip()
            try:
                require(not self.stale,tr("Reload the display settings."))
                require("/" not in name,tr("Profile names cannot contain a slash."))
                if not (self.folder/(name+".json")).exists() or self.message(
                        tr("Replace profile?"),name,True):
                    save_profile(self.folder,name,self.layout)
                    self.info.set_text(tr("Profile saved · ")+name)
            except Exception as exc:
                self.message(tr("Could not save profile"),exc)
        dialog.destroy()

    def check(self,apply=False):
        d = self.layout
        if self.demo:
            d.validate()
            self.info.set_text(tr("Demo · Layout passed local checks. GNOME was not queried."))
            return
        if apply and not self.message(tr("Apply display settings?"),
                d.summary()+tr("\n\nConfirm in GNOME only if all displays look right. Otherwise, wait for the previous settings to return."),True):
            return
        try:
            require(self.layout is d and not self.stale and self.backend.read().serial==d.serial,
                    tr("The session changed. Reload the display settings."))
            self.backend.check(d,apply)
            if apply:
                self.dirty = False
                self.load(tr("Confirm in GNOME if all displays look right."))
            else:
                self.info.set_text(tr("GNOME accepted the draft. The video signal is untested."))
        except Exception as exc:
            self.message(tr("Could not apply or read display settings") if apply else tr("Could not check the layout"),exc)


def start(demo=None):
    if not Gtk.init_check(None)[0]:
        raise ValueError(tr("No graphical session found."))
    css = Gtk.CssProvider()
    css.load_from_data(CSS)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),css,
                                            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    try:
        win = Window(None if demo else Mutter(),demo)
    except Exception as exc:
        msg = Gtk.MessageDialog(message_type=Gtk.MessageType.ERROR,buttons=Gtk.ButtonsType.NONE,
                                text=tr("Monitor Manager could not start"))
        msg.add_button(tr("Close"), Gtk.ResponseType.CLOSE)
        msg.format_secondary_text(tr("Open the app in your GNOME session.\n\n")+str(exc))
        msg.run()
        msg.destroy()
        return
    win.show_all()
    Gtk.main()
