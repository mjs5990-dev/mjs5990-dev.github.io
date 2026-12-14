#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — 2026-12-14 09:30 장중 시황용 차트 생성기

1) 코스피·코스닥 09:00~09:42 분봉 (야간선물 +1.99% 갭 출발 → 09:11 고점 → 09:25 저점 → 코스닥 신고가)
2) 업종 등락률 상위 8·하위 6 (상승/하락 종목 수 병기)
3) 오늘 장중 주도주 등락률 + 거래대금
4) 엔키화이트햇 분봉 (09:24 상한가 72,800원)

  python3 tools/make_20261214_0930_charts.py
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
SRC = "/workspace/tmp/mk1214/data"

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

TAG = "2026-12-14-intraday-0930"
PREV_KOSPI = 5064.32
PREV_KOSDAQ = 707.88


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
    return [(datetime.strptime(r["localDateTime"], "%Y%m%d%H%M%S"), r["currentPrice"]) for r in rows]


# ── 그림 1. 코스피·코스닥 09:00~09:42 ─────────────────────────────────────
def chart_index():
    kospi = load_min("min_kospi3")
    kosdaq = load_min("min_kosdaq3")
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13.0, 9.6),
                                   gridspec_kw={"height_ratios": [1.22, 1]})
    fig.patch.set_facecolor("white")

    x1 = [t for t, _ in kospi]
    y1 = [v for _, v in kospi]
    ax1.plot(x1, y1, color=NAVY, lw=2.1, zorder=4)

    ax1.axhline(5101.32, color=SUP, ls=(0, (5, 3)), lw=1.3, zorder=2)
    ax1.text(x1[0], 5101.32 + 1.2, "20일선 5,101.32", fontsize=9.4, color=SUP, va="bottom", ha="left")


    lo_i = min(range(len(y1)), key=lambda i: y1[i])
    hi_i = max(range(len(y1)), key=lambda i: y1[i])
    ax1.scatter([x1[hi_i]], [y1[hi_i]], s=44, color=RES, zorder=7)
    ax1.annotate("09:11 고점 5,179.07 (+2.27%)", xy=(x1[hi_i], y1[hi_i]),
                 xytext=(-14, 26), textcoords="offset points", fontsize=9.8, color=RES,
                 ha="right", va="bottom",
                 arrowprops=dict(arrowstyle="-", color=RES, lw=0.9))
    ax1.scatter([x1[lo_i]], [y1[lo_i]], s=44, color=DOWN, zorder=7)
    ax1.annotate("09:25 저점 5,139.06 (+1.48%)\n고점에서 14분에 40.01p", xy=(x1[lo_i], y1[lo_i]),
                 xytext=(16, -40), textcoords="offset points", fontsize=9.6, color=DOWN,
                 ha="left", va="top", linespacing=1.4,
                 arrowprops=dict(arrowstyle="-", color=DOWN, lw=0.9))
    ax1.annotate("09:00 시가 5,163.16 (+1.95%)", xy=(x1[0], y1[0]), xytext=(10, -26),
                 textcoords="offset points", fontsize=9.5, color="#4a5460", ha="left", va="top",
                 bbox=dict(boxstyle="round,pad=0.22", fc="white", ec="none", alpha=0.86))

    ax1.scatter([x1[-1]], [y1[-1]], s=56, color=UP, zorder=8)
    ax1.annotate("09:42 5,158.48\n(+1.86%)", xy=(x1[-1], y1[-1]), xytext=(14, 12),
                 textcoords="offset points", fontsize=10.2, color=UP, fontweight="bold",
                 ha="left", va="bottom")
    ax1.set_ylim(5097, 5188)
    ax1.set_ylabel("코스피", fontsize=10.5, labelpad=8)
    ax1.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax1.grid(axis="y", color=GRID, lw=0.9)
    ax1.set_axisbelow(True)
    for spine in ("top", "right"):
        ax1.spines[spine].set_visible(False)
    ax1.set_title("코스피 — 야간선물이 가리킨 +1.99%로 5,163.16 출발, 09:11 5,179.07 뒤 09:25 5,139.06까지 40포인트 반납",
                  fontsize=12.6, color=NAVY, fontweight="bold", pad=12, loc="left")

    x2 = [t for t, _ in kosdaq]
    y2 = [v for _, v in kosdaq]
    ax2.plot(x2, y2, color="#2b6f6a", lw=2.1, zorder=4)
    ax2.axhline(694.84, color=SUP, ls=(0, (5, 3)), lw=1.2, zorder=2)
    ax2.text(x2[0], 694.84 + 0.6, "20일선 694.84", fontsize=9.2, color=SUP, va="bottom", ha="left")
    ax2.axhline(707.88, color="#9aa3ad", ls=(0, (2, 2)), lw=1.1, zorder=2)
    ax2.text(x2[-1], 707.88 - 0.7, "전일 종가 707.88", fontsize=9.2, color="#6b7480", va="top", ha="right")

    lo2 = min(range(len(y2)), key=lambda i: y2[i])
    hi2 = max(range(len(y2)), key=lambda i: y2[i])
    ax2.scatter([x2[lo2]], [y2[lo2]], s=40, color=DOWN, zorder=7)
    ax2.annotate("09:19 저점 720.87 (+1.84%)", xy=(x2[lo2], y2[lo2]), xytext=(18, -30),
                 textcoords="offset points", fontsize=9.5, color=DOWN, ha="left", va="top",
                 arrowprops=dict(arrowstyle="-", color=DOWN, lw=0.9))
    ax2.scatter([x2[hi2]], [y2[hi2]], s=44, color=RES, zorder=7)
    ax2.annotate("09:39 고점 732.94 (+3.54%)", xy=(x2[hi2], y2[hi2]),
                 xytext=(12, 16), textcoords="offset points", fontsize=9.5, color=RES,
                 ha="left", va="bottom")
    ax2.set_ylim(686, 744)
    ax2.set_ylabel("코스닥", fontsize=10.5, labelpad=8)
    ax2.grid(axis="y", color=GRID, lw=0.9)
    ax2.set_axisbelow(True)
    for spine in ("top", "right"):
        ax2.spines[spine].set_visible(False)
    ax2.set_title("코스닥 — 09:19 720.87에서 방향을 바꿔 09:39 732.94, 시가보다 10포인트 위에서 고점 경신",
                  fontsize=12.0, color="#1b4f4b", fontweight="bold", pad=10, loc="left")

    ax1.set_xlim(datetime(2026, 12, 14, 8, 58), datetime(2026, 12, 14, 9, 49))
    ax2.set_xlim(datetime(2026, 12, 14, 8, 58), datetime(2026, 12, 14, 9, 49))
    ticks = [datetime(2026, 12, 14, 9, m) for m in range(0, 45, 5)]
    ax2.set_xticks(ticks)
    ax2.set_xticklabels([t.strftime("%H:%M") for t in ticks], fontsize=9.4)
    fig.text(0.01, -0.01,
             "분봉 1분 종가. 표의 09:42:41 실시간 값(코스피 5,166.55)과는 집계 시점이 달라 소수점·포인트가 다릅니다.",
             fontsize=8.8, color="#6b7480")
    save(fig, TAG + "-index.png")


# ── 그림 2. 업종 등락률 ────────────────────────────────────────────────────
def chart_sectors():
    ind = json.load(open(os.path.join(SRC, "industry3.json")))
    rows = ind["groups"]

    def rate(r):
        try:
            return float(r["changeRate"].replace("+", ""))
        except Exception:
            return 0.0

    up = sorted(rows, key=rate, reverse=True)[:8]
    down = sorted(rows, key=rate)[:6]
    sel = list(reversed(down)) + list(reversed(up))
    labels, vals, cols, counts = [], [], [], []
    for r in sel:
        labels.append("%s\n(%s↑/%s↓)" % (r["name"], r.get("riseCount", 0), r.get("fallCount", 0)))
        v = rate(r)
        vals.append(v)
        cols.append(UP if v > 0 else DOWN)
        counts.append(r.get("totalCount", 0))

    fig, ax = plt.subplots(figsize=(11.6, 7.4))
    fig.patch.set_facecolor("white")
    ypos = range(len(sel))
    ax.barh(list(ypos), vals, color=cols, height=0.62, zorder=3)
    ax.set_yticks(list(ypos))
    ax.set_yticklabels(labels, fontsize=9.3, linespacing=1.35)
    ax.axvline(0, color="#8b939c", lw=1.0, zorder=4)
    for i, v in enumerate(vals):
        off = 0.16 if v >= 0 else -0.16
        ha = "left" if v >= 0 else "right"
        ax.text(v + off, i, "%+.2f%%" % v, va="center", ha=ha, fontsize=9.6,
                color=cols[i], fontweight="bold")
    ax.set_xlim(-3.6, 11.4)
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.set_xlabel("업종 등락률 (09:42, 79개 업종)", fontsize=10, labelpad=8)
    ax.set_title("업종 79개 중 소프트웨어 +9.39%가 1위 — 59종목 상승, 내린 업종은 6개뿐",
                 fontsize=12.6, color=NAVY, fontweight="bold", pad=12, loc="left")
    fig.text(0.01, -0.02,
             "괄호는 업종 내 상승/하락 종목 수(2026-12-14 09:42, 네이버금융). 카드 업종은 1종목, 전기유틸리티는 4종목짜리라 등락률 해석에 주의가 필요합니다.",
             fontsize=8.7, color="#6b7480")
    save(fig, TAG + "-sectors.png")


# ── 그림 3. 주도주 등락률 + 거래대금 ──────────────────────────────────────
def chart_leaders():
    items = [
        ("엔키화이트햇", 30.00, 3924, "코스닥"),
        ("SV인베스트먼트", 24.19, 440, "코스닥"),
        ("한국전자인증", 22.91, 526, "코스닥"),
        ("제주항공", 14.91, 225, "코스피"),
        ("엑스게이트", 13.32, 676, "코스닥"),
        ("미래에셋벤처투자", 10.75, 572, "코스닥"),
        ("안랩", 10.23, 527, "코스닥"),
    ]
    fig, ax = plt.subplots(figsize=(12.2, 6.4))
    fig.patch.set_facecolor("white")
    ys = list(range(len(items)))[::-1]
    names = ["%s (%s)" % (n, m) for n, _, _, m in items]
    vals = [v for _, v, _, _ in items]
    ax.barh(ys, vals, color=UP, height=0.56, zorder=3)
    ax.set_yticks(ys)
    ax.set_yticklabels(names, fontsize=10.6)
    for y, (n, v, tv, m) in zip(ys, items):
        ax.text(v - 0.7, y, "+%.2f%%" % v, va="center", ha="right", fontsize=10.4,
                color="white", fontweight="bold")
        ax.text(40.5, y, "%s억" % format(tv, ","), va="center", ha="right", fontsize=10.0,
                color=NAVY)
    ax.text(40.5, len(items) - 0.32, "거래대금", va="center", ha="right", fontsize=9.4,
            color="#6b7480")
    ax.set_xlim(0, 41.0)
    ax.set_xticks([0, 5, 10, 15, 20, 25, 30])
    ax.set_xticklabels(["0%", "+5%", "+10%", "+15%", "+20%", "+25%", "+30%"], fontsize=9.4)
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.set_title("오늘 09:42 주도주 — 보안·인증 3종목, 리벨리온 재료 1종목, 항공 1종목",
                 fontsize=12.6, color=NAVY, fontweight="bold", pad=12, loc="left")
    fig.text(0.01, -0.02,
             "등락률은 전일 종가 대비, 거래대금은 09:42 정규장 누적(네이버금융 종목 목록). 매수·매도 의견이 아닙니다.",
             fontsize=8.7, color="#6b7480")
    save(fig, TAG + "-leaders.png")


# ── 그림 4. 엔키화이트햇 분봉 ─────────────────────────────────────────────
def chart_enkey():
    rows = json.load(open(os.path.join(SRC, "m_enkey3.json")))
    xs = [datetime.strptime(r["localDateTime"], "%Y%m%d%H%M%S") for r in rows]
    ys = [r["currentPrice"] for r in rows]
    fig, ax = plt.subplots(figsize=(12.4, 6.6))
    fig.patch.set_facecolor("white")
    ax.plot(xs, ys, color="#8e2f2a", lw=2.2, zorder=5)

    ax.axhline(72800, color=UP, ls=(0, (4, 2)), lw=1.3, zorder=3)
    ax.text(xs[0], 73150, "상한가 72,800원 (+30.00%)", fontsize=9.8, color=UP,
            va="bottom", ha="left")
    ax.axhline(56000, color="#6b7480", ls=(0, (2, 2)), lw=1.2, zorder=3)
    ax.text(datetime(2026, 12, 14, 9, 29), 56300, "전일 종가 56,000원", fontsize=9.4,
            color="#6b7480", va="bottom", ha="left")

    ax.scatter([xs[0]], [ys[0]], s=44, color="#4a5460", zorder=7)
    ti = next(i for i, v in enumerate(ys) if v >= 72800)
    ax.scatter([xs[ti]], [ys[ti]], s=56, color=UP, zorder=8)

    ax.text(datetime(2026, 12, 14, 9, 2), 71800,
            "09:24 상한가 도달\n09:26 72,600원으로 한 번 풀린 뒤 다시 붙어 09:42까지 유지",
            fontsize=9.6, color="#7d2b27", ha="left", va="top", linespacing=1.5,
            bbox=dict(boxstyle="round,pad=0.32", fc="white", ec="#e3c9c6", alpha=0.95))
    ax.text(datetime(2026, 12, 14, 9, 6), 54100,
            "09:00 시가 55,500원(전일 종가보다 500원 아래) · 09:00 저점 54,400원",
            fontsize=9.4, color="#4a5460", ha="left", va="top",
            bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#d7d2c9", alpha=0.95))

    ax.set_ylim(52800, 75000)
    ax.set_yticks([55000, 60000, 65000, 70000, 75000])
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax.grid(axis="y", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ticks = [datetime(2026, 12, 14, 9, m) for m in range(0, 45, 5)]
    ax.set_xticks(ticks)
    ax.set_xticklabels([t.strftime("%H:%M") for t in ticks], fontsize=9.4)
    ax.set_xlim(datetime(2026, 12, 14, 8, 58), datetime(2026, 12, 14, 9, 47))
    ax.set_title("엔키화이트햇 — 상장 2일차, 09:00 55,500원에서 24분 만에 상한가 72,800원",
                 fontsize=12.6, color=NAVY, fontweight="bold", pad=12, loc="left")
    fig.text(0.01, -0.02,
             "1분봉 종가(09:00~09:42). 거래대금 3,924억원은 같은 시각 정규장 누적. 매수·매도 의견이 아닙니다.",
             fontsize=8.7, color="#6b7480")
    save(fig, TAG + "-0091L0.png")


if __name__ == "__main__":
    setup_font()
    chart_index()
    chart_sectors()
    chart_leaders()
    chart_enkey()
