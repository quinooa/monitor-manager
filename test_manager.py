"""Layout and D-Bus tests using synthetic display data."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from bildschirmmanager import demo
from monitore import GLib, Layout, Mode, Mutter, Problem, save_profile


class LayoutTests(unittest.TestCase):
    def setUp(self):
        self.layout = demo()
        self.a, self.b = self.layout.modes

    def test_detect(self):
        layout = self.layout
        self.assertEqual(len(layout.groups), 2)
        self.assertIsNot(layout.group(self.a), layout.group(self.b))
        self.assertEqual(layout.sizes(layout.modes), [(1600, 900), (1280, 720)])

    def test_mirror_and_split(self):
        layout = self.layout
        layout.assign(self.b, layout.group(self.a))
        layout.validate()
        group = layout.group(self.b)
        self.assertIs(group, layout.group(self.a))
        self.assertEqual(layout.mode(group).size, (1600, 900))
        self.assertEqual(layout.mode(group, self.a).hz, 75)
        self.assertEqual(layout.mode(group, self.b).hz, 59.94)
        layout.assign(self.b, "new")
        layout.validate()
        self.assertEqual(len(layout.groups), 2)

    def test_arbitrary_connector(self):
        spec = ("TEST-OUTPUT", "Example", "Display", "")
        mode = ("native", 1024, 768, 65.0, 1.0, [1.0], {"is-preferred": True})
        layout = Layout((23, [(spec, [mode], {})], [], {}))
        layout.assign(spec[0], "new")
        config = layout.variant(0).unpack()
        self.assertEqual(config[2][0][-1], [(spec[0], "native", {})])

    def test_three_way_mirror(self):
        layout = self.layout
        extra = "SIM-C"
        layout.modes[extra] = layout.modes[self.b].copy()
        layout.specs[extra] = [extra, "Demo", extra, ""]
        layout.meta[extra] = {}
        layout.assign(self.a, layout.group(self.b))
        layout.assign(extra, layout.group(self.b))
        layout.validate()
        self.assertEqual(len(layout.groups), 1)
        self.assertTrue(layout.groups[0].primary)
        self.assertEqual(set(layout.groups[0].outputs), set(layout.modes))

    def test_disable(self):
        layout = self.layout
        layout.assign(self.a, "off")
        layout.validate()
        self.assertTrue(layout.groups[0].primary)
        with self.assertRaises(Problem):
            layout.copy().assign(self.b, "off")

    def test_scale_and_transform(self):
        layout = self.layout
        group = layout.groups[0]
        group.rotation, group.scale = 1, 2.0
        self.assertEqual(layout.dimensions(group), (600, 960))
        layout.props["layout-mode"] = 2
        layout.props["supports-changing-layout-mode"] = True
        layout.meta[self.b]["is-underscanning"] = False
        layout.row()
        self.assertEqual(layout.groups[1].x, 1200)
        config = layout.variant(0).unpack()
        self.assertEqual(config[3], {"layout-mode": 2})
        self.assertIn("underscanning", config[2][1][-1][0][2])
        layout.props["global-scale-required"] = True
        with self.assertRaises(Problem):
            layout.validate()

    def test_positions(self):
        layout = self.layout
        left, right = layout.groups
        width, height = layout.dimensions(left)
        for x, y in [(10, 10), (width + 1, 0), (width, height)]:
            right.x, right.y = x, y
            with self.assertRaises(Problem):
                layout.validate()
        right.x, right.y = 120, -layout.dimensions(right)[1]
        layout.normalize()
        layout.validate()
        self.assertEqual(left.y, layout.dimensions(right)[1])

    def test_no_common_resolution(self):
        layout = self.layout
        mode = layout.mode(layout.group(self.a))
        layout.modes[self.a] = {mode.id: mode}
        with self.assertRaises(Problem):
            layout.assign(self.b, layout.group(self.a))

    def test_special_modes(self):
        layout = self.layout
        size = layout.mode(layout.group(self.b)).size
        properties = [{"refresh-rate-mode": "variable"}, {"is-interlaced": True}]
        for i, props in enumerate(properties):
            key = f"mode-{i}"
            layout.modes[self.b][key] = Mode(key, *size, 85, 1, [1], props)
        self.assertEqual(len(layout.options(self.b, size)), 4)
        self.assertFalse(layout.best(self.b, size, 85).special)

    def test_profiles(self):
        with tempfile.TemporaryDirectory() as tmp:
            layout = self.layout
            folder = Path(tmp)
            save_profile(folder, "Example", layout)
            data = json.loads((folder / "Example.json").read_text(encoding="utf-8"))
            layout.assign(self.b, "off")
            layout.restore(data)
            self.assertEqual(layout.export(), data)
            layout.specs[self.b][3] = "replacement"
            with self.assertRaises(Problem):
                layout.restore(data)
            with self.assertRaises(Problem):
                save_profile(folder, "../test", layout)

    def test_verify_first(self):
        backend = object.__new__(Mutter)
        backend.bus = Mock()
        backend.check(self.layout, True)
        params = [call.args[4].unpack() for call in backend.bus.call_sync.call_args_list]
        self.assertEqual([p[1] for p in params], [0, 2])
        self.assertEqual(params[0][2:], params[1][2:])
        backend.bus.reset_mock()
        backend.bus.call_sync.side_effect = GLib.Error("Invalid configuration")
        with self.assertRaises(GLib.Error):
            backend.check(self.layout, True)
        self.assertEqual(backend.bus.call_sync.call_count, 1)


if __name__ == "__main__":
    unittest.main()
