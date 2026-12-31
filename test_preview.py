"""Regression tests for the map and layout editor."""
from unittest import TestCase
from xml.etree import ElementTree

from bildschirmmanager import demo
from monitore import Layout, Problem
from preview import Preview, drop_layout


def three_outputs():
    monitors, logical = [], []
    for c, width, height, x, scale in (
        ("A", 1920, 1080, 0, 1.0),
        ("C", 2400, 1350, 1920, 1.25),
        ("B", 1920, 1080, 384, 1.25),
    ):
        spec = (c, "Simulation", c, "")
        mode = ("test", width, height, 60., 1., [1., 1.25], {"is-current": True})
        monitors.append((spec, [mode], {}))
        logical.append((x, 0, scale, 0, c == "C", [spec], {}))
    return Layout((1, monitors, logical, {"layout-mode": 1}))


class PreviewTests(TestCase):
    def test_scale_does_not_change_pixel_label(self):
        layout = three_outputs()
        self.assertEqual(layout.dimensions(layout.group("B")), (1536, 864))
        view = Preview(layout, "C")
        self.assertEqual(view.labels, ["1920 × 1080", "1920 × 1080", "2400 × 1350"])
        svg = view.svg()
        ElementTree.fromstring(svg)
        self.assertNotIn("1536 × 864", svg)
        self.assertIn("2400 × 1350", svg)
        self.assertAlmostEqual(view.boxes[1].w / view.boxes[0].w, 0.8)

    def test_rotation_and_physical_coordinates(self):
        layout = three_outputs()
        layout.props["layout-mode"] = 2
        layout.group("B").rotation = 1
        view = Preview(layout, "B")
        self.assertEqual(layout.dimensions(layout.group("B")), (1080, 1920))
        self.assertEqual(view.labels[1], "1920 × 1080")
        self.assertLess(view.boxes[1].w, view.boxes[1].h)

    def test_order_and_disabled_outputs(self):
        layout = three_outputs()
        self.assertEqual(layout.device_order(), ["A", "B", "C"])
        layout.assign("B", "off")
        self.assertEqual(layout.device_order(), ["A", "C", "B"])
        layout.validate()

    def test_stacked_hit_targets(self):
        layout = three_outputs()
        for g in layout.groups:
            g.x = 0
            g.scale = 1
        for index, key in enumerate("ABC"):
            view = Preview(layout, key)
            self.assertEqual(view.conflicts, {0, 1, 2})
            box = view.boxes[0]
            self.assertEqual(view.hit(box.x + 10, box.y + 10), index)
            for i, tab in view.tabs.items():
                self.assertEqual(view.hit(tab.x + 8, tab.y + 8), i)
            self.assertIsNone(view.hit(0, 0))

    def test_drag_out_of_overlap(self):
        layout = three_outputs()
        with self.assertRaises(Problem):
            layout.validate()
        result = drop_layout(layout, 1, -1400, 22, 75)
        result.validate()
        self.assertTrue(result.in_row())
        self.assertEqual(result.group("B").x, 0)
        self.assertEqual(result.group("A").x, 1536)
        self.assertEqual(result.device_order(), ["A", "B", "C"])
        self.assertEqual(layout.group("B").x, 384)
        self.assertFalse(Preview(result, "B").conflicts)

    def test_reorder_and_reflow(self):
        layout = three_outputs()
        layout.row()
        draft = drop_layout(layout, 1, 5500, 10, 70)
        draft.validate()
        self.assertEqual(draft.device_order(), ["A", "B", "C"])
        self.assertTrue(draft.in_row())
        self.assertGreater(draft.group("B").x, draft.group("C").x)
        draft.group("A").scale = 1.25
        draft.row()
        self.assertEqual(draft.group("C").x, 1536)
        self.assertTrue(draft.group("C").primary)
        draft.validate()

    def test_move_middle_above_and_below(self):
        layout = three_outputs()
        layout.row()
        for target in (-900, 1180):
            result = drop_layout(layout, 1, 50, target, 65)
            result.validate()
            self.assertEqual(result.group("A").x, result.group("B").x)
            self.assertEqual(result.group("C").x, 1920)
            self.assertEqual(result.group("B").y, 0 if target < 0 else 1080)

    def test_single_display_and_mirror_group(self):
        layout = three_outputs()
        layout.assign("B", layout.group("A"))
        layout.validate()
        self.assertIn("×2", Preview(layout, "A").svg())
        self.assertFalse(Preview(layout, "B").conflicts)
        result = drop_layout(layout, 0, 5000, 0, 45)
        result.validate()
        self.assertIs(result.group("B"), result.group("A"))
        self.assertGreater(result.group("B").x, result.group("C").x)
        result.assign("C", "off")
        self.assertEqual(result.export(), drop_layout(result, 0, 400, 900, 45).export())

    def test_column_reorder(self):
        layout = demo()
        layout.groups[1].x = 0
        layout.groups[1].y = layout.dimensions(layout.groups[0])[1]
        result = drop_layout(layout, 1, 0, -800, 70)
        result.validate()
        self.assertEqual(result.groups[1].y, 0)
        self.assertEqual(result.groups[0].y, result.dimensions(result.groups[1])[1])

    def test_tiny_rectangles_keep_readable_labels(self):
        layout = demo()
        layout.groups[1].x = 60000
        preview = Preview(layout, "SIM-A")
        self.assertEqual(len(preview.tabs), 2)
        for label in preview.labels:
            self.assertIn(label, preview.svg())
