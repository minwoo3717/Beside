"""scripts/metrics_summary.py 시험. 돌리기: python -I -m unittest discover -s scripts -p "test_metrics_summary.py"."""
import contextlib
import io
import os
import tempfile
import unittest

import metrics_summary

HEADER = "jobId,uploadMs,waitMs,downloadMs,loadMs,e2eMs,avgFps,minFps,memMB,device"


def job_id(i):
    return "00000000-0000-4000-8000-%012d" % i


def line(i, device="SM-S947N", upload=None, e2e=None, avg_fps="30.0"):
    upload = 1000 + i if upload is None else upload
    e2e = 60000 + i if e2e is None else e2e
    return '%s,%s,40000,%d,%d,%s,%s,20.5,512,"%s"' % (job_id(i), upload, 300 + i, 800 + i, e2e, avg_fps, device)


class MetricsSummaryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def write(self, name, text):
        path = os.path.join(self.tmp.name, name)
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        return path

    def run_main(self, *paths):
        out = os.path.join(self.tmp.name, "summary.md")
        err = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            code = metrics_summary.main(list(paths) + ["--out", out])
        text = ""
        if os.path.exists(out):
            with open(out, encoding="utf-8") as f:
                text = f.read()
        return code, text, err.getvalue()

    @staticmethod
    def row_of(text, metric):
        for row in text.splitlines():
            if row.startswith("| %s |" % metric):
                return [c.strip() for c in row.strip("|").split("|")]
        raise AssertionError("no row for " + metric + " in\n" + text)

    def test_ten_normal_lines(self):
        path = self.write("metrics.csv", HEADER + "\n" + "\n".join(line(i) for i in range(1, 11)) + "\n")
        code, text, err = self.run_main(path)
        self.assertEqual(code, 0, err)
        self.assertIn("SM-S947N", text)
        # metric, n, median, p95, min, max
        self.assertEqual(self.row_of(text, "uploadMs"), ["uploadMs", "10", "1005.5", "(n 작음)", "1001", "1010"])
        self.assertEqual(self.row_of(text, "e2eMs"), ["e2eMs", "10", "60005.5", "(n 작음)", "60001", "60010"])
        self.assertEqual(self.row_of(text, "avgFps"), ["avgFps", "10", "30.0", "(n 작음)", "30.0", "30.0"])
        self.assertEqual(self.row_of(text, "memMB"), ["memMB", "10", "512", "(n 작음)", "512", "512"])

    def test_p95_is_nearest_rank_from_20_lines(self):
        path = self.write("metrics.csv", HEADER + "\n" + "\n".join(line(i, upload=i) for i in range(1, 21)) + "\n")
        code, text, err = self.run_main(path)
        self.assertEqual(code, 0, err)
        self.assertEqual(self.row_of(text, "uploadMs"), ["uploadMs", "20", "10.5", "19", "1", "20"])

    def test_other_header_is_an_error(self):
        path = self.write("metrics.csv", "jobId,uploadMs,waitMs\n" + line(1) + "\n")
        code, text, err = self.run_main(path)
        self.assertEqual(code, 2)
        self.assertIn("헤더", err)
        self.assertEqual(text, "")

    def test_empty_file_is_an_error(self):
        path = self.write("metrics.csv", "")
        code, text, err = self.run_main(path)
        self.assertEqual(code, 2)
        self.assertIn("빈 파일", err)
        self.assertEqual(text, "")

    def test_two_devices_from_two_files(self):
        a = self.write("a.csv", HEADER + "\n" + "\n".join(line(i, device="SM-S947N") for i in range(1, 4)) + "\n")
        b = self.write("b.csv", HEADER + "\r\n" + "\r\n".join(line(i, device="Pixel 7") for i in range(11, 13)) + "\r\n")
        code, text, err = self.run_main(a, b)
        self.assertEqual(code, 0, err)
        sections = text.split("## device: ")
        self.assertEqual(len(sections), 3, text)
        pixel = next(s for s in sections if s.startswith("Pixel 7"))
        samsung = next(s for s in sections if s.startswith("SM-S947N"))
        self.assertEqual(self.row_of(pixel, "uploadMs")[1], "2")
        self.assertEqual(self.row_of(samsung, "uploadMs")[1], "3")
        self.assertEqual(self.row_of(pixel, "uploadMs")[4:], ["1011", "1012"])

    def test_non_numeric_cell_skips_only_that_line(self):
        rows = [line(i) for i in range(1, 4)] + [line(4, e2e="12x"), line(5, avg_fps="-1.0")]
        path = self.write("metrics.csv", HEADER + "\n" + "\n".join(rows) + "\n")
        code, text, err = self.run_main(path)
        self.assertEqual(code, 0, err)
        self.assertEqual(self.row_of(text, "e2eMs")[1], "3")
        self.assertIn("건너뛴 줄 2", text)
        self.assertIn("e2eMs", err)
        self.assertIn("avgFps", err)

    def test_same_file_pulled_twice_counts_once(self):
        body = HEADER + "\n" + "\n".join(line(i) for i in range(1, 4)) + "\n"
        a = self.write("a.csv", body)
        b = self.write("b.csv", body + line(4) + "\n")
        code, text, err = self.run_main(a, b)
        self.assertEqual(code, 0, err)
        self.assertEqual(self.row_of(text, "uploadMs")[1], "4")
        self.assertIn("중복 3", text)

    def test_exclude_keeps_only_this_session_lines(self):
        before = self.write("metrics.before.csv", HEADER + "\n" + "\n".join(line(i) for i in range(1, 4)) + "\n")
        after = self.write("metrics.csv", HEADER + "\n" + "\n".join(line(i) for i in range(1, 14)) + "\n")
        code, text, err = self.run_main(after)
        self.assertEqual(code, 0, err)
        self.assertEqual(self.row_of(text, "uploadMs")[1], "13")
        self.assertNotIn("제외", text)

        code, text, err = self.run_main(after, "--exclude", before)
        self.assertEqual(code, 0, err)
        self.assertEqual(self.row_of(text, "uploadMs"), ["uploadMs", "10", "1008.5", "(n 작음)", "1004", "1013"])
        self.assertIn("제외: 기준 파일 3줄의 jobId 3개", text)
        self.assertLess(text.index("제외:"), text.index("## device: "))

    def test_exclude_file_with_other_header_is_an_error(self):
        before = self.write("metrics.before.csv", "jobId,uploadMs\n" + job_id(1) + ",1\n")
        after = self.write("metrics.csv", HEADER + "\n" + line(1) + "\n")
        code, text, err = self.run_main(after, "--exclude", before)
        self.assertEqual(code, 2)
        self.assertIn("헤더", err)
        self.assertEqual(text, "")

    def test_missing_exclude_file_is_an_error(self):
        after = self.write("metrics.csv", HEADER + "\n" + line(1) + "\n")
        code, text, err = self.run_main(after, "--exclude", os.path.join(self.tmp.name, "none.csv"))
        self.assertEqual(code, 2)
        self.assertIn("파일이 없다", err)
        self.assertEqual(text, "")

    def test_exclude_twice_drops_jobs_of_both_files(self):
        a = self.write("a.before.csv", HEADER + "\n" + "\n".join(line(i) for i in range(1, 4)) + "\n")
        b = self.write("b.before.csv", HEADER + "\r\n" + "\r\n".join(line(i) for i in range(4, 6)) + "\r\n")
        after = self.write("metrics.csv", HEADER + "\n" + "\n".join(line(i) for i in range(1, 16)) + "\n")
        code, text, err = self.run_main(after, "--exclude", a, "--exclude", b)
        self.assertEqual(code, 0, err)
        self.assertEqual(self.row_of(text, "uploadMs")[1], "10")
        self.assertEqual(self.row_of(text, "uploadMs")[4:], ["1006", "1015"])
        self.assertIn("제외: 기준 파일 5줄의 jobId 5개", text)


if __name__ == "__main__":
    unittest.main()
