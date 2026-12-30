import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import discovery
import evidence
import posts


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    @patch.dict(os.environ, BRAVE_SEARCH_API_KEY="test-key")
    @patch("discovery.build_opener")
    def test_web_results_round_trip(self, build):
        link = "https://www.reddit.com/r/example/comments/12"
        item = {"url": link, "description": "not a quote"}
        opened = build.return_value.open
        opened.return_value = io.BytesIO(json.dumps({"web": {"results": [item, item]}}).encode())
        links = discovery.search("brave", "site:reddit.com a & b", 3)
        request = opened.call_args.args[0]
        self.assertIn("a+%26+b", request.full_url)
        self.assertNotIn("test-key", request.full_url)
        self.assertIn("test-key", request.headers.values())
        path = self.root / "links.csv"
        with evidence.private_open(path) as dest:
            discovery.write_candidates(dest, links, posts.FIELDS)
        post, = posts.read_posts(path, [])
        self.assertEqual(post["url"], link)
        self.assertFalse(post["quote"])
        with self.assertRaises(ValueError):
            evidence.export([post], self.root / "drafts")

    @patch("discovery.build_opener")
    def test_hn_and_failures(self, build):
        opened = build.return_value.open
        opened.return_value = io.BytesIO(b'{"hits":[{"objectID":"42"}]}')
        self.assertEqual(discovery.search("hn", "example", 1),
                         ["https://news.ycombinator.com/item?id=42"])
        opened.side_effect = HTTPError("url", 429, "rate limit", {}, io.BytesIO())
        with self.assertRaises(OSError):
            discovery.search("hn", "example", 1)
        with patch.dict(os.environ, BRAVE_SEARCH_API_KEY=""):
            with self.assertRaises(ValueError):
                discovery.search("brave", "term", 1)

    def test_archive(self):
        source = self.root / "capture.png"
        source.write_bytes(b"\x89PNG\r\n\x1a\nexample")
        folder = self.root / "files"
        name = evidence.archive(source, folder)
        self.assertEqual(name, evidence.archive(source, folder))
        self.assertEqual(evidence.verify([{"attachment": name}], folder), 1)
        (folder / name).write_bytes(b"modified")
        for reference in (name, "../capture.png"):
            with self.assertRaises(ValueError):
                evidence.verify([{"attachment": reference}], folder)
        with self.assertRaises(ValueError):
            evidence.archive(source, folder)

    def test_duplicate_and_draft_privacy(self):
        row = dict(url="https://www.reddit.com/post", quote="original", reason="reason",
                   captured_at="", attachment="private.png")
        rows = [row, dict(row, url="https://reddit.com/post"), dict(row, quote="edit"),
                dict(row, url="https://bsky.app/post"), dict(row, reason="")]
        evidence.annotate(rows)
        self.assertEqual(rows[1]["duplicate_of"], 1)
        self.assertNotIn("duplicate_of", rows[2])
        folder = self.root / "requests"
        evidence.export(rows, folder)
        manifest = json.loads((folder / "private.json").read_text())
        self.assertEqual(manifest["skipped"], 1)
        self.assertEqual(len(manifest["drafts"]), 4)
        self.assertIn("bsky.social", manifest["drafts"][-1]["guide"])
        self.assertNotIn("private.png", (folder / "001-reddit.com.txt").read_text())
        with self.assertRaises(FileExistsError):
            evidence.export(rows, folder)
