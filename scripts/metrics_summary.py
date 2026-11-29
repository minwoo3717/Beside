"""앱 metrics.csv(docs/METRICS.md §3) 여러 개를 device 별 markdown 표로 요약한다.

    python -I scripts/metrics_summary.py scripts/out/device/<세션>/metrics.csv [더 많은 파일] \
        [--exclude scripts/out/device/<세션>/metrics.before.csv] --out summary.md

- 첫 줄이 METRICS §3 헤더와 정확히 같아야 한다(아니면 종료 2). 빈 파일·없는 파일도 종료 2.
- --exclude <csv>(여러 번 가능): 그 파일에 있는 jobId 의 줄은 요약에서 뺀다. 폰의 metrics.csv 는 누적이라,
  세션 시작 때 받아 둔 기준 파일(device_session.ps1 logcat-start 의 metrics.before.csv)을 주면 이번 세션 줄만 남는다.
  기준 파일도 헤더 검사는 같고(아니면 종료 2), 쓰는 것은 jobId 칸뿐이다.
- 줄 검사는 서버 가져오기(ClientMetricService)와 같다: 칸 10개, jobId 는 UUID, ms·memMB 는 0 이상 정수,
  FPS 는 0 이상 소수('.'). 잘못된 줄만 건너뛰고(stderr 에 이유) 나머지로 요약한다.
- 같은 (jobId, device, e2eMs) 줄은 한 번만 센다(폰의 metrics.csv 는 누적이라 세션마다 받으면 앞 줄이 겹친다).
- 열마다 n·중앙값·p95·최소·최대. p95 는 최근접 순위(정렬한 값의 ceil(0.95·n) 번째)이고 n < 20 이면 "(n 작음)".
표준 라이브러리만 쓴다(Python 3.10).
"""
import argparse
import csv
import os
import re
import statistics
import sys

COLUMNS = ["jobId", "uploadMs", "waitMs", "downloadMs", "loadMs", "e2eMs", "avgFps", "minFps", "memMB", "device"]
WHOLE_COLUMNS = ["uploadMs", "waitMs", "downloadMs", "loadMs", "e2eMs", "memMB"]
DECIMAL_COLUMNS = ["avgFps", "minFps"]
SUMMARY_COLUMNS = ["uploadMs", "waitMs", "downloadMs", "loadMs", "e2eMs", "avgFps", "minFps", "memMB"]
MIN_N_FOR_P95 = 20
MAX_DEVICE_LENGTH = 256

JOB_ID = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")
WHOLE = re.compile(r"\d{1,18}")
DECIMAL = re.compile(r"\d{1,15}(\.\d{1,15})?")


class InputError(Exception):
    """A file that cannot be summarized at all (missing, empty, wrong header)."""


def parse_line(cells):
    """One data line -> dict, or ValueError with the reason."""
    cells = [c.strip() for c in cells]
    if len(cells) != len(COLUMNS):
        raise ValueError("칸이 %d 개가 아니라 %d 개다" % (len(COLUMNS), len(cells)))
    row = dict(zip(COLUMNS, cells))
    if not JOB_ID.fullmatch(row["jobId"]):
        raise ValueError("jobId 가 작업 id(UUID)가 아니다: %r" % row["jobId"][:40])
    for name in WHOLE_COLUMNS:
        if not WHOLE.fullmatch(row[name]):
            raise ValueError("%s 가 0 이상 정수가 아니다: %r" % (name, row[name][:40]))
        row[name] = int(row[name])
    for name in DECIMAL_COLUMNS:
        if not DECIMAL.fullmatch(row[name]):
            raise ValueError("%s 가 0 이상 소수('.')가 아니다: %r" % (name, row[name][:40]))
        row[name] = float(row[name])
    device = row["device"]
    if device.startswith("'") and device[1:2] in ("=", "+", "-", "@", "\t", "\r"):
        device = device[1:]   # client_metrics.csv export guard (METRICS §3.1)
    if len(device) > MAX_DEVICE_LENGTH:
        raise ValueError("device 가 %d 자보다 길다" % MAX_DEVICE_LENGTH)
    row["device"] = device
    return row


def _data_records(path):
    """(line_no, cells) of the non-blank data lines after a METRICS §3 header, or InputError."""
    if not os.path.isfile(path):
        raise InputError("%s: 파일이 없다" % path)
    with open(path, encoding="utf-8-sig", newline="") as f:
        records = [(n, cells) for n, cells in _records(f) if any(c.strip() for c in cells)]
    if not records:
        raise InputError("%s: 빈 파일이다(헤더도 없음)" % path)
    first = [c.strip() for c in records[0][1]]
    if first != COLUMNS:
        raise InputError("%s: 첫 줄(헤더)이 METRICS §3 과 다르다. 기대 '%s', 실제 '%s'"
                         % (path, ",".join(COLUMNS), ",".join(first)[:200]))
    return records[1:]


def read_file(path, warn):
    """Rows of one metrics.csv. Bad lines go to warn(text) and are skipped. Returns (rows, skipped)."""
    rows, skipped = [], 0
    for line_no, cells in _data_records(path):
        try:
            rows.append(parse_line(cells))
        except ValueError as e:
            skipped += 1
            warn("%s:%d: %s, 건너뜀" % (path, line_no, e))
    return rows, skipped


def read_job_ids(path, warn):
    """jobIds of a base file (--exclude). Only the jobId cell is used: a line cut short after it still counts.
    Returns (data lines, set of lower-case jobIds)."""
    records = _data_records(path)
    ids = set()
    for line_no, cells in records:
        job = cells[0].strip() if cells else ""
        if JOB_ID.fullmatch(job):
            ids.add(job.lower())
        else:
            warn("%s:%d: jobId 가 작업 id(UUID)가 아니다: %r, 제외 목록에 넣지 않음" % (path, line_no, job[:40]))
    return len(records), ids


def _records(f):
    reader = csv.reader(f)
    for cells in reader:
        yield reader.line_num, cells


def p95(sorted_values):
    rank = (95 * len(sorted_values) + 99) // 100   # ceil(0.95 n) without float error
    return sorted_values[rank - 1]


def fmt(name, value):
    if name in DECIMAL_COLUMNS:
        return "%.1f" % value
    if float(value).is_integer():
        return str(int(value))
    return "%.1f" % value


def summarize(rows, name):
    values = sorted(r[name] for r in rows)
    n = len(values)
    if n == 0:
        return [name, "0", "", "", "", ""]
    tail = fmt(name, p95(values)) if n >= MIN_N_FOR_P95 else "(n 작음)"
    return [name, str(n), fmt(name, statistics.median(values)), tail, fmt(name, values[0]), fmt(name, values[-1])]


def render(paths, rows, skipped, duplicates, excluded=None):
    """excluded: None without --exclude, else (base files, base lines, base jobIds, input lines dropped)."""
    out = [
        "# metrics.csv 요약",
        "",
        "- 입력 파일 %d개: %s" % (len(paths), ", ".join(paths)),
    ]
    if excluded is not None:
        files, base_lines, job_ids, dropped = excluded
        out.append("- 제외: 기준 파일 %d줄의 jobId %d개, 입력에서 뺀 줄 %d (%s)"
                   % (base_lines, job_ids, dropped, ", ".join(files)))
    out += [
        "- 줄 %d, 건너뛴 줄 %d, 중복 %d" % (len(rows), skipped, duplicates),
        "- 기준 docs/METRICS.md §3. 같은 (jobId, device, e2eMs) 줄은 한 번만 센다. "
        "p95 는 최근접 순위이고 n < %d 이면 \"(n 작음)\" 이다." % MIN_N_FOR_P95,
    ]
    devices = sorted({r["device"] for r in rows})
    for device in devices:
        mine = [r for r in rows if r["device"] == device]
        label = device.replace("|", "\\|").replace("\n", " ") if device else "(빈 칸)"
        out += ["", "## device: %s (줄 %d)" % (label, len(mine)), "",
                "| 지표 | n | 중앙값 | p95 | 최소 | 최대 |", "|---|---|---|---|---|---|"]
        for name in SUMMARY_COLUMNS:
            out.append("| " + " | ".join(summarize(mine, name)) + " |")
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="앱 metrics.csv 를 device 별 markdown 표로 요약한다")
    ap.add_argument("csv", nargs="+", help="폰에서 받은 metrics.csv (여러 개 가능)")
    ap.add_argument("--out", help="markdown 을 쓸 파일(없으면 표준 출력)")
    ap.add_argument("--exclude", action="append", default=[], metavar="CSV",
                    help="이 metrics.csv 에 있는 jobId 의 줄은 뺀다(세션 시작 때 받은 기준 파일, 여러 번 가능)")
    args = ap.parse_args(argv)

    def warn(text):
        print("metrics_summary: " + text, file=sys.stderr)

    rows, skipped, duplicates, seen = [], 0, 0, set()
    base_lines, base_ids, dropped = 0, set(), 0
    try:
        for path in args.exclude:
            lines, ids = read_job_ids(path, warn)
            base_lines += lines
            base_ids |= ids
        for path in args.csv:
            file_rows, file_skipped = read_file(path, warn)
            skipped += file_skipped
            for r in file_rows:
                if r["jobId"].lower() in base_ids:
                    dropped += 1
                    continue
                key = (r["jobId"], r["device"], r["e2eMs"])
                if key in seen:
                    duplicates += 1
                    continue
                seen.add(key)
                rows.append(r)
    except InputError as e:
        warn(str(e))
        return 2

    excluded = (args.exclude, base_lines, len(base_ids), dropped) if args.exclude else None
    text = render(args.csv, rows, skipped, duplicates, excluded)
    if args.out:
        with open(args.out, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        tail = ", 제외 %d" % dropped if args.exclude else ""
        print("%s 에 썼다 (줄 %d, 건너뛴 줄 %d, 중복 %d%s)" % (args.out, len(rows), skipped, duplicates, tail))
    else:
        # Windows pipes use the locale code page; a device name outside it must not crash the summary.
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(errors="replace")
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
