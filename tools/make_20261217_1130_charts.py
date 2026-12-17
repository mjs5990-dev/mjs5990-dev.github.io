#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — 2026-12-17 11:30 장중 시황용 차트 생성기

1) 코스피·코스닥 09:00~11:39 분봉 (시가 5,192.30 → 10:16 저점 5,103.24 → 11:38 5,136.85)
2) 업종 등락률 09:46 vs 11:38 (79개 업종)
3) 소프트웨어·보안 8종목 09:46 vs 11:38 + 코스피 수급 09:46 vs 11:37
4) 상한가 6종과 상승률 상위 — 등락률 + 거래대금

  python3 tools/make_20261217_1130_charts.py
"""

import json
import os
from datetime import datetime

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.ticker import FuncFormatter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "assets", "charts")
SRC = "/workspace/tmp/mk1217b/data"
IND = "/workspace/tmp/mk1217b"

FONT_CANDIDATES = [
    "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
]

INK = "#16202c"
NAVY = "#0e2a47"
GRID = "#e6e2d9"
UP = "#c02b26"
DOWN = "#1a5fa8"
RES = "#d9741a"
SUP = "#1f8a4c"
GREY = "#6b7480"
PAST = "#b9c0c8"

TAG = "2026-12-17-intraday-1130"
PREV_KOSPI = 5039.69
PREV_KOSDAQ = 732.52
MA20_KOSPI = 5103.54
MA5_KOSPI = 5119.28
MA5_KOSDAQ = 729.77
TODAY = (2026, 12, 17)


def setup_font():
    have = {f.name for f in fm.fontManager.ttflist}
    for fam in ("Noto Sans CJK KR", "NanumGothic", "Malgun Gothic", "WenQuanYi Zen Hei"):
        if fam in have:
            plt.rcParams["font.family"] = fam
            break
    else:
        for path in FONT_CANDIDATES:
            if os.path.exists(path):
                fm.fontManager.addfont(path)
                plt.rcParams["font.family"] = fm.FontProperties(fname=path).get_name()
                break
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["figure.dpi"] = 100
    plt.rcParams["savefig.dpi"] = 240


def save(fig, name):
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, name)
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("saved", path)


def load_min(name):
    rows = json.load(open(os.path.join(SRC, name + ".json")))
    if isinstance(rows, dict):
        rows = rows.get("priceInfo", [])
    return [(datetime.strptime(r["localDateTime"], "%Y%m%d%H%M%S"), float(r["currentPrice"])) for r in rows]


# ── 그림 1. 코스피·코스닥 09:00~11:39 ─────────────────────────────────────
def chart_index():
    kospi = load_min("min_kospi_p2")
    kosdaq = load_min("min_kosdaq_p2")
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13.0, 10.2), gridspec_kw={"height_ratios": [1.28, 1]})
    fig.patch.set_facecolor("white")

    x1 = [t for t, _ in kospi]
    y1 = [v for _, v in kospi]
    ax1.plot(x1, y1, color=NAVY, lw=2.0, zorder=4)
    ax1.axhline(MA5_KOSPI, color=SUP, ls=(0, (5, 3)), lw=1.3, zorder=2)
    ax1.text(datetime(*TODAY, 9, 58), MA5_KOSPI - 3.5, "5일선 5,119.28", fontsize=9.2, color=SUP, va="top",
             ha="left", bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.95))
    ax1.axhline(MA20_KOSPI, color="#2b8a5a", ls=(0, (2, 2)), lw=1.1, zorder=2)
    ax1.text(x1[-1], MA20_KOSPI - 4.0, "20일선 5,103.54 — 10:16 저점이 이 선을 0.30p 밑돌았다", fontsize=9.0,
             color="#2b8a5a", va="top", ha="right",
             bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none"))
    ax1.axhline(PREV_KOSPI, color="#9aa3ad", ls=(0, (2, 2)), lw=1.0, zorder=2)
    ax1.text(x1[0], PREV_KOSPI + 5.0, "전일 종가 5,039.69", fontsize=9.2, color=GREY, va="bottom", ha="left")

    # 09:47 (9시 30분 글 기준) 세로선
    t47 = datetime(*TODAY, 9, 47)
    ax1.axvline(t47, color=RES, lw=1.0, ls=(0, (1, 2)), zorder=3)
    ax1.text(t47, 5058, "09:47 5,137.76\n(9시 30분 글 기준)", fontsize=8.8, color=RES, ha="center", va="bottom",
             linespacing=1.35, bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.9))

    lo_i = min(range(len(y1)), key=lambda i: y1[i])
    ax1.scatter([x1[lo_i]], [y1[lo_i]], s=46, color=DOWN, zorder=7)
    ax1.annotate("10:16 저점 5,106.33\n(실시간 5,103.24)", xy=(x1[lo_i], y1[lo_i]), xytext=(12, -34),
                 textcoords="offset points", fontsize=9.4, color=DOWN, ha="left", va="top", linespacing=1.4,
                 bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.92))
    after = [(t, v) for t, v in kospi if t > datetime(*TODAY, 10, 17)]
    hi_t, hi_v = max(after, key=lambda z: z[1])
    ax1.scatter([hi_t], [hi_v], s=46, color=RES, zorder=7)
    ax1.annotate("11:22 고점 " + format(hi_v, ",.2f"), xy=(hi_t, hi_v), xytext=(-6, 16), textcoords="offset points",
                 fontsize=9.6, color=RES, ha="right", va="bottom",
                 bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.92))
    ax1.scatter([x1[-1]], [y1[-1]], s=58, color=UP, zorder=8)

    ax1.set_ylim(5020, 5225)
    ax1.text(0.012, 0.955,
             "시가 5,192.30 (+3.03%) = 장중 고점 · 10:16 저점 5,103.24 (시가 대비 −1.72%)\n"
             "11:38 5,136.85 (+1.93%, 1분봉 마지막 11:39 5,142.47) · 5일선 5,119.28 위 17.57p · 20일선 5,103.54 위 33.31p",
             transform=ax1.transAxes, fontsize=9.5, color="#4a5460", ha="left", va="top", linespacing=1.55,
             bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#e0dbd2", alpha=0.94))
    ax1.set_ylabel("코스피", fontsize=10.5, labelpad=8)
    ax1.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax1.grid(axis="y", color=GRID, lw=0.9)
    ax1.set_axisbelow(True)
    for spine in ("top", "right"):
        ax1.spines[spine].set_visible(False)
    ax1.set_title("코스피 — 시가에서 89p 밀렸다가 5,150을 되찾고 5,136.85 (+1.93%)", fontsize=12.4,
                  color=NAVY, fontweight="bold", pad=12, loc="left")

    x2 = [t for t, _ in kosdaq]
    y2 = [v for _, v in kosdaq]
    ax2.plot(x2, y2, color="#2b6f6a", lw=2.0, zorder=4)
    ax2.axhline(MA5_KOSDAQ, color=SUP, ls=(0, (5, 3)), lw=1.2, zorder=2)
    ax2.text(x2[0], MA5_KOSDAQ + 0.45, "5일선 729.77", fontsize=9.0, color=SUP, va="bottom", ha="left")
    ax2.axhline(PREV_KOSDAQ, color="#9aa3ad", ls=(0, (2, 2)), lw=1.0, zorder=2)
    ax2.text(x2[-1], PREV_KOSDAQ + 0.35, "전일 종가 732.52", fontsize=9.0, color=GREY, va="bottom", ha="right")
    ax2.axvline(t47, color=RES, lw=1.0, ls=(0, (1, 2)), zorder=3)

    hi2 = max(range(len(y2)), key=lambda i: y2[i])
    lo2 = min(range(len(y2)), key=lambda i: y2[i])
    ax2.set_ylim(728.4, 748.6)
    ax2.scatter([x2[hi2]], [y2[hi2]], s=44, color=RES, zorder=7)
    ax2.annotate("09:05 고점 %.2f" % y2[hi2], xy=(x2[hi2], y2[hi2]), xytext=(12, 10),
                 textcoords="offset points", fontsize=9.4, color=RES, ha="left", va="bottom")
    ax2.scatter([x2[lo2]], [y2[lo2]], s=42, color=DOWN, zorder=7)
    ax2.annotate("10:17 저점 %.2f" % y2[lo2], xy=(x2[lo2], y2[lo2]), xytext=(12, -12),
                 textcoords="offset points", fontsize=9.4, color=DOWN, ha="left", va="top")
    hi2b = [(t, v) for t, v in kosdaq if t > datetime(*TODAY, 10, 20)]
    ax2.annotate("10:57 반등 고점 %.2f" % max(h for _, h in hi2b),
                 xy=(max(hi2b, key=lambda z: z[1])[0], max(h for _, h in hi2b)), xytext=(6, 12),
                 textcoords="offset points", fontsize=9.2, color="#8a4a10", ha="left", va="bottom",
                 bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.9))
    ax2.scatter([x2[-1]], [y2[-1]], s=54, color=UP, zorder=8)
    ax2.annotate("11:38 %.2f" % y2[-1], xy=(x2[-1], y2[-1]), xytext=(6, -16), textcoords="offset points",
                 fontsize=10.0, color=UP, fontweight="bold", ha="right", va="top",
                 bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.92))
    ax2.set_ylabel("코스닥", fontsize=10.5, labelpad=8)
    ax2.grid(axis="y", color=GRID, lw=0.9)
    ax2.set_axisbelow(True)
    for spine in ("top", "right"):
        ax2.spines[spine].set_visible(False)
    ax2.set_title("코스닥 — 741.91로 출발해 09:05 745.21, 10:17 735.24까지 오간 뒤 739.38 (+0.94%)", fontsize=11.8,
                  color="#1b4f4b", fontweight="bold", pad=10, loc="left")

    start = datetime(*TODAY, 8, 58)
    end = datetime(*TODAY, 11, 42)
    ticks = [datetime(*TODAY, h, m) for h, m in [(9, 0), (9, 30), (10, 0), (10, 30), (11, 0), (11, 30)]]
    for a in (ax1, ax2):
        a.set_xlim(start, end)
        a.set_xticks(ticks)
        a.set_xticklabels([t.strftime("%H:%M") for t in ticks], fontsize=9.4)
    fig.text(0.01, -0.01,
             "1분봉 종가 기준. 표의 실시간 값(코스피 5,136.85·코스닥 739.38)과는 집계 시점이 달라 소수점·포인트가 다를 수 있습니다.",
             fontsize=8.7, color=GREY)
    save(fig, TAG + "-index.png")


# ── 그림 2. 업종 등락률 09:46 vs 11:38 ───────────────────────────────────
def chart_sectors():
    a = json.load(open(os.path.join(IND, "ind_0946.json")))
    b = json.load(open(os.path.join(IND, "ind_1138.json")))
    top = sorted(b.items(), key=lambda z: -z[1])[:6]
    bot = sorted(b.items(), key=lambda z: z[1])[:6]
    sel = list(reversed(bot)) + list(reversed(top))

    fig, ax = plt.subplots(figsize=(12.2, 7.6))
    fig.patch.set_facecolor("white")
    ys = list(range(len(sel)))
    vals = [v for _, v in sel]
    ax.barh(ys, vals, color=[UP if v > 0 else DOWN for v in vals], height=0.56, zorder=3, alpha=0.88)
    ax.scatter([a.get(n, 0) for n, _ in sel], ys, s=52, color="#3d4854", zorder=6,
               label="09:46 값")
    ax.set_yticks(ys)
    ax.set_yticklabels([n for n, _ in sel], fontsize=10.0)
    ax.tick_params(axis="y", length=0)
    ax.axvline(0, color="#8b939c", lw=1.0, zorder=4)
    for y, (n, v) in zip(ys, sel):
        prev = a.get(n, 0)
        delta = v - prev
        if v >= 0:
            xt, ha = max(v, prev) + 0.24, "left"
        else:
            xt, ha = min(v, prev) - 0.24, "right"
        ax.text(xt, y + 0.06, "%+.2f%% (%+.2f%%p)" % (v, delta), va="center", ha=ha, fontsize=9.4,
                color=UP if v > 0 else DOWN, fontweight="bold")
        ax.text(a.get(n, 0), y - 0.34, "09:46 %+.2f%%" % a.get(n, 0), va="center",
                ha="center", fontsize=8.0, color="#55606c")
    ax.set_xlim(-6.8, 13.4)
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.set_xlabel("업종 등락률 — 막대가 11:38, 점이 09:46 (79개 업종 가운데 09:46 52개 상승 → 11:38 43개 상승)",
                  fontsize=9.8, labelpad=8)
    ax.set_title("두 시간 사이에 벌어진 것 — 소프트웨어 +5.81%→+10.07%, 보험 +5%대→+7%대, 게임·방송은 더 내렸다",
                 fontsize=12.0, color=NAVY, fontweight="bold", pad=12, loc="left")
    fig.text(0.01, -0.02,
             "네이버금융 업종 분류(79개). 생명보험(3종)·판매업체(9종)·담배(1종)처럼 종목 수가 적은 업종은 한 종목으로 등락률이 만들어집니다.",
             fontsize=8.6, color=GREY)
    save(fig, TAG + "-sectors.png")


# ── 그림 3. 보안주 09:46 vs 11:38 + 코스피 수급 ─────────────────────────
def chart_security_flow():
    sec = [("엔키화이트햇", 9.74, 19.63), ("안랩", 13.67, 21.43), ("윈스테크넷", 4.27, 25.27),
           ("파이오링크", 11.34, 21.86), ("E8", 22.34, 22.71), ("라온시큐어", 6.21, 15.32),
           ("휴네시온", 6.38, 10.28), ("지니언스", 2.98, 8.43)]
    sec.sort(key=lambda z: -z[2])

    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(14.6, 7.2), gridspec_kw={"width_ratios": [1.18, 1.0]})
    fig.patch.set_facecolor("white")

    ys = list(range(len(sec)))[::-1]
    h = 0.36
    ax.barh([y + h / 2 for y in ys], [z[1] for z in sec], height=h, color=PAST, zorder=3, label="09:46")
    ax.barh([y - h / 2 for y in ys], [z[2] for z in sec], height=h, color=UP, zorder=3, label="11:38")
    ax.set_yticks(ys)
    ax.set_yticklabels([z[0] for z in sec], fontsize=10.0)
    ax.tick_params(axis="y", length=0)
    for y, z in zip(ys, sec):
        ax.text(z[1] + 0.4, y + h / 2, "%+.2f%%" % z[1], va="center", ha="left", fontsize=8.6, color="#4a5460")
        ax.text(z[2] + 0.4, y - h / 2, "%+.2f%%" % z[2], va="center", ha="left", fontsize=9.2, color=UP,
                fontweight="bold")
        ax.text(32.0, y, "%+.2f%%p" % (z[2] - z[1]), va="center", ha="right", fontsize=8.8, color=NAVY)
    ax.text(32.0, len(sec) - 0.26, "09:46→11:38", va="center", ha="right", fontsize=8.4, color=GREY)
    ax.set_xlim(0, 33.0)
    ax.set_xticks([0, 10, 20, 30])
    ax.set_xticklabels(["0%", "+10%", "+20%", "+30%"], fontsize=9.0)
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.set_title("정보보안 8종목 — 두 시간 만에 등락률이 2~5배로", fontsize=11.8, color=NAVY,
                 fontweight="bold", pad=10, loc="left")

    labels = ["개인", "외국인", "기관", "프로그램"]
    old = [17, -1502, 1423, 1081]
    new = [-1242, -3680, 4751, 1343]
    delta = [n - o for o, n in zip(old, new)]
    xs = list(range(len(labels)))
    ax2.bar(xs, delta, width=0.54, color=[UP if v > 0 else DOWN for v in delta], zorder=3)
    ax2.axhline(0, color="#8b939c", lw=1.0, zorder=4)
    for x, d, o, n in zip(xs, delta, old, new):
        ax2.text(x, d + (140 if d >= 0 else -140), f"{d:+,}억", ha="center",
                 va="bottom" if d >= 0 else "top", fontsize=9.6,
                 color=UP if d > 0 else DOWN, fontweight="bold")
        ax2.text(x, d + (410 if d >= 0 else -410), f"{o:+,} → {n:+,}",
                 ha="center", va="bottom" if d >= 0 else "top", fontsize=8.4, color="#55606c")
    ax2.set_xticks(xs)
    ax2.set_xticklabels(labels, fontsize=10.2)
    ax2.set_ylim(-3050, 4450)
    ax2.set_yticks([-2000, -1000, 0, 1000, 2000, 3000, 4000])
    ax2.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax2.grid(axis="y", color=GRID, lw=0.9)
    ax2.set_axisbelow(True)
    for spine in ("top", "right"):
        ax2.spines[spine].set_visible(False)
    ax2.set_title("코스피 수급 — 두 시간 사이 기관 +3,328억, 외국인 −2,178억", fontsize=11.6,
                  color=NAVY, fontweight="bold", pad=10, loc="left")
    ax2.set_ylabel("09:46 → 11:37 순매수 변화 (억원)", fontsize=9.4, labelpad=6)

    fig.text(0.01, -0.02,
             "왼쪽은 네이버금융 종목 등락률(전일 종가 대비, 거래소 집계)로 회색 막대가 09:46, 빨간 막대가 11:38입니다. "
             "오른쪽 막대는 한국거래소 집계 순매수가 09:46에서 11:37:58 사이 얼마나 달라졌는지(억원)이고, 작은 글씨가 두 시점의 값입니다. "
             "프로그램은 차익+비차익 합계. 매수·매도 의견이 아닙니다.",
             fontsize=8.6, color=GREY)
    save(fig, TAG + "-security.png")


# ── 그림 4. 상한가 6종과 상승률 상위 ─────────────────────────────────────
def chart_leaders():
    items = [("대호특수강우", 30.00, 0.4), ("피엔티엠에스", 30.00, 9.1), ("뉴온", 30.00, 3.8),
             ("삼기", 29.87, 84.9), ("자화전자", 29.83, 250.7), ("대호특수강", 29.83, 7.4),
             ("윈스테크넷", 25.27, 739.3), ("파이오링크", 21.86, 83.6), ("안랩", 21.43, 2400.0),
             ("엔키화이트햇", 19.63, 4035.0)]
    fig, ax = plt.subplots(figsize=(12.8, 7.2))
    fig.patch.set_facecolor("white")
    ys = list(range(len(items)))[::-1]
    vals = [z[1] for z in items]
    ax.barh(ys, vals, color=[RES if z[1] >= 29.8 else UP for z in items], height=0.58, zorder=3)
    ax.set_yticks(ys)
    ax.set_yticklabels([z[0] for z in items], fontsize=10.6)
    ax.tick_params(axis="y", length=0)
    for y, z in zip(ys, items):
        ax.text(z[1] - 0.6, y, "+%.2f%%" % z[1], va="center", ha="right", fontsize=10.0, color="white",
                fontweight="bold")
        ax.text(35.6, y, ("%s억" % format(int(round(z[2])), ",")) if z[2] >= 10 else ("%.1f억" % z[2]),
                va="center", ha="right", fontsize=9.8, color=NAVY)
    ax.text(35.6, len(items) - 0.3, "거래대금", va="center", ha="right", fontsize=9.2, color=GREY)
    ax.set_xlim(0, 36.6)
    ax.set_xticks([0, 10, 20, 30])
    ax.set_xticklabels(["0%", "+10%", "+20%", "+30%"], fontsize=9.2)
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.set_title("11:38 상한가 6종과 상승률 상위 — 주황이 상한가, 대금 4,035억은 엔키화이트햇",
                 fontsize=12.0, color=NAVY, fontweight="bold", pad=12, loc="left")
    fig.text(0.01, -0.02,
             "등락률은 전일 종가 대비, 거래대금은 정규장 누적(한국거래소 집계·네이버금융). "
             "상한가는 코스피 1종(자화전자)·코스닥 5종이며 거래소 집계 상한가 수와 일치합니다. 매수·매도 의견이 아닙니다.",
             fontsize=8.6, color=GREY)
    save(fig, TAG + "-leaders.png")


if __name__ == "__main__":
    setup_font()
    chart_index()
    chart_sectors()
    chart_security_flow()
    chart_leaders()
