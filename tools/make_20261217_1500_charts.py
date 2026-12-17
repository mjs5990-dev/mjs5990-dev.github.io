#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — 2026-12-17 15:00 장중 시황용 차트 생성기

1) 코스피·코스닥 09:00~15:10 분봉 (시가 5,192.30 → 10:16 저점 5,103.24 → 15:10 5,153.79)
2) 업종 등락률 09:46·11:38·15:10 (79개 업종)
3) 보안 4종목 장중 등락률 추이 + 코스피 수급 11:38 → 15:10 변화
4) 상한가 6종과 상승률 상위 — 등락률 + 거래대금

  python3 tools/make_20261217_1500_charts.py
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
SRC = "/workspace/tmp/mk1217c/data"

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
PAST2 = "#7d8792"

TAG = "2026-12-17-intraday-1500"
PREV_KOSPI = 5039.69
PREV_KOSDAQ = 732.52
MA5_KOSPI = 5119.28
MA20_KOSPI = 5103.54
MA5_KOSDAQ = 729.77
TODAY = (2026, 12, 17)

# 종목: 전일 종가
PREV = {"안랩": 245000.0, "엔키화이트햇": 64700.0, "윈스테크넷": 18500.0, "지니언스": 60500.0,
        "E8": 1629.0}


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


def pct_series(name, prev):
    rows = load_min(name)
    return [(t, (v / prev - 1.0) * 100.0) for t, v in rows]


# ── 그림 1. 코스피·코스닥 09:00~15:10 ─────────────────────────────────────
def chart_index():
    kospi = load_min("min_kospi_p3")
    kosdaq = load_min("min_kosdaq_p3")
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13.4, 10.6), gridspec_kw={"height_ratios": [1.3, 1]})
    fig.patch.set_facecolor("white")

    x1 = [t for t, _ in kospi]
    y1 = [v for _, v in kospi]
    ax1.plot(x1, y1, color=NAVY, lw=1.9, zorder=4)
    ax1.axhline(MA5_KOSPI, color=SUP, ls=(0, (5, 3)), lw=1.2, zorder=2)
    ax1.text(datetime(*TODAY, 9, 3), MA5_KOSPI - 4.0, "5일선 5,119.28", fontsize=9.0, color=SUP, va="top", ha="left",
             bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.95))
    ax1.axhline(MA20_KOSPI, color="#2b8a5a", ls=(0, (2, 2)), lw=1.0, zorder=2)
    ax1.text(datetime(*TODAY, 9, 3), MA20_KOSPI - 3.0, "20일선 5,103.54", fontsize=8.8, color="#2b8a5a",
             va="top", ha="left", bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.95))
    ax1.axhline(PREV_KOSPI, color="#9aa3ad", ls=(0, (2, 2)), lw=1.0, zorder=2)
    ax1.text(x1[-1], PREV_KOSPI - 4.0, "전일 종가 5,039.69", fontsize=9.0, color=GREY, va="top", ha="right")

    for hm, lab in [((9, 47), "09:47 5,137.76"), ((11, 38), "11:38 5,136.85")]:
        t = datetime(*TODAY, *hm)
        ax1.axvline(t, color=RES, lw=1.0, ls=(0, (1, 2)), zorder=3)
        ax1.text(t, 5008, lab + "\n(앞선 글 기준)", fontsize=8.6, color=RES, ha="center", va="bottom",
                 linespacing=1.3, bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.9))

    lo_i = min(range(len(y1)), key=lambda i: y1[i])
    ax1.scatter([x1[lo_i]], [y1[lo_i]], s=44, color=DOWN, zorder=7)
    ax1.annotate("12:39 오후 저점 5,105.20\n20일선 5,103.54 위에서 멈췄다", xy=(x1[lo_i], y1[lo_i]), xytext=(12, -30),
                 textcoords="offset points", fontsize=9.0, color=DOWN, ha="left", va="top", linespacing=1.4,
                 bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.92))
    t16 = datetime(*TODAY, 10, 16)
    v16 = [v for t, v in kospi if t == t16][0]
    ax1.scatter([t16], [v16], s=38, color="#5b7fa6", zorder=7)
    ax1.annotate("10:16 오전 저점 5,106.33\n(실시간 5,103.24)", xy=(t16, v16), xytext=(-14, -32),
                 textcoords="offset points", fontsize=8.8, color="#5b7fa6", ha="right", va="top", linespacing=1.35,
                 bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.9))

    ax1.scatter([x1[-1]], [y1[-1]], s=60, color=UP, zorder=8)
    ax1.annotate("15:10 실시간 5,153.79 (+2.26%)\n(1분봉 마지막 5,149.61)", xy=(x1[-1], y1[-1]), xytext=(-10, 18),
                 textcoords="offset points", fontsize=9.8, color=UP, fontweight="bold", ha="right", va="bottom",
                 linespacing=1.4, bbox=dict(boxstyle="round,pad=0.22", fc="white", ec="none", alpha=0.92))
    ax1.text(0.012, 0.96,
             "시가 5,192.30 (+3.03%) = 장중 고점 · 오전 저점 5,103.24(10:16) · 오후 저점 5,105.20(12:39)\n"
             "15:10 5,153.79 (+114.10p, +2.26%) — 5일선 위 34.51p · 20일선 위 50.25p",
             transform=ax1.transAxes, fontsize=9.4, color="#4a5460", ha="left", va="top", linespacing=1.55,
             bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#e0dbd2", alpha=0.94))
    ax1.set_ylim(5002, 5232)
    ax1.set_ylabel("코스피", fontsize=10.5, labelpad=8)
    ax1.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax1.grid(axis="y", color=GRID, lw=0.9)
    ax1.set_axisbelow(True)
    for spine in ("top", "right"):
        ax1.spines[spine].set_visible(False)
    ax1.set_title("코스피 — 20일선을 오전과 오후 두 번 시험하고 5,150 위로 올라섰다", fontsize=12.4,
                  color=NAVY, fontweight="bold", pad=12, loc="left")

    x2 = [t for t, _ in kosdaq]
    y2 = [v for _, v in kosdaq]
    ax2.plot(x2, y2, color="#2b6f6a", lw=1.9, zorder=4)
    ax2.axhline(MA5_KOSDAQ, color=SUP, ls=(0, (5, 3)), lw=1.2, zorder=2)
    ax2.text(x2[0], MA5_KOSDAQ + 0.35, "5일선 729.77", fontsize=9.0, color=SUP, va="bottom", ha="left")
    ax2.axhline(PREV_KOSDAQ, color="#9aa3ad", ls=(0, (2, 2)), lw=1.0, zorder=2)
    ax2.text(x2[-1], PREV_KOSDAQ + 0.3, "전일 종가 732.52", fontsize=9.0, color=GREY, va="bottom", ha="right")
    for hm in [(9, 47), (11, 38)]:
        ax2.axvline(datetime(*TODAY, *hm), color=RES, lw=1.0, ls=(0, (1, 2)), zorder=3)

    hi2 = max(range(len(y2)), key=lambda i: y2[i])
    lo2 = min(range(len(y2)), key=lambda i: y2[i])
    ax2.scatter([x2[hi2]], [y2[hi2]], s=42, color=RES, zorder=7)
    ax2.annotate("09:05 고점 %.2f" % y2[hi2], xy=(x2[hi2], y2[hi2]), xytext=(10, 10),
                 textcoords="offset points", fontsize=9.2, color=RES, ha="left", va="bottom")
    ax2.scatter([x2[lo2]], [y2[lo2]], s=40, color=DOWN, zorder=7)
    ax2.annotate("10:17 저점 %.2f" % y2[lo2], xy=(x2[lo2], y2[lo2]), xytext=(10, -12),
                 textcoords="offset points", fontsize=9.2, color=DOWN, ha="left", va="top")
    ax2.scatter([x2[-1]], [y2[-1]], s=54, color=UP, zorder=8)
    ax2.annotate("15:10 %.2f (+1.24%%)" % y2[-1], xy=(x2[-1], y2[-1]), xytext=(-8, 14), textcoords="offset points",
                 fontsize=9.8, color=UP, fontweight="bold", ha="right", va="bottom",
                 bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.92))
    ax2.set_ylim(726.5, 749.5)
    ax2.set_ylabel("코스닥", fontsize=10.5, labelpad=8)
    ax2.grid(axis="y", color=GRID, lw=0.9)
    ax2.set_axisbelow(True)
    for spine in ("top", "right"):
        ax2.spines[spine].set_visible(False)
    ax2.set_title("코스닥 — 745.21로 열어 735.24까지 밀렸다가 741.58, 오후에도 시가 아래", fontsize=11.8,
                  color="#1b4f4b", fontweight="bold", pad=10, loc="left")

    start = datetime(*TODAY, 8, 58)
    end = datetime(*TODAY, 15, 14)
    ticks = [datetime(*TODAY, h, m) for h, m in
             [(9, 0), (9, 30), (10, 0), (10, 30), (11, 0), (11, 30), (12, 0), (12, 30), (13, 0), (13, 30), (14, 0), (14, 30), (15, 0)]]
    for a in (ax1, ax2):
        a.set_xlim(start, end)
        a.set_xticks(ticks)
        a.set_xticklabels([t.strftime("%H:%M") for t in ticks], fontsize=8.8)
    fig.text(0.01, -0.01,
             "1분봉 종가 기준(09:00~15:10). 표의 실시간 값(코스피 5,153.79·코스닥 741.58)과는 집계 시점이 달라 소수점·포인트가 다를 수 있습니다.",
             fontsize=8.6, color=GREY)
    save(fig, TAG + "-index.png")


# ── 그림 2. 업종 등락률 09:46 · 11:38 → 15:10 ────────────────────────────
def chart_sectors():
    # 앞선 두 글(09:30·11:30)에서 실제로 쓴 값만 넣는다. 모르는 값은 None으로 두고 점을 찍지 않는다.
    a = {"소프트웨어": 5.81, "전자제품": 2.59, "손해보험": 5.27, "생명보험": 4.40, "건강관리기술": None,
         "IT서비스": None, "반도체와반도체장비": 3.04, "통신장비": None, "복합기업": 2.15, "전기장비": None,
         "전자장비와기기": 2.23, "증권": 2.02, "건설": None,
         "방송과엔터테인먼트": -0.52, "게임엔터테인먼트": -1.08, "건강관리장비와용품": -1.25, "우주항공과국방": -1.09,
         "항공사": -0.71, "판매업체": -2.37}
    b = {"소프트웨어": 10.07, "전자제품": 5.76, "손해보험": 6.80, "생명보험": 7.76, "건강관리기술": None,
         "IT서비스": 2.64, "반도체와반도체장비": 3.07, "통신장비": 3.16, "복합기업": 3.43, "전기장비": 2.64,
         "전자장비와기기": 2.89, "증권": 2.25, "건설": 2.24,
         "방송과엔터테인먼트": -2.57, "게임엔터테인먼트": -2.25, "건강관리장비와용품": -2.04, "우주항공과국방": -1.90,
         "항공사": -1.76, "판매업체": -1.69}
    c = json.load(open(os.path.join(SRC, "industry_p3.json")))
    now = {}
    for r in c["groups"]:
        try:
            now[r["name"]] = float(str(r["changeRate"]).replace("+", "").replace(",", ""))
        except Exception:
            pass

    top = sorted(now.items(), key=lambda z: -z[1])[:6]
    bot = sorted(now.items(), key=lambda z: z[1])[:6]
    sel = list(reversed(bot)) + list(reversed(top))

    fig, ax = plt.subplots(figsize=(12.4, 7.8))
    fig.patch.set_facecolor("white")
    ys = list(range(len(sel)))
    vals = [v for _, v in sel]
    ax.barh(ys, vals, color=[UP if v > 0 else DOWN for v in vals], height=0.54, zorder=3, alpha=0.88)
    xb = [(y, b[n]) for y, (n, _) in zip(ys, sel) if b.get(n) is not None]
    xa = [(y, a[n]) for y, (n, _) in zip(ys, sel) if a.get(n) is not None]
    ax.scatter([v for _, v in xb], [y + 0.02 for y, _ in xb], s=48, color=PAST2, zorder=6, label="11:38 값")
    ax.scatter([v for _, v in xa], [y - 0.02 for y, _ in xa], s=34, color="#3d4854", zorder=6,
               label="09:46 값", marker="D")
    ax.set_yticks(ys)
    ax.set_yticklabels([n for n, _ in sel], fontsize=10.0)
    ax.tick_params(axis="y", length=0)
    ax.axvline(0, color="#8b939c", lw=1.0, zorder=4)
    for y, (n, v) in zip(ys, sel):
        prev = b.get(n)
        pts = [v] + [x for x in (prev, a.get(n)) if x is not None]
        if v >= 0:
            xt, ha = max(pts) + 0.30, "left"
        else:
            xt, ha = min(pts) - 0.30, "right"
        if prev is None:
            ax.text(xt, y + 0.06, "%+.2f%%" % v, va="center", ha=ha, fontsize=9.2,
                    color=UP if v > 0 else DOWN, fontweight="bold")
            ax.text(xt, y - 0.24, "앞선 글에 값 없음", va="center", ha=ha, fontsize=7.4, color="#8a929c")
        else:
            delta = v - prev
            ax.text(xt, y + 0.10, "%+.2f%% (%+.2f%%p)" % (v, delta), va="center", ha=ha, fontsize=9.2,
                    color=UP if v > 0 else DOWN, fontweight="bold")
            ax.text(xt, y - 0.22, "11:38 %+.2f%%" % prev, va="center", ha=ha, fontsize=7.8, color="#55606c")
    ax.set_xlim(-6.6, 13.6)
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.set_xlabel("업종 등락률 — 막대가 15:10, 회색 점이 11:38, 마름모가 09:46 (79개 업종 가운데 48개 상승·30개 하락)",
                  fontsize=9.6, labelpad=8)
    ax.set_title("오후에도 격차는 벌어졌다 — 소프트웨어 +11.31%, 보험 +7%대, 방송·게임·항공은 −2%대",
                 fontsize=12.0, color=NAVY, fontweight="bold", pad=12, loc="left")
    fig.text(0.01, -0.02,
             "네이버금융 업종 분류(79개). 생명보험(3종)·판매업체(9종)·담배(1종)처럼 종목 수가 적은 업종은 한 종목으로 등락률이 만들어집니다. "
             "09:46·11:38 값은 앞선 두 글에서 쓴 것과 같은 집계입니다.",
             fontsize=8.5, color=GREY)
    save(fig, TAG + "-sectors.png")


# ── 그림 3. 보안 4종목 장중 추이 + 코스피 수급 변화 ───────────────────────
def chart_security_flow():
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(15.0, 7.4), gridspec_kw={"width_ratios": [1.32, 1.0]})
    fig.patch.set_facecolor("white")

    series = [("안랩", "m_053800_p3", "#c02b26", 10), ("엔키화이트햇", "m_0091L0_p3", "#d9741a", -10),
              ("윈스테크넷", "m_136540_p3", "#0e2a47", 6), ("지니언스", "m_263860_p3", "#1f8a4c", 0)]
    for name, f, col, dy in series:
        pts = pct_series(f, PREV[name])
        ax.plot([t for t, _ in pts], [v for _, v in pts], color=col, lw=1.9, zorder=5, label=name)
        ax.annotate("%+.1f%%" % pts[-1][1], xy=(pts[-1][0], pts[-1][1]), xytext=(7, dy),
                    textcoords="offset points", fontsize=9.4, color=col, fontweight="bold", va="center")
    ax.axhline(0, color="#8b939c", lw=1.1, zorder=3)
    for hm in [(9, 47), (11, 38)]:
        ax.axvline(datetime(*TODAY, *hm), color=RES, lw=1.0, ls=(0, (1, 2)), zorder=3)
    ax.text(datetime(*TODAY, 9, 49), 33.6, "09:47", fontsize=8.4, color=RES, ha="left", va="top")
    ax.text(datetime(*TODAY, 11, 40), 33.6, "11:38", fontsize=8.4, color=RES, ha="left", va="top")
    ticks = [datetime(*TODAY, h, m) for h, m in [(9, 0), (10, 0), (11, 0), (12, 0), (13, 0), (14, 0), (15, 0)]]
    ax.set_xlim(datetime(*TODAY, 8, 58), datetime(*TODAY, 16, 26))
    ax.set_xticks(ticks)
    ax.set_xticklabels([t.strftime("%H:%M") for t in ticks], fontsize=9.0)
    ax.set_ylim(-4, 36)
    ax.set_yticks([-2, 0, 10, 20, 30])
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:+.0f}%" if v else "0%"))
    ax.grid(axis="y", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.set_title("정보보안 4종목 — 윈스테크넷만 하루 종일 오른 쪽으로", fontsize=11.8, color=NAVY,
                 fontweight="bold", pad=10, loc="left")
    ax.legend(loc="lower left", fontsize=8.6, frameon=False, ncol=2, columnspacing=1.4, handlelength=1.6)

    labels = ["개인", "외국인", "기관", "프로그램"]
    old = [-1242, -3680, 4751, 1343]
    new = [-3369, -5444, 8599, 2562]
    delta = [n - o for o, n in zip(old, new)]
    xs = list(range(len(labels)))
    ax2.bar(xs, delta, width=0.52, color=[UP if v > 0 else DOWN for v in delta], zorder=3)
    ax2.axhline(0, color="#8b939c", lw=1.0, zorder=4)
    for x, d, o, n in zip(xs, delta, old, new):
        ax2.text(x, d + (150 if d >= 0 else -150), f"{d:+,}억", ha="center",
                 va="bottom" if d >= 0 else "top", fontsize=9.8, color=UP if d > 0 else DOWN, fontweight="bold")
        ax2.text(x, d + (450 if d >= 0 else -450), f"{o:+,} → {n:+,}",
                 ha="center", va="bottom" if d >= 0 else "top", fontsize=8.2, color="#55606c")
    ax2.set_xticks(xs)
    ax2.set_xticklabels(labels, fontsize=10.2)
    ax2.set_ylim(-3300, 5250)
    ax2.set_yticks([-3000, -2000, -1000, 0, 1000, 2000, 3000, 4000])
    ax2.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax2.grid(axis="y", color=GRID, lw=0.9)
    ax2.set_axisbelow(True)
    for spine in ("top", "right"):
        ax2.spines[spine].set_visible(False)
    ax2.set_title("코스피 수급 — 세 시간 반 사이 기관 +3,848억, 외국인 −1,764억", fontsize=11.4,
                  color=NAVY, fontweight="bold", pad=10, loc="left")
    ax2.set_ylabel("억원 (11:38 → 15:10 변화)", fontsize=8.8, labelpad=10)

    fig.text(0.01, -0.02,
             "왼쪽은 1분봉 종가를 전일 종가 대비 등락률로 환산한 값(안랩 245,000원·엔키화이트햇 64,700원·윈스테크넷 18,500원·지니언스 60,500원 기준). "
             "오른쪽 막대는 한국거래소 집계 순매수가 11:38에서 15:10 사이 얼마나 달라졌는지(억원)이고, 작은 글씨가 두 시점의 값입니다. 매수·매도 의견이 아닙니다.",
             fontsize=8.5, color=GREY)
    save(fig, TAG + "-security.png")


# ── 그림 4. 상한가 6종과 상승률 상위 ─────────────────────────────────────
def chart_leaders():
    items = [("뉴온", 30.00, 3.9), ("대호특수강우", 30.00, 0.4), ("삼기", 29.87, 87.0),
             ("자화전자", 29.83, 251.4), ("E8", 29.83, 40.3), ("대호특수강", 29.83, 7.6),
             ("윈스테크넷", 29.01, 1544.7), ("크라운해태홀딩스우", 26.84, 6.6), ("와이즈버즈", 25.25, 110.9),
             ("피엔티엠에스", 24.71, 20.5), ("안랩", 22.65, 3585.1), ("엔키화이트햇", 22.57, 9598.1)]
    fig, ax = plt.subplots(figsize=(13.0, 7.6))
    fig.patch.set_facecolor("white")
    ys = list(range(len(items)))[::-1]
    vals = [z[1] for z in items]
    ax.barh(ys, vals, color=[RES if z[1] >= 29.8 else UP for z in items], height=0.58, zorder=3)
    ax.set_yticks(ys)
    ax.set_yticklabels([z[0] for z in items], fontsize=10.4)
    ax.tick_params(axis="y", length=0)
    for y, z in zip(ys, items):
        ax.text(z[1] - 0.6, y, "+%.2f%%" % z[1], va="center", ha="right", fontsize=9.8, color="white",
                fontweight="bold")
        ax.text(35.8, y, ("%s억" % format(int(round(z[2])), ",")) if z[2] >= 10 else ("%.1f억" % z[2]),
                va="center", ha="right", fontsize=9.4, color=NAVY)
    ax.text(35.8, len(items) - 0.28, "거래대금", va="center", ha="right", fontsize=9.0, color=GREY)
    ax.set_xlim(0, 36.8)
    ax.set_xticks([0, 10, 20, 30])
    ax.set_xticklabels(["0%", "+10%", "+20%", "+30%"], fontsize=9.2)
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.set_title("15:10 상한가 6종과 상승률 상위 — 주황이 상한가, 엔키화이트햇 대금 9,598억은 코스닥의 14.2%",
                 fontsize=11.8, color=NAVY, fontweight="bold", pad=12, loc="left")
    fig.text(0.01, -0.02,
             "등락률은 전일 종가 대비, 거래대금은 정규장 누적(한국거래소 집계·네이버금융). "
             "상한가는 코스피 1종(자화전자)·코스닥 5종이며 거래소 집계 상한가 수와 일치합니다. 매수·매도 의견이 아닙니다.",
             fontsize=8.5, color=GREY)
    save(fig, TAG + "-leaders.png")


if __name__ == "__main__":
    setup_font()
    chart_index()
    chart_sectors()
    chart_security_flow()
    chart_leaders()
