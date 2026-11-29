"""Tests of fetch_eval_photos.py against a local http.server thread (no internet):
  python -I -m unittest discover -s generation/tools -p "test_fetch_eval_photos.py"
Standard library only."""
from __future__ import annotations

import contextlib
import csv
import hashlib
import io
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import fetch_eval_photos as fep  # noqa: E402

JPEG = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01" + bytes(range(256)) + b"\xff\xd9"
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR" + bytes(64)
HTML = b"<html><body>not an image</body></html>"
HEADER = ["file", "dog", "url", "sourcePage", "author", "license", "sha256", "role"]
EXP04 = HERE.parent / "experiments" / "2026-11-26_exp-04" / "photos.csv"


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class Handler(BaseHTTPRequestHandler):
    bodies = {"/dog.jpg": JPEG, "/dog.png": PNG, "/page.html": HTML, "/busy.jpg": JPEG}
    hits: dict = {}
    agents: list = []

    def do_GET(self):  # noqa: N802
        Handler.hits[self.path] = Handler.hits.get(self.path, 0) + 1
        Handler.agents.append(self.headers.get("User-Agent"))
        if self.path == "/busy.jpg" and Handler.hits[self.path] == 1:
            self.send_response(429)
            self.send_header("Retry-After", "0")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        body = Handler.bodies.get(self.path)
        if body is None:
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class FetchEvalPhotosTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.base = "http://127.0.0.1:%d" % cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        Handler.hits = {}
        Handler.agents = []
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.out = self.tmp / "photos"

    def row(self, file, path, digest, license="CC0-1.0", dog="rex", role="eval"):
        return {"file": file, "dog": dog, "url": self.base + path, "sourcePage": "https://example.org/wiki/" + file,
                "author": "A. Author", "license": license, "sha256": digest, "role": role}

    def manifest(self, rows):
        path = self.tmp / "photos.csv"
        with open(path, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=HEADER)
            w.writeheader()
            w.writerows(rows)
        return path

    def run_main(self, manifest, *extra):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = fep.main(["--manifest", str(manifest), "--out", str(self.out), *extra])
        return code, out.getvalue(), err.getvalue()

    def test_downloads_verified_photos_and_writes_attribution(self):
        m = self.manifest([self.row("rex_1.jpg", "/dog.jpg", sha(JPEG)),
                           self.row("rex_2.png", "/dog.png", sha(PNG), license="CC-BY-SA-4.0")])
        code, out, err = self.run_main(m)
        self.assertEqual(code, 0, err)
        self.assertEqual((self.out / "rex_1.jpg").read_bytes(), JPEG)
        self.assertEqual((self.out / "rex_2.png").read_bytes(), PNG)
        self.assertEqual(set(Handler.agents), {"beside-eval-fetch/1.0"})
        attribution = (self.out / "ATTRIBUTION.md").read_text(encoding="utf-8")
        self.assertIn("rex_1.jpg", attribution)
        self.assertIn("A. Author", attribution)
        self.assertIn("CC-BY-SA-4.0", attribution)
        self.assertIn("https://creativecommons.org/licenses/by-sa/4.0/", attribution)
        self.assertIn("https://example.org/wiki/rex_2.png", attribution)
        self.assertEqual(list(self.out.glob("*.part")), [])

    def test_sha256_mismatch_fails_and_keeps_nothing(self):
        m = self.manifest([self.row("rex_1.jpg", "/dog.jpg", "0" * 64)])
        code, out, err = self.run_main(m)
        self.assertEqual(code, 1)
        self.assertIn("sha256", err)
        self.assertFalse((self.out / "rex_1.jpg").exists())
        self.assertEqual(list(self.out.glob("*.part")), [])
        self.assertNotIn("rex_1.jpg", (self.out / "ATTRIBUTION.md").read_text(encoding="utf-8"))

    def test_license_outside_the_list_is_refused_before_download(self):
        m = self.manifest([self.row("rex_1.jpg", "/dog.jpg", sha(JPEG), license="CC-BY-NC-4.0"),
                           self.row("rex_2.jpg", "/dog.jpg", sha(JPEG), license="")])
        code, out, err = self.run_main(m)
        self.assertEqual(code, 1)
        self.assertIn("CC-BY-NC-4.0", err)
        self.assertEqual(Handler.hits, {})
        self.assertFalse((self.out / "rex_1.jpg").exists())

    def test_path_names_are_refused_before_download(self):
        names = ["../rex.jpg", "sub/rex.jpg", "sub\\rex.jpg", "..", ".hidden.jpg", "C:rex.jpg", "NUL.jpg", "com1.png", ""]
        m = self.manifest([self.row(n, "/dog.jpg", sha(JPEG)) for n in names])
        code, out, err = self.run_main(m)
        self.assertEqual(code, 1)
        self.assertEqual(Handler.hits, {})
        self.assertFalse((self.tmp / "rex.jpg").exists())
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), ["ATTRIBUTION.md"])

    def test_url_and_source_page_must_be_http_or_https(self):
        bad_url = self.row("rex_1.jpg", "/dog.jpg", sha(JPEG))
        bad_url["url"] = "file:///etc/passwd"
        bad_page = self.row("rex_2.jpg", "/dog.jpg", sha(JPEG))
        bad_page["sourcePage"] = "javascript:alert(1)"
        code, out, err = self.run_main(self.manifest([bad_url, bad_page]))
        self.assertEqual(code, 1)
        self.assertIn("url", err)
        self.assertIn("sourcePage", err)
        self.assertEqual(Handler.hits, {})
        self.assertFalse((self.out / "rex_1.jpg").exists())
        self.assertFalse((self.out / "rex_2.jpg").exists())

    def test_second_run_skips_files_with_the_same_hash(self):
        m = self.manifest([self.row("rex_1.jpg", "/dog.jpg", sha(JPEG)), self.row("rex_2.png", "/dog.png", "")])
        self.assertEqual(self.run_main(m)[0], 0)
        Handler.hits = {}
        code, out, err = self.run_main(m)
        self.assertEqual(code, 0, err)
        self.assertEqual(Handler.hits, {})
        self.assertIn("건너뜀", out)

    def test_changed_file_on_disk_is_downloaded_again(self):
        m = self.manifest([self.row("rex_1.jpg", "/dog.jpg", sha(JPEG))])
        self.out.mkdir()
        (self.out / "rex_1.jpg").write_bytes(b"\xff\xd8\xff broken")
        code, out, err = self.run_main(m)
        self.assertEqual(code, 0, err)
        self.assertEqual((self.out / "rex_1.jpg").read_bytes(), JPEG)
        self.assertEqual(Handler.hits.get("/dog.jpg"), 1)

    def test_not_jpeg_or_png_is_refused(self):
        m = self.manifest([self.row("rex_1.jpg", "/page.html", "")])
        code, out, err = self.run_main(m)
        self.assertEqual(code, 1)
        self.assertIn("JPEG", err)
        self.assertFalse((self.out / "rex_1.jpg").exists())

    def test_empty_sha256_prints_the_hash_and_leaves_the_manifest(self):
        m = self.manifest([self.row("rex_1.jpg", "/dog.jpg", "")])
        before = m.read_bytes()
        code, out, err = self.run_main(m)
        self.assertEqual(code, 0, err)
        self.assertIn(sha(JPEG), out)
        self.assertEqual(m.read_bytes(), before)

    def test_429_waits_retry_after_then_tries_again(self):
        waits = []
        original = fep.sleep
        fep.sleep = waits.append
        self.addCleanup(setattr, fep, "sleep", original)
        code, out, err = self.run_main(self.manifest([self.row("rex_1.jpg", "/busy.jpg", sha(JPEG))]))
        self.assertEqual(code, 0, err)
        self.assertEqual(waits, [0.0])
        self.assertEqual(Handler.hits["/busy.jpg"], 2)
        self.assertEqual((self.out / "rex_1.jpg").read_bytes(), JPEG)

    def test_over_the_size_limit_is_refused(self):
        original = fep.MAX_BYTES
        fep.MAX_BYTES = 100
        self.addCleanup(setattr, fep, "MAX_BYTES", original)
        code, out, err = self.run_main(self.manifest([self.row("rex_1.jpg", "/dog.jpg", sha(JPEG))]))
        self.assertEqual(code, 1)
        self.assertFalse((self.out / "rex_1.jpg").exists())

    def test_manifest_without_a_required_column_stops(self):
        path = self.tmp / "photos.csv"
        path.write_text("file,dog,url\nrex_1.jpg,rex,%s/dog.jpg\n" % self.base, encoding="utf-8")
        code, out, err = self.run_main(path)
        self.assertEqual(code, 2)
        self.assertIn("license", err)
        self.assertEqual(Handler.hits, {})

    def test_check_only_reports_bad_rows_without_requests_or_files(self):
        m = self.manifest([self.row("rex_1.jpg", "/dog.jpg", sha(JPEG)),
                           self.row("rex_2.jpg", "/dog.jpg", "", license="CC-BY-NC-4.0")])
        code, out, err = self.run_main(m, "--check-only")
        self.assertEqual(code, 1)
        self.assertIn("CC-BY-NC-4.0", err)
        self.assertEqual(Handler.hits, {})
        self.assertFalse(self.out.exists())

    def test_exp04_manifest_passes_check_only_without_network(self):
        if not EXP04.exists():
            self.skipTest("exp-04 photos.csv not in this checkout")
        before = EXP04.read_bytes()
        original = fep.download

        def no_network(url):
            raise AssertionError("check-only downloaded " + url)

        fep.download = no_network
        self.addCleanup(setattr, fep, "download", original)
        code, out, err = self.run_main(EXP04, "--check-only")
        self.assertEqual(code, 0, err)
        self.assertFalse(self.out.exists())
        self.assertEqual(EXP04.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
