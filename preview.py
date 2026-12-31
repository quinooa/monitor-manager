"""Logical desktop geometry, drop targets and SVG rendering for GTK."""
from dataclasses import dataclass
from xml.sax.saxutils import escape

from monitors import pixels


@dataclass(frozen=True)
class Rect:
    x: float
    y: float
    w: float
    h: float

    @property
    def right(self):
        return self.x + self.w

    @property
    def bottom(self):
        return self.y + self.h

    def contains(self, x, y):
        return self.x <= x < self.right and self.y <= y < self.bottom

    def overlaps(self, other):
        return (max(self.x, other.x) < min(self.right, other.right)
                and max(self.y, other.y) < min(self.bottom, other.bottom))

    def touches(self, other):
        dx = min(self.right, other.right) - max(self.x, other.x)
        dy = min(self.bottom, other.bottom) - max(self.y, other.y)
        return (dx == 0 and dy > 0) or (dy == 0 and dx > 0)


def rectangles(layout):
    return [Rect(g.x, g.y, *layout.dimensions(g)) for g in layout.groups]


def _components(rects):
    """Connected components of the stationary displays."""
    pending = set(range(len(rects)))
    while pending:
        stack = [pending.pop()]
        component = []
        while stack:
            rect = rects[stack.pop()]
            component.append(rect)
            neighbors = {i for i in pending if rect.touches(rects[i])}
            pending.difference_update(neighbors)
            stack.extend(neighbors)
        yield component


def _parallel(start, length, edge, extent, tolerance):
    # Keep a usable shared edge and align matching tops, centers or bottoms.
    margin = max(1, min(length, extent) // 6)
    lower = edge - length + margin
    upper = edge + extent - margin
    aligned = [edge, edge + extent - length, edge + (extent - length) // 2]
    near = min(aligned, key=lambda p: abs(start - p))
    yield near if abs(start - near) <= tolerance else min(upper, max(lower, start))
    yield from aligned


def _snap(fixed, x, y, w, h, tolerance):
    candidates = set()
    for r in fixed:
        for v in _parallel(y, h, r.y, r.h, tolerance):
            candidates.update(((r.x - w, v), (r.right, v)))
        for u in _parallel(x, w, r.x, r.w, tolerance):
            candidates.update(((u, r.y - h), (u, r.bottom)))
    components = list(_components(fixed))

    def ranked():
        for u, v in candidates:
            box = Rect(u, v, w, h)
            if any(box.overlaps(r) for r in fixed):
                continue
            attached = sum(any(box.touches(r) for r in part) for part in components)
            yield (-attached, (x - u) ** 2 + (y - v) ** 2, u, v)

    return min(ranked())[2:]


def _strip(rects, axis):
    """Detect an unbroken row or column regardless of display numbers."""
    ordered = sorted(range(len(rects)), key=lambda i: rects[i].y if axis else rects[i].x)
    first = rects[ordered[0]]
    if any((r.x != first.x if axis else r.y != first.y) for r in rects):
        return None
    for i, j in zip(ordered, ordered[1:]):
        a, b = rects[i], rects[j]
        if (a.bottom != b.y if axis else a.right != b.x):
            return None
    return ordered


def _pack(layout, indices, axis, origin):
    for i in indices:
        group = layout.groups[i]
        if axis:
            group.y = origin
        else:
            group.x = origin
        origin += layout.dimensions(group)[axis]


def drop_layout(layout, index, x, y, tolerance):
    """Place a whole logical display. Input is a desired logical top-left."""
    draft = layout.copy()
    if len(draft.groups) < 2:
        return draft
    x, y = round(x), round(y)
    rects = rectangles(draft)
    moving = rects[index]
    for axis in (0, 1):
        order = _strip(rects, axis)
        if not order:
            continue
        along = (y - moving.y) if axis else (x - moving.x)
        across = (x - moving.x) if axis else (y - moving.y)
        depth = moving.w if axis else moving.h
        if abs(across) <= min(depth * 0.38, max(tolerance, abs(along) * 0.42)):
            def center(i):
                box = rects[i]
                pos = (box.y + box.h / 2) if axis else (box.x + box.w / 2)
                return pos + (along if i == index else 0)

            order.sort(key=lambda i: (center(i), along if i == index else 0))
            _pack(draft, order, axis, 0)
            draft.normalize()
            return draft
        if index not in (order[0], order[-1]):
            # Close the hole when moving the middle of a strip off its axis.
            _pack(draft, [i for i in order if i != index], axis, 0)
        break

    fixed = [r for i, r in enumerate(rectangles(draft)) if i != index]
    group = draft.groups[index]
    group.x, group.y = _snap(fixed, x, y, moving.w, moving.h, tolerance)
    draft.normalize()
    return draft


class Preview:
    """The same geometry drives display drawing and pointer hit testing."""

    def __init__(self, layout, selected, width=476, height=206):
        self.layout = layout
        self.width, self.height = width, height
        logical = rectangles(layout)
        self.active = next((i for i, g in enumerate(layout.groups)
                            if selected in g.outputs), None)
        self.order = sorted(range(len(logical)), key=lambda i: i == self.active)
        self.conflicts = {i for i, r in enumerate(logical)
                          if any(j != i and r.overlaps(s) for j, s in enumerate(logical))}
        self.labels = [pixels(layout.mode(g).size) for g in layout.groups]
        self.tabs = {}
        if not logical:
            self.boxes = []
            self.factor = 1.0
            return
        left = min(r.x for r in logical)
        upper = min(r.y for r in logical)
        w = max(r.right for r in logical) - left
        h = max(r.bottom for r in logical) - upper

        # Give every hidden or very small display its own full-size drag handle.
        def fit(top):
            return min((width - 52) / max(1, w), (height - top - 42) / max(1, h))

        handles = set(self.conflicts)
        if any(r.w * fit(0) < 70 or r.h * fit(0) < 39 for r in logical):
            self.factor = fit(40)
        else:
            self.factor = fit(40 if handles else 0)
        handles.update(i for i, r in enumerate(logical)
                       if r.w * self.factor < 70 or r.h * self.factor < 39)
        if handles:
            count = len(handles)
            cols = min(count, max(1, (width - 16) // 142))
            tab_width = min(153, (width - 16) / cols)
            left_margin = (width - tab_width * cols) / 2
            for k, i in enumerate(sorted(handles)):
                self.tabs[i] = Rect(left_margin + (k % cols) * tab_width + 2,
                                    9 + (k // cols) * 31, tab_width - 4, 26)
            self.height += ((count - 1) // cols) * 31
        top = max((r.bottom + 5 for r in self.tabs.values()), default=0)
        self.ox = (width - w * self.factor) / 2 - left * self.factor
        self.oy = (self.height + top - h * self.factor) / 2 - upper * self.factor
        self.boxes = [Rect(self.ox + r.x * self.factor, self.oy + r.y * self.factor,
                           r.w * self.factor, r.h * self.factor) for r in logical]

    def hit(self, x, y):
        for i, rect in self.tabs.items():
            if rect.contains(x, y):
                return i
        for i in reversed(self.order):
            if self.boxes[i].contains(x, y):
                return i
        return None

    def svg(self, dragging=False):
        parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.width}" height="{self.height}">',
            '<defs><pattern id="grid" width="14" height="14" patternUnits="userSpaceOnUse">'
            '<circle cx="7" cy="7" r=".85" fill="#454058"/></pattern></defs>',
            '<rect width="100%" height="100%" rx="12" fill="#201e34"/>',
            '<rect width="100%" height="100%" rx="12" fill="url(#grid)"/>'
        ]

        def panel(r, fill, stroke="none", offset=0, opacity=1, inset=2):
            parts.append(
                f'<rect x="{r.x+inset+offset}" y="{r.y+inset+offset}" '
                f'width="{max(1,r.w-inset*2)}" height="{max(1,r.h-inset*2)}" '
                f'rx="6" fill="{fill}" stroke="{stroke}" stroke-width="1.5" opacity="{opacity}"/>'
            )

        def text(x, y, value, size, weight=400):
            parts.append(
                f'<text x="{x}" y="{y}" text-anchor="middle" fill="#fff" '
                f'font-family="sans-serif" font-size="{size}" font-weight="{weight}">'
                f'{escape(value)}</text>'
            )

        for i in self.order:
            r = self.boxes[i]
            group = self.layout.groups[i]
            active = self.active == i
            mirror = len(group.outputs) > 1
            overlap = i in self.conflicts
            if mirror or overlap:
                panel(r, "#090817", offset=11, opacity=0.85)
                panel(r, "#383455", "#ffcb81" if overlap else "#a5a0d4", offset=7)
            else:
                panel(r, "#090817", offset=4, opacity=0.8)
            stroke = "#ffca78" if overlap else ("#ffae79" if active else "#7773a2")
            if dragging and active:
                stroke = "#ffffff"
            panel(r, "#bd4516" if active else "#49456f", stroke)
            if r.w < 15 or r.h < 15:
                continue
            cx, cy = r.x + r.w / 2, r.y + r.h / 2
            title = str(i+1) + (" ★" if group.primary and r.w >= 44 else "")
            if mirror and r.w >= 85:
                title += f"  ×{len(group.outputs)}"
            detail = r.w >= 70 and r.h >= 39
            size = min(21, max(12, r.h * 0.27))
            text(cx, cy - 1 if detail else cy + 5, title, size, 600)
            if detail:
                text(cx, cy + min(18, r.h * 0.30), self.labels[i], min(12, r.w / 8.2))
        for i, r in self.tabs.items():
            border = "#ffca78" if i in self.conflicts else "#a5a0d4"
            panel(r, "#aa4017" if self.active == i else "#484467", border, inset=1)
            title = str(i+1) + (" ★" if self.layout.groups[i].primary else "")
            text(r.x + 22, r.y + 17, title, 13, 700)
            text(r.x + r.w/2 + 15, r.y + 17, self.labels[i], 11)
        return "".join(parts) + "</svg>"
