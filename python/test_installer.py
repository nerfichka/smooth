import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import tomllib
import unittest

from new_island import parse_group

ROOT = Path(__file__).resolve().parents[1]


class InstallerTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(prefix="smooth islands ")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.folder = self.home / "plugins" / "demo"
        self.script = self.folder / "main.py"
        self.manifest = self.folder / "plugin.toml"
        self.sdk = self.folder / "smooth_plugin.py"

    def invoke(self, *args, ok=True):
        result = subprocess.run([sys.executable, "-B", "-S", "new_island.py", "demo", *args],
                                cwd=ROOT, env=dict(os.environ, SMOOTH_HOME=str(self.home)),
                                capture_output=True, timeout=30)
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        return result

    def test_reinstall_does_not_execute_or_replace_code(self):
        self.invoke("monitor.py")
        self.script.write_text("raise RuntimeError('unexpected execution')", encoding="utf-8")
        self.sdk.write_bytes(b"# local\n")
        before = self.manifest.read_bytes()
        self.invoke()
        self.assertEqual(self.manifest.read_bytes(), before)
        self.assertEqual(self.sdk.read_bytes(), b"# local\n")
        self.assertIn("RuntimeError", self.script.read_text())

    def test_update_preserves_header_and_uses_installed_file(self):
        self.invoke("monitor.py")
        header = '# custom\nabout = "Mine"\ncommand = ["D:/my python/python.exe", "-B", "main.py"]\n'
        self.manifest.write_text(header + '[[islands]]\nid="old"\nname="Old"\nevery=0\n')
        self.invoke("--update")
        updated = self.manifest.read_text(encoding="utf-8")
        self.assertTrue(updated.startswith(header))
        self.assertEqual(len(tomllib.loads(updated)["islands"]), 5)
        self.assertTrue(self.manifest.with_suffix(".toml.bak").exists())

    def test_invalid_stdout_cannot_replace_files(self):
        self.invoke("monitor.py")
        self.script.write_bytes(b'print("debug")\n' + self.script.read_bytes())
        self.sdk.write_bytes(b"# custom\n")
        before = self.manifest.read_bytes()
        failure = self.invoke("--update-sdk", ok=False)
        self.assertIn(b"stderr", failure.stderr)
        self.assertEqual(self.manifest.read_bytes(), before)
        self.assertEqual(self.sdk.read_bytes(), b"# custom\n")

    def test_invalid_members(self):
        top = "command=['python.exe']\n"
        row = "[[islands]]\nid='a'\nname='A'\n"
        for body in (row * 2, row + "every=-1", row + "every=true", row + "every=86401", ""):
            with self.assertRaises(ValueError):
                parse_group(top + body)

    def test_starter_click(self):
        result = subprocess.run([sys.executable, "-B", "-S", "starter.py"], cwd=ROOT / "python",
                                input=b'{"click":""}\n', capture_output=True, timeout=10, check=True)
        self.assertEqual([json.loads(line)["text"] for line in result.stdout.splitlines()], ["0", "1"])
