"""Language checks without access to the GNOME display service."""
import ast
import json
import os
from pathlib import Path
import string
import subprocess
import sys
import unittest

from i18n import GERMAN, choose_language

HERE = Path(__file__).resolve().parent


def run_app(*args, **settings):
    env = os.environ.copy()
    for key in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        env.pop(key, None)
    env.update(settings)
    return subprocess.check_output([sys.executable, "-B", *args], cwd=HERE,
                                   text=True, encoding="utf-8", env=env)


class LanguageTests(unittest.TestCase):
    def test_priority(self):
        self.assertEqual(choose_language(["de_AT.UTF-8", "en"]), "de")
        self.assertEqual(choose_language(["en-GB", "de"]), "en")
        self.assertEqual(choose_language(["fr", "de_CH"]), "de")
        self.assertEqual(choose_language(["nl", "C"]), "en")

    def test_translations(self):
        keys = set()
        for filename in ["bildschirmmanager.py", "monitore.py", "oberflaeche.py"]:
            tree = ast.parse((HERE / filename).read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "tr":
                    keys.add(ast.literal_eval(node.args[0]))
        self.assertEqual(keys, set(GERMAN))
        def fields(text):
            return sorted(k for _, k, _, _ in string.Formatter().parse(text) if k)
        for key in keys:
            self.assertTrue(GERMAN[key])
            self.assertEqual(fields(key), fields(GERMAN[key]), key)

    def test_language_environment(self):
        app = "bildschirmmanager.py"
        de = run_app(app, "--demo", "modi", LANG="de_DE.UTF-8")
        en = run_app(app, "--demo", "modes", LANG="en_US.UTF-8")
        self.assertIn("Hauptanzeige", de)
        self.assertIn("59,94 Hz", de)
        self.assertIn("Primary display", en)
        self.assertIn("59.94 Hz", en)
        self.assertEqual(en, run_app(app, "--demo", "modi", LANG="de_DE.UTF-8", LANGUAGE="en:de"))
        self.assertEqual(de, run_app(app, "--demo", "modes", LANG="en_US.UTF-8", LC_MESSAGES="de_AT.UTF-8"))
        self.assertEqual(en, run_app(app, "--demo", "modes", LANG="de_DE.UTF-8", LC_ALL="C.UTF-8"))
        self.assertEqual(en, run_app(app, "--demo", "modes", LANG="fr_FR.UTF-8"))

    def test_profile_language_independent(self):
        code = ("from bildschirmmanager import demo; import json; "
                "d=demo(); d.assign('SIM-B', d.group('SIM-A')); print(json.dumps(d.export()))")
        self.assertEqual(json.loads(run_app("-c", code, LANGUAGE="en")),
                         json.loads(run_app("-c", code, LANGUAGE="de")))
