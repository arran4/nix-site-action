import json
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from generate import generate

class CatalogueTest(unittest.TestCase):
    def test_platform_versions_links_and_escaping(self):
        meta = {"version": "1.2", "description": "<script>alert(1)</script>",
                "homepage": ["javascript:alert(1)", "https://example.org/"], "licenses": ["MIT"]}
        data = {"x86_64-linux": {"example": meta},
                "aarch64-linux": {"example": {**meta, "version": "1.3"}, "arm-only": meta}}
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            generate(data, out, "owner/repo", "a" * 40)
            catalogue = json.loads((out / "packages.json").read_text())
            self.assertEqual([p["name"] for p in catalogue], ["arm-only", "example"])
            self.assertEqual(catalogue[1]["systems"]["aarch64-linux"]["version"], "1.3")
            page = (out / "packages/example/index.html").read_text()
            self.assertIn("&lt;script&gt;", page)
            self.assertNotIn("javascript:", page)
            self.assertIn("https://example.org/", page)
            self.assertIn('href="../../"', page)
            self.assertIn("nix profile install", page)
            self.assertIn("git checkout --detach " + "a" * 40, page)
            self.assertIn("/blob/" + "a" * 40 + "/packages/example/default.nix", page)
            self.assertIn("/tree/" + "a" * 40, page)
            self.assertNotIn("/blob/main/", page)
            for rendered in out.rglob("*.html"):
                with self.subTest(page=rendered):
                    content = rendered.read_text()
                    self.assertIn('href="https://github.com/arran4/nix-site-action/blob/HEAD/site/generate.py"', content)
                    self.assertIn('href="https://github.com/arran4/nix-site-action#usage"', content)
                    self.assertIn('href="https://github.com/owner/repo/tree/' + "a" * 40 + '"', content)
            self.assertTrue((out / ".nojekyll").exists())
            self.assertIn('href="sitemap.xml"', (out / "index.html").read_text())
            self.assertIn('href="packages/example/"', (out / "index.html").read_text())
            self.assertEqual(len(ET.parse(out / "sitemap.xml").getroot()), 3)

    def test_broken_unsupported_and_provenance(self):
        meta = {"version": "1.0", "description": "Example", "homepage": "",
                "licenses": ["GPL-3.0-only"], "sourceProvenance": ["binaryNativeCode"],
                "available": True, "broken": True}
        data = {"x86_64-linux": {"demo": meta},
                "aarch64-linux": {"demo": {**meta, "available": False, "broken": False}}}
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            generate(data, out, "owner/repo", "a" * 40)
            page = (out / "packages/demo/index.html").read_text()
            self.assertIn("binaryNativeCode", page)
            self.assertIn("GPL-3.0-only", page)
            self.assertIn("Broken", page)
            self.assertIn("Unsupported", page)
            self.assertNotIn("nix profile install", page)
            catalogue = json.loads((out / "packages.json").read_text())
            self.assertTrue(catalogue[0]["systems"]["x86_64-linux"]["broken"])
            self.assertFalse(catalogue[0]["systems"]["aarch64-linux"]["available"])

    def test_rejects_invalid_revision(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                generate({}, Path(tmp), "owner/repo", "main")

    def test_rejects_unsafe_attribute(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                generate({"x86_64-linux": {"../escape": {}}}, Path(tmp), "owner/repo", "a" * 40)

if __name__ == "__main__":
    unittest.main()
