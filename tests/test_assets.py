"""Check the same manifest command that preview and CI use."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class AssetVersionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.script = root / "scripts/update_assets.py"
        self.manifest = root / "_data/assets.json"
        self.entry = root / "assets/css/main.scss"
        self.partial = root / "_sass/layout/_profile.scss"
        self.js = root / "assets/js/site.js"
        for path in (self.script, self.manifest, self.entry, self.partial, self.js):
            path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(Path(__file__).resolve().parents[1] / "scripts/update_assets.py", self.script)
        self.entry.write_text('@import "layout/profile";')
        self.partial.write_text("body { color: black; }")
        self.js.write_text("")

    def refresh(self):
        subprocess.run([sys.executable, self.script], check=True, capture_output=True)
        return json.loads(self.manifest.read_text())

    def test_style_sources_and_script_are_versioned_independently(self):
        before = self.refresh()
        for path in (self.partial, self.entry):
            path.write_text(path.read_text() + "p { margin: 0; }")
            after = self.refresh()
            self.assertNotEqual(before["css"], after["css"])
            self.assertEqual(before["js"], after["js"])
            before = after
        self.js.write_text("void 0;")
        after = self.refresh()
        self.assertEqual(before["css"], after["css"])
        self.assertNotEqual(before["js"], after["js"])

    def test_check_rejects_stale_partial_without_writing(self):
        self.refresh()
        check = [sys.executable, self.script, "--check"]
        subprocess.run(check, check=True, capture_output=True)
        original = self.manifest.read_bytes()
        self.partial.write_text("body { color: teal; }")
        result = subprocess.run(check, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"Stale asset versions", result.stderr)
        self.assertEqual(original, self.manifest.read_bytes())
