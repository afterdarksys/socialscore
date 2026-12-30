import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import posts


class PostTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.source = Path(tmp.name) / "posts.csv"
        self.source.write_text(
            'url,quote,captured_at,reason,attachment,private\n'
            'https://example.org/1,"Jules,\nexample",2026-01-02T03:04:00Z,Correction,a.png,secret\n'
            'https://example.org/2,,,,,Jules\n', encoding="utf-8")

    def run_cli(self, *args):
        return subprocess.run([sys.executable, posts.__file__, self.source, *args],
                              capture_output=True, text=True)

    def test_search(self):
        result = self.run_cli("--json", "-q", "absent", "-q", "JULES")
        self.assertEqual(result.returncode, 0, result.stderr)
        match, = json.loads(result.stdout)
        self.assertEqual(match["completeness"], 100)
        self.assertEqual(match["quote"], "Jules,\nexample")
        self.assertNotIn("secret", result.stdout)
        self.assertEqual(self.run_cli("-q", "absent").stdout.strip(), "No matching posts.")

    def test_draft(self):
        dest = self.source.with_suffix(".txt")
        result = self.run_cli("-q", "org/2", "-o", dest)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = dest.read_text(encoding="utf-8")
        self.assertIn("20% complete", report)
        self.assertIn("quote, captured_at, reason, attachment", report)
        self.assertNotIn("Jules", report)

    def test_protect_input(self):
        original = self.source.read_bytes()
        self.assertNotEqual(self.run_cli("-o", self.source).returncode, 0)
        self.assertEqual(self.source.read_bytes(), original)

    def test_bad_input(self):
        for data in ["quote\ntext", "url\nfile:///tmp/x",
                     "url,captured_at\nhttps://example.org,2026-01-01",
                     "url\nhttps://example.org,extra"]:
            with self.subTest(data=data):
                self.source.write_text(data)
                with self.assertRaises(ValueError):
                    list(posts.read_posts(self.source, []))
