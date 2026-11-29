r"""exp-04 4.1 5번 비교 그림: 입력 사진과 안별 GLB 를 나란히 한 장 PNG 로 찍는다(PC, Edge 헤드리스).

  python -I generation/tools/render_compare.py --eval-dir <eval_arms --out> --photos-dir <preprocessBatch 출력> \
      --photo madsen_1 [--photo taro_2] [--arms remove,off,keep,remove+pad] --view front|side --out <png> \
      [--edge <msedge.exe>] [--keep-html]

한 장의 행 = --photo 순서(2장까지), 열 = 입력 사진(<photos-dir>/NN_<사진>/original.jpg) + --arms 순서의
<eval-dir>/<안>/<사진>/base.glb 다. 칸 위에 캡션을 쓰고 기준 안은 "remove (기준)" 이다. --view front 는 camera-orbit
"0deg 80deg auto"(정면 +Z), side 는 "90deg 80deg auto" 이고, 돌리기·조작 없이 한 장면을 찍는다.

임시 폴더에 index.html(흰 바탕)과 GLB·사진 복사본(사진은 긴 변 <= 512 px, EXIF 없음)을 만들어 127.0.0.1 임의 포트의
http.server 로 열고, Edge 헤드리스로 찍는다. 창은 가로 (1 + 안 수) x 400, 세로 사진 수 x 440 px 이고, 사용자 프로필 대신 임시
폴더 안의 새 프로필을 쓴다. 찍은 그림은 가로 <= 1024 px 로 줄여 --out 에 쓴다. 끝나면 서버를 닫고 임시 폴더를 지운다
(--keep-html 이면 남기고 경로를 출력한다).

model-viewer 3.5.0 은 jsDelivr 에서 읽는다(eval_board.MODEL_VIEWER, 인터넷 필요). 웹 뷰어에는 앱의 셸 털이 없다. 모델 형태와
텍스처를 비교하는 그림이고 앱 화면이 아니다.

종료 코드: 0 성공 / 1 Edge 가 없거나 실패, 또는 모델이 안 뜬 칸(캡션 아래가 거의 흰색)이 있음(그림은 남긴다) /
2 인자 문제(없는 안 폴더, base.glb 가 없는 사진, --photos-dir 에 없는 사진, --photo 3개 이상, 모르는 --view).
"""
from __future__ import annotations

import argparse
import contextlib
import functools
import html
import http.server
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eval_arms import BASELINE, REFERENCE_PHOTO, find_photos  # noqa: E402
from eval_board import MODEL_VIEWER, make_thumbnail  # noqa: E402

DEFAULT_EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
DEFAULT_ARMS = ("remove", "off", "keep", "remove+pad")   # exp-04 그림 순서: baseline | off | keep | remove+pad
VIEWS = {"front": "0deg 80deg auto", "side": "90deg 80deg auto"}   # theta 0 = +Z 쪽에서 봄 = GLB_SPEC 정면
MAX_PHOTOS = 2
CELL_W, CAPTION_H, VIEW_H = 400, 40, 400
CELL_H = CAPTION_H + VIEW_H
PHOTO_PX = 512
MAX_WIDTH = 1024
VIRTUAL_TIME_MS = 20000
EDGE_TIMEOUT_S = 120
DARK = 240              # 어느 채널이든 이 값 미만이면 흰 바탕이 아닌 픽셀
EMPTY_RATIO = 0.005     # 칸에서 그런 픽셀이 이 비율 미만이면 모델이 안 뜬 칸


class UsageError(Exception):
    pass


def photo_file(row: int) -> str:
    return f"photo_{row}.jpg"


def model_file(row: int, col: int) -> str:
    return f"model_{row}_{col}.glb"


def arm_caption(arm: str) -> str:
    return f"{arm} (기준)" if arm == BASELINE else arm


def window_size(n_arms: int, n_photos: int) -> tuple[int, int]:
    return (1 + n_arms) * CELL_W, n_photos * CELL_H


def build_html(photos: list[str], arms: list[str], view: str) -> str:
    """행 = photos 순서, 열 = 입력 사진 + arms 순서. 파일 이름은 photo_file·model_file(1부터)."""
    orbit = VIEWS[view]
    rows = []
    for r, photo in enumerate(photos, start=1):
        name = html.escape(photo)
        cells = [f'<div class="cell"><div class="cap">입력 사진 · {name}</div>'
                 f'<img src="{photo_file(r)}" alt="{name}"></div>']
        for c, arm in enumerate(arms, start=1):
            cells.append(
                f'<div class="cell"><div class="cap">{html.escape(arm_caption(arm))}</div>'
                f'<model-viewer src="{model_file(r, c)}" alt="{html.escape(arm)}" camera-orbit="{orbit}" '
                f'loading="eager" reveal="auto" shadow-intensity="1" exposure="1" interaction-prompt="none">'
                f'</model-viewer></div>')
        rows.append(f'<div class="row">{"".join(cells)}</div>')
    body = "\n".join(rows)
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<title>render_compare {html.escape(view)}</title>
<script type="module" src="{MODEL_VIEWER}"></script>
<style>
html, body {{ margin: 0; padding: 0; background: #fff; overflow: hidden; }}
.row {{ display: flex; }}
.cell {{ flex: none; width: {CELL_W}px; height: {CELL_H}px; }}
.cap {{ height: {CAPTION_H}px; line-height: {CAPTION_H}px; text-align: center; color: #222; white-space: nowrap;
        overflow: hidden; font: 600 20px "Malgun Gothic", system-ui, sans-serif; }}
.cell img {{ display: block; width: {CELL_W}px; height: {VIEW_H}px; object-fit: contain; }}
model-viewer {{ display: block; width: {CELL_W}px; height: {VIEW_H}px; background-color: #fff;
               --poster-color: #fff; --progress-bar-height: 0px; }}
</style>
</head>
<body>
{body}
</body>
</html>
"""


def check_inputs(eval_dir, photos_dir, photos: list[str], arms: list[str]) -> dict[str, Path]:
    """사진 이름 -> original.jpg. 문제를 모두 모아 UsageError 로 알린다."""
    problems = []
    if len(photos) > MAX_PHOTOS:
        problems.append(f"--photo 는 {MAX_PHOTOS}장까지다({len(photos)}장 받음, exp-04 4.1 5번은 대표 사진 2장)")
    if not arms:
        problems.append("--arms 가 비었다")
    eval_dir = Path(eval_dir)
    for arm in arms:
        if not (eval_dir / arm).is_dir():
            problems.append(f"--arms {arm}: 안 폴더가 없다 ({eval_dir / arm})")
            continue
        for photo in photos:
            if not (eval_dir / arm / photo / "base.glb").is_file():
                problems.append(f"--eval-dir 에 {arm}/{photo}/base.glb 가 없다")
    sources: dict[str, Path] = {}
    if not Path(photos_dir).is_dir():
        problems.append(f"--photos-dir 가 폴더가 아니다: {photos_dir}")
        return _raise_or(problems, sources)
    try:
        folders = {p.name: p.folder for p in find_photos(photos_dir, include_refused=True, log=lambda *_: None)}
    except SystemExit as e:
        problems.append(f"--photos-dir: {e}")
        return _raise_or(problems, sources)
    for photo in photos:
        src = folders[photo] / REFERENCE_PHOTO if photo in folders else None
        if src is None or not src.is_file():
            problems.append(f"--photos-dir 에 사진 {photo} 의 NN_{photo}/{REFERENCE_PHOTO} 가 없다")
        else:
            sources[photo] = src
    return _raise_or(problems, sources)


def _raise_or(problems: list[str], sources: dict[str, Path]) -> dict[str, Path]:
    if problems:
        raise UsageError("\n  ".join(problems))
    return sources


def prepare_site(site: Path, eval_dir: Path, sources: dict[str, Path], photos: list[str], arms: list[str],
                 view: str) -> None:
    site.mkdir(parents=True, exist_ok=True)
    for r, photo in enumerate(photos, start=1):
        make_thumbnail(sources[photo], site / photo_file(r), PHOTO_PX)
        for c, arm in enumerate(arms, start=1):
            shutil.copyfile(Path(eval_dir) / arm / photo / "base.glb", site / model_file(r, c))
    (site / "index.html").write_bytes(build_html(photos, arms, view).encode("utf-8"))


def edge_command(edge: Path, url: str, png: Path, size: tuple[int, int], profile: Path) -> list[str]:
    """Edge 헤드리스 한 번 실행. profile = 임시 폴더 안의 새 프로필(사용자 프로필을 건드리지 않고, 열려 있는 Edge 와 섞이지 않음)."""
    w, h = size
    return [str(edge), "--headless=new", f"--user-data-dir={profile}", "--no-first-run", "--no-default-browser-check",
            "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--hide-scrollbars",
            "--force-device-scale-factor=1", f"--window-size={w},{h}", f"--virtual-time-budget={VIRTUAL_TIME_MS}",
            f"--screenshot={png}", url]


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".glb": "model/gltf-binary"}

    def log_message(self, format, *args):  # noqa: A002  (base class signature)
        pass


@contextlib.contextmanager
def serve(folder: Path):
    """folder 를 127.0.0.1 임의 포트로 연다. index.html 주소를 준다."""
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0),
                                             functools.partial(_QuietHandler, directory=str(folder)))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}/index.html"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def capture(edge: Path, site: Path, png: Path, size: tuple[int, int], profile: Path, run=subprocess.run) -> str | None:
    """site 를 Edge 로 찍어 png 에 쓴다. 실패하면 이유를, 성공하면 None 을 준다."""
    with serve(site) as url:
        cmd = edge_command(edge, url, png, size, profile)
        try:
            proc = run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=EDGE_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            return f"Edge 가 {EDGE_TIMEOUT_S} s 안에 끝나지 않았다"
        except OSError as e:
            return f"Edge 를 실행하지 못했다: {e}"
    if not png.is_file():
        tail = [line for line in (proc.stderr or "").splitlines() if line.strip()][-3:]
        return f"Edge 가 그림을 만들지 못했다(종료 {proc.returncode})" + (": " + " / ".join(tail) if tail else "")
    if proc.returncode != 0:
        _warn(f"Edge 종료 코드 {proc.returncode}, 그림은 만들어졌다")
    return None


def _dark_ratio(region) -> float:
    from PIL import ImageChops  # noqa: WPS433

    r, g, b = region.convert("RGB").split()
    low = ImageChops.darker(ImageChops.darker(r, g), b)    # 픽셀마다 가장 어두운 채널
    total = region.width * region.height
    return sum(low.histogram()[:DARK]) / total if total else 0.0


def empty_cells(img, arms: list[str], rows: int = 1, caption: float = 0.0) -> list[str]:
    """모델이 안 뜬 안 이름(arms 순서). 가로를 1 + 안 수로 등분해 첫 칸(입력 사진)을 빼고, 세로는 rows 로 등분해 칸마다
    본다. caption = 행 높이 중 위쪽에서 빼는 비율(캡션 글자). 어느 칸이든 어두운 픽셀이 EMPTY_RATIO 미만이면 그 안이다."""
    cols = 1 + len(arms)
    w, h = img.size
    empty = []
    for c, arm in enumerate(arms, start=1):
        x0, x1 = round(c * w / cols), round((c + 1) * w / cols)
        for r in range(rows):
            y0, y1 = round((r + caption) * h / rows), round((r + 1) * h / rows)
            if _dark_ratio(img.crop((x0, y0, x1, y1))) < EMPTY_RATIO:
                empty.append(arm)
                break
    return empty


def shrink(img, max_width: int = MAX_WIDTH):
    """가로가 max_width 를 넘으면 비율을 지켜 max_width 로 줄인다. 아니면 그대로 돌려준다."""
    if img.width <= max_width:
        return img
    from PIL import Image  # noqa: WPS433

    return img.resize((max_width, round(img.height * max_width / img.width)), Image.LANCZOS)


def _warn(message: str) -> None:
    print(f"[render_compare] {message}", file=sys.stderr)


def _remove(path: Path) -> bool:
    """Edge 의 자식 프로세스가 잠깐 파일을 잡고 있을 수 있어 몇 번 다시 지운다."""
    for _ in range(10):
        shutil.rmtree(path, ignore_errors=True)
        if not path.exists():
            return True
        time.sleep(0.5)
    _warn(f"임시 폴더를 다 지우지 못했다: {path}")
    return False


def main(argv=None, run=subprocess.run) -> int:
    ap = argparse.ArgumentParser(prog="render_compare.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--eval-dir", required=True, help="eval_arms.py --out (<안>/<사진>/base.glb)")
    ap.add_argument("--photos-dir", required=True, help="preprocessBatch --out (NN_<사진>/original.jpg)")
    ap.add_argument("--photo", action="append", required=True, help=f"행 하나(예 madsen_1), {MAX_PHOTOS}번까지")
    ap.add_argument("--arms", default=",".join(DEFAULT_ARMS), help="열 순서, 쉼표로 (기본 %(default)s)")
    ap.add_argument("--view", required=True, choices=sorted(VIEWS))
    ap.add_argument("--out", required=True, help=f"PNG, 가로 <= {MAX_WIDTH} px")
    ap.add_argument("--edge", default=DEFAULT_EDGE, help="msedge.exe (기본 %(default)s)")
    ap.add_argument("--keep-html", action="store_true", help="임시 폴더(index.html·사진·GLB)를 지우지 않고 경로를 출력")
    a = ap.parse_args(argv)
    arms = [x.strip() for x in a.arms.split(",") if x.strip()]
    try:
        sources = check_inputs(a.eval_dir, a.photos_dir, a.photo, arms)
    except UsageError as e:
        ap.error(str(e))
    edge = Path(a.edge)
    if not edge.is_file():
        _warn(f"Edge 가 없다: {edge} (--edge 로 msedge.exe 경로를 준다)")
        return 1

    from PIL import Image  # noqa: WPS433

    size = window_size(len(arms), len(a.photo))
    work = Path(tempfile.mkdtemp(prefix="render_compare_"))
    site, shot = work / "site", work / "capture.png"
    try:
        prepare_site(site, Path(a.eval_dir), sources, a.photo, arms, a.view)
        problem = capture(edge, site, shot, size, work / "edge-profile", run)
        if problem:
            _warn(problem)
            return 1
        with Image.open(shot) as im:
            img = im.convert("RGB")
    finally:
        if a.keep_html:
            _remove(work / "edge-profile")
            print(f"[render_compare] 임시 폴더를 남겼다: {site} (python -m http.server --directory 로 연다)")
        else:
            _remove(work)

    if img.size != size:
        _warn(f"찍힌 크기 {img.width}x{img.height} 가 창 크기 {size[0]}x{size[1]} 와 다르다")
    empty = empty_cells(img, arms, rows=len(a.photo), caption=CAPTION_H / CELL_H)
    img = shrink(img)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "PNG")
    if empty:
        _warn(f"모델이 안 뜬 칸: {', '.join(empty)} (그림은 남겼다: {out})")
        return 1
    print(f"[render_compare] ok out={out} size={img.width}x{img.height} arms={','.join(arms)} "
          f"photos={','.join(a.photo)} view={a.view}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
