"""Forest plots of the paired differences in metrics/results.csv (values copied from records/).

Color = direction of the 95% CI relative to 0 (blue = better, red = worse, gray = CI contains 0);
the verdict text is printed on every row so color is never the only cue.
Hollow marker = post-hoc / exploratory row, or a run outside the preregistered stopping rule.
"""
import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D

SERIES_DIR = Path(sys.argv[1])
rows = {int(r["id"]): r for r in csv.DictReader(open(SERIES_DIR / "metrics/results.csv", encoding="utf-8"))}

# font with Hangul
for f in font_manager.findSystemFonts():
    if "NotoSansCJK-Regular" in f:
        font_manager.fontManager.addfont(f)
plt.rcParams["font.family"] = "Noto Sans CJK JP"
plt.rcParams["axes.unicode_minus"] = False

INK, INK2, GRID, AXIS, SURF = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#ffffff"
BETTER, NODIFF, WORSE = "#257de0", "#8a8a8a", "#ec4647"


def status(r):
    lo, hi = float(r["ci_low"]), float(r["ci_high"])
    hb = r["better"] == "higher"
    if (hb and lo > 0) or (not hb and hi < 0):
        return BETTER
    if (hb and hi < 0) or (not hb and lo > 0):
        return WORSE
    return NODIFF


def panel(ax, title, items, unit, better):
    """items: list of (row_id, label, short_verdict, posthoc)"""
    n = len(items)
    ys = list(range(n))[::-1]
    for y, (rid, label, verdict, posthoc) in zip(ys, items):
        r = rows[rid]
        d, lo, hi = float(r["diff"]), float(r["ci_low"]), float(r["ci_high"])
        c = status(r)
        ax.plot([lo, hi], [y, y], color=c, lw=2, solid_capstyle="round", zorder=2)
        ax.plot([d], [y], marker="o", ms=9, mec=c, mew=2,
                mfc=(SURF if posthoc else c), zorder=3)
        fmt = lambda v: v.replace("-", "\u2212")
        ax.text(1.02, y, f"{fmt(r['diff'])}  [{fmt(r['ci_low'])}, {fmt(r['ci_high'])}]   {verdict}",
                transform=ax.get_yaxis_transform(), va="center", ha="left", fontsize=9.5, color=INK)
    ax.set_yticks(ys)
    ax.set_yticklabels([it[1] for it in items], fontsize=10, color=INK)
    ax.axvline(0, color=INK2, lw=1, zorder=1)
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for s in ["top", "right", "left"]:
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    ax.tick_params(axis="x", colors=INK2, labelsize=9)
    ax.tick_params(axis="y", length=0)
    arrow = "좋아짐 →" if better == "higher" else "← 좋아짐"
    ax.set_xlabel(f"{unit}   ({arrow})", fontsize=9.5, color=INK2)
    ax.set_title(title, loc="left", fontsize=11, color=INK, pad=8)
    ax.set_ylim(-0.6, n - 0.4)


def legend(fig):
    h = [Line2D([0], [0], color=BETTER, marker="o", lw=2, ms=8, label="좋아짐 (95% CI가 0을 안 지남)"),
         Line2D([0], [0], color=NODIFF, marker="o", lw=2, ms=8, label="차이 없음 (CI가 0을 지남)"),
         Line2D([0], [0], color=WORSE, marker="o", lw=2, ms=8, label="나빠짐"),
         Line2D([0], [0], color=INK2, marker="o", mfc=SURF, lw=0, ms=8, mew=2, label="속이 빈 점 = 사후 탐색 · 규칙 밖 참고")]
    fig.legend(handles=h, loc="lower left", ncol=4, frameon=False, fontsize=9, labelcolor=INK,
               bbox_to_anchor=(0.01, 0.0))


def save(fig, name):
    out = SERIES_DIR / "figures" / name
    fig.savefig(out, dpi=100, facecolor=SURF)
    print("wrote", out)


# ---- Figure 1: photo-likeness scores (appearance) ----
fig, axes = plt.subplots(2, 1, figsize=(10.24, 6.6), gridspec_kw={"height_ratios": [5, 6]})
fig.subplots_adjust(left=0.20, right=0.60, top=0.86, bottom=0.12, hspace=0.42)
fig.suptitle("사진과 얼마나 닮았나 — AnimalLift(c1) 대비 짝지은 차이와 95% 신뢰구간",
             x=0.01, y=0.985, ha="left", fontsize=12.5, color=INK)
panel(axes[0], "Oxford-IIIT Pet 50장 · 입력 사진 기준", [
    (4, "c2 − c1  보정", "좋아짐 (아주 작음)", False),
    (3, "c3 − c1  디퓨전 입력", "차이 없음", False),
    (6, "c4 − c1  디퓨전 + 보정", "차이 없음", False),
    (8, "c5 − c3  디퓨전 그림에 보정", "차이 없음", False),
    (9, "c6 − c3  TripoSG 맞춤", "차이 없음", False),
], "털 포함 MV-CLIP 차이", "higher")
panel(axes[1], "CoP3D 37마리 · 안 본 방향 사진 기준", [
    (13, "c2 − c1  보정", "차이 없음", False),
    (14, "c3 − c1  디퓨전 입력", "차이 없음 (경계)", False),
    (16, "c4 − c1  디퓨전 + 보정", "차이 없음 (경계)", False),
    (17, "c6b − c3  TripoSG 맞춤", "나빠짐", False),
    (18, "m3t1 − c1  모양 c3 + 겉모습 c1", "차이 없음", False),
    (21, "고르기 − c1  (c1~c4 중)", "좋아짐 · 사후 계산", True),
], "맞는 방향 CLIP(털 포함) 차이", "higher")
legend(fig)
save(fig, "fig1_photo_scores.png")
plt.close(fig)

# ---- Figure 2: shape accuracy and view consistency ----
fig, axes = plt.subplots(3, 1, figsize=(10.24, 7.4), gridspec_kw={"height_ratios": [3, 4, 3]})
fig.subplots_adjust(left=0.20, right=0.60, top=0.86, bottom=0.12, hspace=0.75)
fig.suptitle("체형 · 방향 일관성 — 정답 체형이나 '같은 개 = 같은 몸'으로 잰 결과",
             x=0.01, y=0.985, ha="left", fontsize=12.5, color=INK)
panel(axes[0], "합성 쌍둥이 40장 · 정답 체형과의 오차", [
    (25, "(자 점검) c1 − 템플릿", "자 통과: 체형을 잼", False),
    (28, "c3 − c1  디퓨전 입력", "나빠짐", False),
    (34, "c2 − c1  보정", "나빠짐", False),
], "몸 PA-MPVPE 차이 (%p)", "lower")
panel(axes[1], "BITE 24마리 × 5방향 · 같은 개끼리 메시가 일정한가", [
    (30, "c3 − c1  디퓨전 입력", "좋아짐 (개들도 비슷해짐)", False),
    (31, "c2 − c1  보정", "나빠짐", False),
    (32, "c4 − c3  디퓨전 위 보정", "나빠짐", False),
    (33, "c4 − c1  디퓨전 + 보정", "나빠짐", False),
], "방향 일관성 r 차이", "higher")
panel(axes[2], "3DDogs 31마리 · 마커로 잰 실제 몸 비율", [
    (27, "(자 점검) c1 − 템플릿", "c1이 비율을 못 따라감", False),
    (29, "c2 − c1  보정", "차이 없음", False),
    (36, "c3 − c1  디퓨전 입력", "차이 없음 · 규칙 밖 참고", True),
], "비율 오차 차이 (정답 표준편차 단위)", "lower")
legend(fig)
save(fig, "fig2_shape_consistency.png")
plt.close(fig)
