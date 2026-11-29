"""Download the public evaluation photos listed in a manifest (e.g. generation/experiments/2026-11-26_exp-04/photos.csv)
and check each one before keeping it. Standard library only (Python 3.10):

  python -I generation/tools/fetch_eval_photos.py --manifest generation/experiments/2026-11-26_exp-04/photos.csv --out C:\\beside\\eval-photos --check-only
  python -I generation/tools/fetch_eval_photos.py --manifest generation/experiments/2026-11-26_exp-04/photos.csv --out C:\\beside\\eval-photos

Manifest columns: file,dog,url,sourcePage,author,license,sha256 (role and other columns are ignored).
- file: a plain name (letters, digits, '.', '_', '-'; no '/', '\\', '..', drive, leading dot or Windows device name).
- license: one of ALLOWED_LICENSES. url and sourcePage: http(s) only.
- sha256: the photo must match it. Empty: the hash is computed and printed (the manifest is never written).
--check-only checks every row and stops there: no request, nothing written (not even --out).
Downloads send User-Agent beside-eval-fetch/1.0, stop at 20 MB, keep only JPEG or PNG, wait Retry-After on 429
(at most 3 retries). A file already in --out with the listed hash (or any file when sha256 is empty) is skipped.
At the end <out>/ATTRIBUTION.md lists author, license and source of every photo kept in the folder.
Exit 0 = every row OK, 1 = some rows failed (the others are still fetched), 2 = the manifest cannot be read.
"""
from __future__ import annotations

import argparse
import csv
import email.utils
import hashlib
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

REQUIRED_COLUMNS = ["file", "dog", "url", "sourcePage", "author", "license", "sha256"]
ALLOWED_LICENSES = {
    "CC0-1.0": "https://creativecommons.org/publicdomain/zero/1.0/",
    "PD": "",
    "CC-BY-2.0": "https://creativecommons.org/licenses/by/2.0/",
    "CC-BY-3.0": "https://creativecommons.org/licenses/by/3.0/",
    "CC-BY-4.0": "https://creativecommons.org/licenses/by/4.0/",
    "CC-BY-SA-3.0": "https://creativecommons.org/licenses/by-sa/3.0/",
    "CC-BY-SA-4.0": "https://creativecommons.org/licenses/by-sa/4.0/",
}
USER_AGENT = "beside-eval-fetch/1.0"
MAX_BYTES = 20 * 1024 * 1024
MAX_RETRIES = 3
MAX_RETRY_WAIT_S = 300.0
DEFAULT_RETRY_WAIT_S = 5.0
TIMEOUT_S = 60

SAFE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
SHA256_HEX = re.compile(r"[0-9a-f]{64}")
WINDOWS_DEVICES = {"CON", "PRN", "AUX", "NUL"} | {"COM%d" % i for i in range(1, 10)} | {"LPT%d" % i for i in range(1, 10)}
JPEG_MAGIC = b"\xff\xd8\xff"
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"

sleep = time.sleep   # replaced in tests


class RowError(Exception):
    """This row is not fetched (bad manifest values or a failed download)."""


def missing_columns(fieldnames):
    return [c for c in REQUIRED_COLUMNS if c not in (fieldnames or [])]


def _check_url(value, column):
    parsed = urllib.parse.urlsplit(value)
    if parsed.scheme not in ("http", "https") or not parsed.netloc or re.search(r"[\s<>]", value):
        raise RowError("%s 는 http(s) 주소여야 한다: %r" % (column, value[:80]))


def check_row(row):
    """Raises RowError when the row must not be fetched. Nothing is downloaded."""
    name = (row.get("file") or "").strip()
    if not SAFE_NAME.fullmatch(name) or ".." in name or name.split(".")[0].upper() in WINDOWS_DEVICES:
        raise RowError("file 이름이 안전하지 않다(경로·'..'·드라이브·장치 이름 금지): %r" % name[:80])
    license_id = (row.get("license") or "").strip()
    if license_id not in ALLOWED_LICENSES:
        raise RowError("허용 밖 라이선스 %r (허용: %s)" % (license_id, ", ".join(ALLOWED_LICENSES)))
    _check_url((row.get("url") or "").strip(), "url")
    _check_url((row.get("sourcePage") or "").strip(), "sourcePage")
    digest = (row.get("sha256") or "").strip().lower()
    if digest and not SHA256_HEX.fullmatch(digest):
        raise RowError("sha256 은 64자 16진수이거나 빈 칸이어야 한다: %r" % digest[:80])


def image_kind(data):
    if data.startswith(JPEG_MAGIC):
        return "jpeg"
    if data.startswith(PNG_MAGIC):
        return "png"
    return None


def retry_after_seconds(value):
    """Retry-After as seconds or an HTTP date, kept within 0..MAX_RETRY_WAIT_S."""
    wait = DEFAULT_RETRY_WAIT_S
    if value:
        value = value.strip()
        if value.isdigit():
            wait = float(value)
        else:
            try:
                wait = email.utils.parsedate_to_datetime(value).timestamp() - time.time()
            except (TypeError, ValueError):
                pass
    return min(max(wait, 0.0), MAX_RETRY_WAIT_S)


def download(url):
    for attempt in range(MAX_RETRIES + 1):
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT_S) as response:
                if urllib.parse.urlsplit(response.geturl()).scheme not in ("http", "https"):
                    raise RowError("http(s) 밖으로 넘겨졌다: %s" % response.geturl()[:80])
                length = response.headers.get("Content-Length", "")
                if length.isdigit() and int(length) > MAX_BYTES:
                    raise RowError("%d B 로 상한 %d B 를 넘는다" % (int(length), MAX_BYTES))
                chunks, total = [], 0
                while True:
                    chunk = response.read(65536)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > MAX_BYTES:
                        raise RowError("상한 %d B 를 넘는다" % MAX_BYTES)
                    chunks.append(chunk)
                return b"".join(chunks)
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < MAX_RETRIES:
                wait = retry_after_seconds(e.headers.get("Retry-After"))
                print("  HTTP 429: %.0f s 기다렸다가 다시 받는다 (%d/%d)" % (wait, attempt + 1, MAX_RETRIES))
                sleep(wait)
                continue
            raise RowError("HTTP %d" % e.code)
        except urllib.error.URLError as e:
            raise RowError("연결 실패: %s" % e.reason)
        except OSError as e:
            raise RowError("받는 중 오류: %s" % e)
    raise RowError("HTTP 429 가 %d 번 계속됐다" % (MAX_RETRIES + 1))


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def fetch_row(row, out_dir):
    """Returns 'skipped' or 'downloaded'; raises RowError. check_row has already passed."""
    name = row["file"].strip()
    expected = row["sha256"].strip().lower()
    dest = os.path.join(out_dir, name)
    if os.path.isfile(dest):
        have = sha256_of(dest)
        if not expected or have == expected:
            print("건너뜀 %s (이미 있음%s)" % (name, ", sha256 같음" if expected else ""))
            if not expected:
                print("sha256 %s %s" % (name, have))
            return "skipped"
        print("%s: 있는 파일의 sha256 이 매니페스트와 달라 다시 받는다" % name)

    data = download(row["url"].strip())
    kind = image_kind(data)
    if kind is None:
        raise RowError("JPEG·PNG 가 아니다(첫 바이트 %r)" % data[:8])
    got = hashlib.sha256(data).hexdigest()
    if expected and got != expected:
        raise RowError("sha256 이 다르다: 매니페스트 %s, 받은 것 %s" % (expected, got))
    part = dest + ".part"
    try:
        with open(part, "wb") as f:
            f.write(data)
        os.replace(part, dest)
    finally:
        if os.path.exists(part):
            os.remove(part)
    print("받음 %s (%d B, %s)" % (name, len(data), kind))
    if not expected:
        print("sha256 %s %s  (매니페스트의 sha256 칸이 비어 있다. 사진을 확인한 뒤 이 값을 적는다)" % (name, got))
    return "downloaded"


def _md(text):
    return (text or "").replace("|", "\\|").replace("\n", " ").strip()


def write_attribution(out_dir, manifest_path, rows):
    lines = [
        "# 평가 사진 출처",
        "",
        "`fetch_eval_photos.py` 가 `%s` 로 받은 사진이다. 각 사진은 아래 라이선스를 따른다. 사진은 리포에 넣지 않는다."
        % os.path.basename(manifest_path),
        "",
        "| 파일 | 개 | 작가 | 라이선스 | 출처 |",
        "|---|---|---|---|---|",
    ]
    for row in rows:
        license_id = row["license"].strip()
        link = ALLOWED_LICENSES[license_id]
        shown = "[%s](%s)" % (license_id, link) if link else license_id
        lines.append("| %s | %s | %s | %s | <%s> |" % (_md(row["file"]), _md(row["dog"]), _md(row["author"]), shown,
                                                    row["sourcePage"].strip()))
    with open(os.path.join(out_dir, "ATTRIBUTION.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description="매니페스트(photos.csv)의 공개 사진을 받아 sha256·라이선스·형식을 확인한다")
    ap.add_argument("--manifest", required=True, help="file,dog,url,sourcePage,author,license,sha256 CSV")
    ap.add_argument("--out", required=True, help="사진을 둘 폴더(리포 밖)")
    ap.add_argument("--check-only", action="store_true", help="행 검사만 한다(요청·파일 쓰기 없음)")
    args = ap.parse_args(argv)

    try:
        with open(args.manifest, encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            missing = missing_columns(reader.fieldnames)
            rows = list(reader)
    except OSError as e:
        print("매니페스트를 읽지 못했다: %s" % e, file=sys.stderr)
        return 2
    if missing:
        print("매니페스트에 열이 없다: %s (필요: %s)" % (", ".join(missing), ",".join(REQUIRED_COLUMNS)), file=sys.stderr)
        return 2

    if not args.check_only:
        os.makedirs(args.out, exist_ok=True)
    kept, seen = [], set()
    counts = {"checked": 0, "downloaded": 0, "skipped": 0, "failed": 0}
    for row in rows:
        name = (row.get("file") or "").strip()
        try:
            if name in seen:
                raise RowError("같은 file 이 매니페스트에 두 번 있다")
            seen.add(name)
            check_row(row)
            if args.check_only:
                counts["checked"] += 1
                print("검사 통과 %s (%s)" % (name, row["license"].strip()))
            else:
                counts[fetch_row(row, args.out)] += 1
            kept.append(row)
        except RowError as e:
            counts["failed"] += 1
            print("실패 %r: %s" % (name, e), file=sys.stderr)

    if args.check_only:
        print("검사만 했다: 통과 %d, 실패 %d (요청·파일 쓰기 없음)" % (counts["checked"], counts["failed"]))
    else:
        write_attribution(args.out, args.manifest, kept)
        print("받음 %d, 건너뜀 %d, 실패 %d. 출처: %s"
              % (counts["downloaded"], counts["skipped"], counts["failed"], os.path.join(args.out, "ATTRIBUTION.md")))
    return 1 if counts["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
