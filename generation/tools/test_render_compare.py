"""render_compare 시험. Edge·인터넷 없이 돈다(Edge 자리에 가짜 실행기, 서버는 127.0.0.1 만):
  python -I -m unittest discover -s generation/tools -p "test_render_compare.py"
Pillow 가 없으면 이미지를 쓰는 시험을 건너뛴다. eval_board 를 가져오므로 test_eval3d 와 같은 패키지가 필요하다."""
from __future__ import annotations

import contextlib
import io
import re
import subprocess
import sys
import tempfile
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import eval_board  # noqa: E402
import render_compare as rc  # noqa: E402

try:
    from PIL import Image, ImageDraw
except ImportError:  # pragma: no cover
    Image = ImageDraw = None

needs_pil = unittest.skipUnless(Image is not None, "Pillow not installed")

ARMS = ["remove", "off", "keep", "remove+pad"]
FUR = (150, 110, 80)


def _fake_dirs(root: Path, photos=("madsen_1", "taro_2", "coco_3"), arms=ARMS) -> tuple[Path, Path]:
    """preprocessBatch 출력(NN_<사진>/original.jpg, EXIF 있음)과 eval_arms 출력(<안>/<사진>/base.glb)."""
    pre, ev = root / "pre", root / "eval"
    for i, photo in enumerate(photos, start=1):
        folder = pre / f"{i:02d}_{photo}"
        folder.mkdir(parents=True)
        exif = Image.Exif()
        exif[0x0110] = "test-camera"
        Image.new("RGB", (800, 600), FUR).save(folder / "original.jpg", "JPEG", exif=exif)
        for arm in arms:
            d = ev / arm / photo
            d.mkdir(parents=True)
            (d / "base.glb").write_bytes(_glb_bytes(arm, photo))
    return pre, ev


def _glb_bytes(arm: str, photo: str) -> bytes:
    return f"glTF {arm} {photo}".encode()


def _call(argv, run=None) -> tuple[int, str, str]:
    def no_edge(*_a, **_k):
        raise AssertionError("Edge must not run")

    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = rc.main([str(x) for x in argv], run=run or no_edge)
        except SystemExit as e:
            code = e.code
    return code, out.getvalue(), err.getvalue()


def _fill_cells(img, cols: int, rows: int, skip=(), caption_px: int = 0) -> None:
    """칸마다 가운데에 모델처럼 색 덩어리를 그린다. skip = 비워 둘 (행, 열) 들(열 0 = 입력 사진)."""
    draw = ImageDraw.Draw(img)
    cw, ch = img.width // cols, img.height // rows
    for r in range(rows):
        for c in range(cols):
            if (r, c) in skip:
                continue
            draw.rectangle([c * cw + 60, r * ch + caption_px + 60, c * cw + cw - 60, r * ch + ch - 40], fill=FUR)


class BuildHtmlTest(unittest.TestCase):
    def test_rows_columns_captions_and_front_camera(self):
        page = rc.build_html(["taro_2", "madsen_1"], ARMS, "front")
        caps = re.findall(r'<div class="cap">(.*?)</div>', page)
        self.assertEqual(caps, ["입력 사진 · taro_2", "remove (기준)", "off", "keep", "remove+pad",
                                "입력 사진 · madsen_1", "remove (기준)", "off", "keep", "remove+pad"])
        srcs = re.findall(r'<(?:img|model-viewer) src="([^"]+)"', page)
        self.assertEqual(srcs, ["photo_1.jpg", "model_1_1.glb", "model_1_2.glb", "model_1_3.glb", "model_1_4.glb",
                                "photo_2.jpg", "model_2_1.glb", "model_2_2.glb", "model_2_3.glb", "model_2_4.glb"])
        self.assertEqual(re.findall(r'camera-orbit="([^"]+)"', page), ["0deg 80deg auto"] * 8)
        self.assertNotIn("auto-rotate", page)
        self.assertNotIn("camera-controls", page)
        self.assertIn(f'<script type="module" src="{eval_board.MODEL_VIEWER}"></script>', page)
        self.assertIs(rc.MODEL_VIEWER, eval_board.MODEL_VIEWER)

    def test_side_camera_and_arm_order_from_arms(self):
        page = rc.build_html(["madsen_1"], ["remove+pad", "remove"], "side")
        self.assertEqual(re.findall(r'<div class="cap">(.*?)</div>', page),
                         ["입력 사진 · madsen_1", "remove+pad", "remove (기준)"])
        self.assertEqual(re.findall(r'camera-orbit="([^"]+)"', page), ["90deg 80deg auto"] * 2)

    def test_names_are_escaped(self):
        page = rc.build_html(['a<b>"c'], ["remove"], "front")
        self.assertIn("a&lt;b&gt;&quot;c", page)
        self.assertNotIn('a<b>"c', page)


@needs_pil
class ArgsTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.pre, self.ev = _fake_dirs(self.root)
        self.out = self.root / "compare.png"
        self.edge = self.root / "msedge.exe"
        self.edge.write_bytes(b"")

    def tearDown(self):
        self._tmp.cleanup()

    def argv(self, photos=("madsen_1",), arms=",".join(ARMS), view="front"):
        argv = ["--eval-dir", self.ev, "--photos-dir", self.pre]
        for p in photos:
            argv += ["--photo", p]
        return argv + ["--arms", arms, "--view", view, "--out", self.out, "--edge", self.edge]

    def assertUsage(self, argv, *reasons):
        code, _out, err = _call(argv)
        self.assertEqual(code, 2, err)
        for reason in reasons:
            self.assertIn(reason, err)
        self.assertFalse(self.out.exists())

    def test_missing_arm_folder(self):
        self.assertUsage(self.argv(arms="remove,nope"), "nope")

    def test_photo_without_base_glb(self):
        (self.ev / "keep" / "taro_2" / "base.glb").unlink()
        self.assertUsage(self.argv(photos=("madsen_1", "taro_2")), "keep/taro_2/base.glb")

    def test_photo_not_in_photos_dir(self):
        for arm in ARMS:
            d = self.ev / arm / "bori_1"
            d.mkdir()
            (d / "base.glb").write_bytes(_glb_bytes(arm, "bori_1"))
        self.assertUsage(self.argv(photos=("bori_1",)), "--photos-dir", "bori_1")

    def test_three_photos(self):
        self.assertUsage(self.argv(photos=("madsen_1", "taro_2", "coco_3")), "--photo")

    def test_unknown_view(self):
        self.assertUsage(self.argv(view="top"), "--view", "top")


class EdgeCommandTest(unittest.TestCase):
    def test_headless_screenshot_with_its_own_profile(self):
        work = Path(tempfile.gettempdir()) / "render_compare_x"
        url = "http://127.0.0.1:5555/index.html"
        cmd = rc.edge_command(Path(rc.DEFAULT_EDGE), url, work / "capture.png", (2000, 880), work / "edge-profile")
        self.assertEqual(cmd[0], rc.DEFAULT_EDGE)
        self.assertEqual(cmd[-1], url)
        for flag in ("--headless=new", f"--screenshot={work / 'capture.png'}", "--window-size=2000,880",
                     f"--user-data-dir={work / 'edge-profile'}", "--no-first-run", "--use-angle=swiftshader",
                     "--hide-scrollbars", "--virtual-time-budget=20000"):
            self.assertIn(flag, cmd)
        self.assertEqual(rc.window_size(n_arms=4, n_photos=2), (2000, 880))
        self.assertEqual(rc.window_size(n_arms=4, n_photos=1), (2000, 440))


@needs_pil
class EmptyCellsTest(unittest.TestCase):
    def test_white_model_columns_are_named(self):
        img = Image.new("RGB", (2000, 440), "white")
        draw = ImageDraw.Draw(img)
        draw.rectangle([20, 60, 380, 420], fill=FUR)                   # input photo (column 0 is not checked)
        draw.rectangle([450, 100, 750, 400], fill=FUR)                 # remove
        draw.rectangle([800, 0, 1199, 439], fill=(245, 245, 245))      # off: pale grey everywhere, still "white"
        draw.rectangle([1250, 100, 1550, 400], fill=(255, 255, 200))   # keep: only blue < 240 counts
        draw.rectangle([1700, 200, 1702, 202], fill="black")           # remove+pad: a 3 x 3 speck, < 0.5 %
        self.assertEqual(rc.empty_cells(img, ARMS), ["off", "remove+pad"])

    def test_rows_are_checked_one_cell_at_a_time_without_captions(self):
        img = Image.new("RGB", (2000, 880), "white")
        _fill_cells(img, cols=5, rows=2, skip={(1, 3)}, caption_px=40)   # taro_2 x keep did not load
        draw = ImageDraw.Draw(img)
        for r in range(2):
            for c in range(5):
                draw.rectangle([c * 400 + 100, r * 440 + 5, c * 400 + 300, r * 440 + 35], fill="black")  # caption
        self.assertEqual(rc.empty_cells(img, ARMS, rows=2, caption=40 / 440), ["keep"])


@needs_pil
class ShrinkTest(unittest.TestCase):
    def test_shrink_to_1024_keeping_the_ratio(self):
        self.assertEqual(rc.shrink(Image.new("RGB", (2000, 880))).size, (1024, 451))
        for size in ((1024, 300), (800, 440)):
            img = Image.new("RGB", size)
            self.assertIs(rc.shrink(img), img)


@needs_pil
class MainTest(unittest.TestCase):
    """main 전체 흐름. Edge 자리에 가짜 실행기를 넣는다: 서버에서 index.html·사진·GLB 를 받아 보고, 창 크기의 PNG 를 쓴다."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.pre, self.ev = _fake_dirs(self.root)
        self.edge = self.root / "msedge.exe"
        self.edge.write_bytes(b"")
        self.scratch = self.root / "scratch"
        self.scratch.mkdir()
        self.out = self.root / "figs" / "compare-front.png"
        self.calls, self.served = [], {}
        patcher = mock.patch.object(tempfile, "tempdir", str(self.scratch))
        patcher.start()
        self.addCleanup(patcher.stop)

    def tearDown(self):
        self._tmp.cleanup()

    def argv(self, *extra):
        return ["--eval-dir", self.ev, "--photos-dir", self.pre, "--photo", "taro_2", "--photo", "madsen_1",
                "--arms", ",".join(ARMS), "--view", "front", "--out", self.out, "--edge", self.edge, *extra]

    def fake_edge(self, empty=(), returncode=0, write=True):
        def run(cmd, **kw):
            self.calls.append((cmd, kw))
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            url = cmd[-1]
            self.assertTrue(url.startswith("http://127.0.0.1:"), url)
            page = opener.open(url, timeout=10).read().decode("utf-8")
            base = url.rsplit("/", 1)[0]
            self.served["page"] = page
            self.served["model_2_2.glb"] = opener.open(f"{base}/model_2_2.glb", timeout=10).read()
            with Image.open(io.BytesIO(opener.open(f"{base}/photo_1.jpg", timeout=10).read())) as im:
                self.served["photo_1.jpg"] = (im.size, "exif" in im.info)
            if write:
                w, h = map(int, next(c for c in cmd if c.startswith("--window-size=")).split("=", 1)[1].split(","))
                png = Path(next(c for c in cmd if c.startswith("--screenshot=")).split("=", 1)[1])
                img = Image.new("RGB", (w, h), "white")
                skip = {(r, 1 + ARMS.index(a)) for r in range(h // 440) for a in empty}
                _fill_cells(img, cols=w // 400, rows=h // 440, skip=skip, caption_px=40)
                img.save(png)
            return subprocess.CompletedProcess(cmd, returncode, "", "")
        return run

    def option(self, name: str) -> str:
        return next(c for c in self.calls[0][0] if c.startswith(name + "=")).split("=", 1)[1]

    def test_ok(self):
        code, out, err = _call(self.argv(), run=self.fake_edge())
        self.assertEqual(code, 0, err)
        self.assertIn(f"[render_compare] ok out={self.out} size=1024x451 arms=remove,off,keep,remove+pad "
                      "photos=taro_2,madsen_1 view=front", out)
        with Image.open(self.out) as im:
            self.assertEqual(im.size, (1024, 451))
        self.assertEqual(self.served["model_2_2.glb"], _glb_bytes("off", "madsen_1"))   # row 2 = 2nd --photo
        size, has_exif = self.served["photo_1.jpg"]
        self.assertLessEqual(max(size), 512)
        self.assertFalse(has_exif)
        self.assertEqual(self.calls[0][1].get("timeout"), 120)
        self.assertEqual(self.option("--window-size"), "2000,880")
        profile = Path(self.option("--user-data-dir"))
        self.assertTrue(profile.resolve().is_relative_to(self.scratch.resolve()))   # a fresh profile, not the user's
        self.assertEqual(list(self.scratch.iterdir()), [])                          # temp folder removed

    def test_empty_cell_warns_exits_1_and_keeps_the_image(self):
        code, out, err = _call(self.argv(), run=self.fake_edge(empty=("off",)))
        self.assertEqual(code, 1)
        self.assertIn("모델이 안 뜬 칸: off", err)
        self.assertNotIn("ok out=", out)
        self.assertTrue(self.out.is_file())
        self.assertEqual(list(self.scratch.iterdir()), [])

    def test_edge_missing_or_failing_exits_1(self):
        code, _out, err = _call(self.argv()[:-1] + [self.root / "no-edge.exe"])
        self.assertEqual(code, 1)
        self.assertIn("Edge", err)
        code, _out, err = _call(self.argv(), run=self.fake_edge(returncode=21, write=False))
        self.assertEqual(code, 1)
        self.assertIn("21", err)

        def timeout(cmd, **kw):
            raise subprocess.TimeoutExpired(cmd, kw.get("timeout"))
        code, _out, err = _call(self.argv(), run=timeout)
        self.assertEqual(code, 1)
        self.assertIn("120", err)
        self.assertFalse(self.out.exists())
        self.assertEqual(list(self.scratch.iterdir()), [])

    def test_keep_html(self):
        code, out, err = _call(self.argv("--keep-html"), run=self.fake_edge())
        self.assertEqual(code, 0, err)
        kept = list(self.scratch.iterdir())
        self.assertEqual(len(kept), 1)
        site = kept[0] / "site"
        self.assertEqual((site / "index.html").read_text(encoding="utf-8"), self.served["page"])
        self.assertIn(str(site), out)


if __name__ == "__main__":
    unittest.main()
