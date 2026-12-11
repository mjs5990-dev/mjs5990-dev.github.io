#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — 2026-12-11 13:30 장중 시황용 차트 생성기

1) 코스피·코스닥 09:00~13:32 분봉 (12:15 새 저점 → 12:37 반등 → 13:31)
2) 업종 등락률 상위 5·하위 6 (상승·하락 종목 수 포함)
3) 11:31 → 13:31 등락률 변화 (로봇·보안)
4) 엔키화이트햇 상장 첫날 분봉 (12:15 저점 → 13:29 신고가 → 반납)

  python3 tools/make_20261211_1330_charts.py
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
SRC = "/workspace/tmp/mk1330"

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

TAG = "2026-12-11-intraday-1330"


def setup_font():
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            fm.fontManager.addfont(path)
            name = fm.FontProperties(fname=path).get_name()
            plt.rcParams["font.family"] = name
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


# ── 그림 1. 코스피·코스닥 09:00~13:32 ─────────────────────────────────────
def chart_index():
    kospi = load_min("min_kospi")
    kosdaq = load_min("min_kosdaq")
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13.2, 9.8), sharex=True,
                                   gridspec_kw={"height_ratios": [1.32, 1]})
    fig.patch.set_facecolor("white")

    x1 = [t for t, _ in kospi]
    y1 = [v for _, v in kospi]
    ax1.plot(x1, y1, color=NAVY, lw=2.1, zorder=4)

    ax1.axhline(5112.63, color=SUP, ls=(0, (5, 3)), lw=1.35, zorder=2)
    ax1.text(x1[2], 5113.6, "20일선 5,112.63", fontsize=9.4, color=SUP, va="bottom", ha="left",
             bbox=dict(boxstyle="round,pad=0.16", fc="white", ec="none", alpha=0.92))

    t_prev = datetime(2026, 12, 11, 11, 31)
    ax1.axvline(t_prev, color="#9aa3ad", ls=(0, (2, 2)), lw=1.1, zorder=2)
    ax1.annotate("11:31 앞 글\n5,116.74", xy=(t_prev, 5196), xytext=(0, 0),
                 textcoords="offset points", fontsize=8.8, color="#6b7280",
                 va="top", ha="center", linespacing=1.3)

    t_noon = datetime(2026, 12, 11, 12, 0)
    ax1.axvline(t_noon, color="#cfc7b8", ls=(0, (1, 3)), lw=1.0, zorder=1)

    lo_i = min(range(len(y1)), key=lambda i: y1[i])
    hi_i = max(range(len(y1)), key=lambda i: y1[i])
    ax1.scatter([x1[hi_i]], [y1[hi_i]], s=46, color=RES, zorder=7)
    ax1.annotate("09:57 고점 5,192.66 (−2.96%)", xy=(x1[hi_i], y1[hi_i]), xytext=(10, 6),
                 textcoords="offset points", fontsize=9.6, color=RES, ha="left", va="bottom",
                 arrowprops=dict(arrowstyle="-", color=RES, lw=0.9))
    ax1.scatter([x1[lo_i]], [y1[lo_i]], s=52, color=DOWN, zorder=7)
    ax1.annotate("12:15~12:17 저점 5,095.62 (−4.77%)\n20일선 17.01p 아래 · 09:12 저점보다 13.40p 아래",
                 xy=(x1[lo_i], y1[lo_i]), xytext=(24, -10), textcoords="offset points",
                 fontsize=9.6, color=DOWN, ha="left", va="top", linespacing=1.4,
                 arrowprops=dict(arrowstyle="-", color=DOWN, lw=0.9))

    t_1028 = datetime(2026, 12, 11, 10, 50)
    ax1.annotate("10:50 5,104.62", xy=(t_1028, 5104.62), xytext=(-4, -22),
                 textcoords="offset points", fontsize=9.0, color="#5c6672", ha="right", va="top")
    t_1237 = datetime(2026, 12, 11, 12, 37)
    ax1.annotate("12:37 5,133.04", xy=(t_1237, 5133.04), xytext=(2, 22),
                 textcoords="offset points", fontsize=9.0, color="#5c6672", ha="left", va="bottom")

    ax1.scatter([x1[-1]], [y1[-1]], s=64, color=UP, zorder=8)
    ax1.annotate("13:32 5,116.60\n(−4.38%) · 20일선 3.97p 위", xy=(x1[-1], y1[-1]),
                 xytext=(-8, 26), textcoords="offset points", fontsize=10.2, color=UP,
                 fontweight="bold", ha="right", va="bottom", linespacing=1.4,
                 arrowprops=dict(arrowstyle="-", color=UP, lw=1.0))
    ax1.set_ylim(5084, 5204)
    ax1.set_ylabel("코스피", fontsize=10.5, labelpad=8)
    ax1.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax1.grid(axis="y", color=GRID, lw=0.9)
    ax1.set_axisbelow(True)
    for spine in ("top", "right"):
        ax1.spines[spine].set_visible(False)
    ax1.set_title("코스피 — 오후에 5,095.62로 새 저점, 20일선 아래 17포인트까지 찍고 4포인트 위로 복귀",
                  fontsize=12.4, color=NAVY, fontweight="bold", pad=14, loc="left")

    x2 = [t for t, _ in kosdaq]
    y2 = [v for _, v in kosdaq]
    ax2.plot(x2, y2, color="#2b6f6a", lw=2.1, zorder=4)
    ax2.axvline(t_prev, color="#9aa3ad", ls=(0, (2, 2)), lw=1.1, zorder=2)
    ax2.axvline(t_noon, color="#cfc7b8", ls=(0, (1, 3)), lw=1.0, zorder=1)
    lo2 = min(range(len(y2)), key=lambda i: y2[i])
    hi2 = max(range(len(y2)), key=lambda i: y2[i])
    ax2.scatter([x2[lo2]], [y2[lo2]], s=42, color=DOWN, zorder=7)
    ax2.annotate("09:06 저점 702.59 (−4.25%)", xy=(x2[lo2], y2[lo2]), xytext=(26, -14),
                 textcoords="offset points", fontsize=9.5, color=DOWN, ha="left", va="top",
                 arrowprops=dict(arrowstyle="-", color=DOWN, lw=0.9))
    ax2.scatter([x2[hi2]], [y2[hi2]], s=42, color=RES, zorder=7)
    ax2.annotate("09:55 고점 721.08", xy=(x2[hi2], y2[hi2]), xytext=(-8, 20),
                 textcoords="offset points", fontsize=9.5, color=RES, ha="right", va="bottom",
                 arrowprops=dict(arrowstyle="-", color=RES, lw=0.9))
    ax2.scatter([x2[-1]], [y2[-1]], s=56, color="#2b6f6a", zorder=8)
    ax2.annotate("13:32 713.05 (−2.83%)\n오후 저점 710.45는 아침 저점 위",
                 xy=(x2[-1], y2[-1]), xytext=(-8, 24), textcoords="offset points",
                 fontsize=10.0, color="#2b6f6a", fontweight="bold", ha="right", va="bottom",
                 linespacing=1.35, arrowprops=dict(arrowstyle="-", color="#2b6f6a", lw=1.0))
    ax2.set_ylim(699.5, 725.5)
    ax2.set_ylabel("코스닥", fontsize=10.5, labelpad=8)
    ax2.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.2f}"))
    ax2.grid(axis="y", color=GRID, lw=0.9)
    ax2.set_axisbelow(True)
    for spine in ("top", "right"):
        ax2.spines[spine].set_visible(False)
    ax2.set_title("코스닥 — 아침 저점 702.59는 오지 않았다. 오후 저점은 12:17 710.45",
                  fontsize=12.2, color=NAVY, fontweight="bold", pad=10, loc="left")

    ticks = x2[::12]
    ax2.set_xticks(ticks)
    ax2.set_xticklabels([t.strftime("%H:%M") for t in ticks], fontsize=9.0)
    ax2.set_xlim(x2[0], x2[-1])
    fig.tight_layout()
    fig.text(0.012, -0.012,
             "자료: 네이버금융 1분봉(한국거래소 집계, 2026-12-11 09:00~13:32). 굵은 실선은 코스피 20일선(12/10까지 20거래일 종가 평균 5,112.63). "
             "장중 저점 5,095.62는 한국거래소 집계 저가이고, 분봉 마지막 값은 13:32입니다.",
             fontsize=8.8, color="#5c6672")
    save(fig, f"{TAG}-index.png")


# ── 그림 2. 업종 등락률 ───────────────────────────────────────────────────
def chart_sectors():
    top = [
        ("소프트웨어", 13.46, 17, 51),
        ("부동산", 0.47, 9, 16),
        ("인터넷·카탈로그소매", 0.38, 3, 3),
        ("가정용품", 0.31, 3, 7),
        ("식품", 0.03, 12, 70),
    ]
    bottom = [
        ("전자장비·기기", -6.62, 12, 87),
        ("반도체·반도체장비", -6.01, 10, 163),
        ("전자제품", -5.43, 6, 9),
        ("은행", -5.07, 0, 11),
        ("생명보험", -4.75, 0, 3),
        ("전기장비", -4.24, 2, 30),
    ]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 6.2),
                                   gridspec_kw={"width_ratios": [1, 1]})
    fig.patch.set_facecolor("white")

    def draw(ax, data, title, positive):
        names = [d[0] for d in data][::-1]
        vals = [d[1] for d in data][::-1]
        y = list(range(len(vals)))
        ax.barh(y, vals, color=[UP if v > 0 else DOWN for v in vals], height=0.56, zorder=3)
        ax.set_yticks(y)
        ax.set_yticklabels(names, fontsize=11.0, color=INK)
        ax.axvline(0, color="#9aa3ad", lw=1.0, zorder=4)
        for yi, v, (_, _, r, f) in zip(y, vals, data[::-1]):
            if positive:
                ax.text(v + 0.35, yi, "%+.2f%%" % v, va="center", ha="left", fontsize=10.6,
                        color=UP, zorder=5, fontweight="bold")
                ax.text(-0.4, yi, "%d↑ / %d↓" % (r, f), va="center", ha="right",
                        fontsize=9.4, color="#7a838d", zorder=5)
            else:
                ax.text(v - 0.35, yi, "%+.2f%%" % v, va="center", ha="right", fontsize=10.6,
                        color=DOWN, zorder=5, fontweight="bold")
                ax.text(0.4, yi, "%d↑ / %d↓" % (r, f), va="center", ha="left",
                        fontsize=9.4, color="#7a838d", zorder=5)
        ax.set_xlim(-18.0, 18.0)
        ax.set_xticks([-15, -12, -9, -6, -3, 0, 3, 6, 9, 12, 15])
        ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
        ax.set_axisbelow(True)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
        ax.tick_params(axis="x", colors="#6b7280", labelsize=9.4, length=0)
        ax.tick_params(axis="y", length=0)
        ax.set_title(title, fontsize=12.4, color=NAVY, loc="left", pad=12, fontweight="bold")
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: "%+.0f%%" % v))
        ax.set_xlabel("막대 숫자는 업종 등락률, 반대편 회색 숫자는 상승·하락 종목 수",
                      fontsize=9.2, color="#7a838d", labelpad=8)

    draw(ax1, top, "오른 업종 — 79개 중 5개", True)
    draw(ax2, bottom, "내린 업종 — 은행 11종목 전부 하락", False)

    fig.suptitle("업종 등락률 — 오후에도 플러스 업종은 5개, 그중 4개가 0.5% 안쪽",
                 fontsize=13.4, color=NAVY, fontweight="bold", x=0.012, ha="left", y=1.02)
    fig.tight_layout()
    fig.text(0.012, -0.035,
             "자료: 네이버금융 업종 랭킹(한국거래소 집계, 2026-12-11 13:31). 소프트웨어 +13.46%는 상장 첫날 엔키화이트햇(+202.12%)이 끌어올린 값으로, "
             "77종목 가운데 오른 종목은 17개·내린 종목은 51개입니다. 은행은 11종목 모두 하락(보합 0)입니다.",
             fontsize=8.9, color="#5c6672")
    save(fig, f"{TAG}-sectors.png")


# ── 그림 3. 11:31 → 13:31 등락률 변화 ────────────────────────────────────
def chart_change():
    data = [
        ("인텔리빅스", 29.96, 29.96),
        ("브릴스", 18.42, 25.85),
        ("한국피아이엠", 22.60, 21.05),
        ("하이젠알앤엠", 21.74, 21.54),
        ("화신정공", 17.60, 18.09),
        ("서연이화", 13.95, 12.98),
        ("빅웨이브로보틱스", 13.67, 7.12),
        ("로보티즈", 4.43, 5.14),
        ("안랩", 1.64, 4.22),
        ("한국정보통신", 3.47, 0.62),
        ("삼현", -0.12, -1.92),
        ("지니언스", -3.19, -1.94),
        ("한국전자인증", -6.32, -7.10),
    ]
    fig, ax = plt.subplots(figsize=(12.8, 7.8))
    fig.patch.set_facecolor("white")
    names = [d[0] for d in data][::-1]
    y = list(range(len(names)))
    X_OLD, X_NEW = -9.4, 35.2

    for yi, (nm, a, b) in zip(y, data[::-1]):
        color = UP if b >= a else DOWN
        ax.plot([a, b], [yi, yi], color=color, lw=1.7, alpha=0.5, zorder=3)
        ax.scatter([a], [yi], s=44, facecolor="white", edgecolor="#8b949e", lw=1.3, zorder=4)
        ax.scatter([b], [yi], s=56, color=color, zorder=5)
        ax.text(X_OLD, yi, "%+.2f%%" % a, va="center", ha="left", fontsize=10.0, color="#6b7280")
        ax.text(X_NEW, yi, "%+.2f%%" % b, va="center", ha="right", fontsize=10.6,
                color=color, fontweight="bold")

    ax.set_yticks(y)
    ax.set_yticklabels(names, fontsize=11.0, color=INK)
    ax.axvline(0, color="#9aa3ad", lw=1.0, zorder=2)
    for x, lab in ((X_OLD, "11:31"), (X_NEW, "13:31")):
        ax.text(x, len(y) - 0.30, lab, fontsize=9.4, color="#8b949e", va="bottom",
                ha="left" if x < 0 else "right")
    ax.set_xlim(-10.4, 36.6)
    ax.set_ylim(-0.8, len(y) - 0.05)
    ax.set_xticks([-6, 0, 5, 10, 15, 20, 25, 30])
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: "%+d%%" % v))
    ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(axis="x", colors="#6b7280", labelsize=9.6, length=0)
    ax.tick_params(axis="y", length=0)
    ax.set_title("같은 종목, 두 시간 뒤 — 왼쪽 숫자가 11:31(속 빈 점), 오른쪽 숫자가 13:31(색 점)",
                 fontsize=12.8, color=NAVY, fontweight="bold", loc="left", pad=12)
    fig.text(0.012, -0.02,
             "자료: 네이버금융 종목 목록 11:31·13:31(정규장 기준). 등락률은 전일 종가 대비입니다. "
             "인텔리빅스는 13:31에도 상한가(+29.96%), 브릴스는 12:39 16,580원까지 올랐다가 13:31 16,260원입니다.",
             fontsize=8.9, color="#5c6672")
    fig.tight_layout()
    save(fig, f"{TAG}-change.png")


# ── 그림 4. 엔키화이트햇 분봉 ─────────────────────────────────────────────
def chart_enkey():
    rows = json.load(open(os.path.join(SRC, "min_enkey.json")))
    pts = [(datetime.strptime(r["localDateTime"], "%Y%m%d%H%M%S"), r["currentPrice"]) for r in rows]
    x = [t for t, _ in pts]
    y = [v for _, v in pts]

    fig, ax = plt.subplots(figsize=(12.6, 7.0))
    fig.patch.set_facecolor("white")
    ax.plot(x, y, color="#7b3fa0", lw=2.0, zorder=4)
    ax.fill_between(x, 16500, y, color="#7b3fa0", alpha=0.10, zorder=2)

    hi_i = max(range(len(y)), key=lambda i: y[i])
    lo_after_i = min(range(len(y)),
                     key=lambda i: y[i] if x[i].hour >= 11 else 10 ** 9)
    ax.scatter([x[hi_i]], [y[hi_i]], s=62, color=RES, zorder=7)
    ax.annotate("13:29 신고가 55,000원\n(공모가 대비 +233.3%)", xy=(x[hi_i], y[hi_i]), xytext=(-14, 16),
                textcoords="offset points", fontsize=9.8, color=RES, ha="right", va="bottom",
                linespacing=1.4, arrowprops=dict(arrowstyle="-", color=RES, lw=0.9))
    ax.scatter([x[lo_after_i]], [y[lo_after_i]], s=50, color=DOWN, zorder=7)
    ax.annotate("12:22 43,500원\n오후 저점", xy=(x[lo_after_i], y[lo_after_i]), xytext=(-18, -26),
                textcoords="offset points", fontsize=9.6, color=DOWN, ha="right", va="top",
                linespacing=1.4, arrowprops=dict(arrowstyle="-", color=DOWN, lw=0.9))

    ax.scatter([x[-1]], [y[-1]], s=60, color=UP, zorder=8)
    ax.annotate("13:34 49,900원\n(+202.42%)", xy=(x[-1], y[-1]), xytext=(-4, -34),
                textcoords="offset points", fontsize=10.0, color=UP, fontweight="bold",
                ha="right", va="top", linespacing=1.35,
                arrowprops=dict(arrowstyle="-", color=UP, lw=1.0))

    ax.set_ylim(38200, 57200)
    ax.set_xlim(x[0], x[-1])
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.grid(axis="y", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ticks = x[::12]
    ax.set_xticks(ticks)
    ax.set_xticklabels([t.strftime("%H:%M") for t in ticks], fontsize=9.2)
    ax.tick_params(axis="x", colors="#6b7280", length=0)
    ax.set_title("엔키화이트햇 (0091L0) — 상장 첫날 분봉. 12:22 43,500원 → 13:29 무렵 55,000원 → 13:34 49,900원",
                 fontsize=12.6, color=NAVY, fontweight="bold", loc="left", pad=14)
    fig.text(0.012, -0.02,
             "자료: 네이버금융 1분봉(2026-12-11 09:00~13:34). 공모가 16,500원, 시가 40,150원, 장중 저가 38,000원. "
             "거래대금 8,590억원은 정규장 종목 목록 기준으로 코스닥 1위이며, 코스피·코스닥 전체에서도 SK하이닉스·삼성전자에 이어 3위입니다.",
             fontsize=8.9, color="#5c6672")
    fig.tight_layout()
    save(fig, f"{TAG}-0091L0.png")


if __name__ == "__main__":
    setup_font()
    chart_index()
    chart_sectors()
    chart_change()
    chart_enkey()
