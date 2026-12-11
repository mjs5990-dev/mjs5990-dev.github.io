#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — 2026-12-11 11:30 장중 시황용 차트 생성기

1) 코스피·코스닥 09:00~11:32 분봉 (09:57 고점 → 10:50 저점 → 현재)
2) 업종 등락률 상위 5·하위 6
3) 09:38 → 11:31 등락률 변화 (두 시간 동안 대장주가 바뀐 종목)
4) SK하이닉스 일봉 (20일선 이탈)

  python3 tools/make_20261211_1130_charts.py
"""

import json
import os
from datetime import datetime

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "assets", "charts")
SRC = "/workspace/tmp/mk1211b"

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
MA20 = "#8e44ad"

TAG = "2026-12-11-intraday-1130"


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


# ── 그림 1. 코스피·코스닥 09:00~11:32 ─────────────────────────────────────
def chart_index():
    kospi = load_min("min_kospi")
    kosdaq = load_min("min_kosdaq")
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13.2, 9.6), sharex=True,
                                   gridspec_kw={"height_ratios": [1.3, 1]})
    fig.patch.set_facecolor("white")

    x1 = [t for t, _ in kospi]
    y1 = [v for _, v in kospi]
    ax1.plot(x1, y1, color=NAVY, lw=2.1, zorder=4)

    ax1.axhline(5112.63, color=SUP, ls=(0, (5, 3)), lw=1.3, zorder=2)
    ax1.text(x1[16], 5099.2, "20일선 5,112.63", fontsize=9.4, color=SUP, va="bottom", ha="left")

    t_side = datetime(2026, 12, 11, 9, 7)
    ax1.axvline(t_side, color="#b0372f", ls=(1, (2, 2)), lw=1.2, zorder=2)
    ax1.annotate("09:07:06 매도 사이드카", xy=(t_side, 5197), xytext=(6, 0),
                 textcoords="offset points", fontsize=9.0, color="#b0372f",
                 va="top", ha="left", rotation=90)

    t_prev = datetime(2026, 12, 11, 9, 38)
    ax1.axvline(t_prev, color="#9aa3ad", ls=(0, (2, 2)), lw=1.1, zorder=2)
    ax1.annotate("09:38 앞 글\n5,148.14", xy=(t_prev, 5100.2), xytext=(0, 0),
                 textcoords="offset points", fontsize=8.8, color="#6b7280",
                 va="bottom", ha="center", linespacing=1.3)

    lo_i = min(range(len(y1)), key=lambda i: y1[i])
    hi_i = max(range(len(y1)), key=lambda i: y1[i])
    ax1.scatter([x1[lo_i]], [y1[lo_i]], s=44, color=DOWN, zorder=7)
    ax1.annotate("10:50 저점 5,104.62 (−4.61%)\n09:12 저점 5,109.02보다 4.40p 아래",
                 xy=(x1[lo_i], y1[lo_i]), xytext=(10, -30), textcoords="offset points",
                 fontsize=9.6, color=DOWN, ha="left", va="top", linespacing=1.4,
                 arrowprops=dict(arrowstyle="-", color=DOWN, lw=0.9))
    ax1.scatter([x1[hi_i]], [y1[hi_i]], s=44, color=RES, zorder=7)
    ax1.annotate("09:57 고점 5,192.66 (−2.96%)\n아침 저점에서 83.64p 회복",
                 xy=(x1[hi_i], y1[hi_i]), xytext=(12, 10), textcoords="offset points",
                 fontsize=9.6, color=RES, ha="left", va="bottom", linespacing=1.4,
                 arrowprops=dict(arrowstyle="-", color=RES, lw=0.9))

    ax1.scatter([x1[-1]], [y1[-1]], s=60, color=UP, zorder=8)
    ax1.annotate("11:32 5,116.74\n(−4.38%)", xy=(x1[-1], y1[-1]), xytext=(-6, -34),
                 textcoords="offset points", fontsize=10.4, color=UP, fontweight="bold",
                 ha="right", va="top",
                 arrowprops=dict(arrowstyle="-", color=UP, lw=1.0))
    ax1.set_ylim(5096, 5206)
    ax1.set_ylabel("코스피", fontsize=10.5, labelpad=8)
    ax1.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax1.grid(axis="y", color=GRID, lw=0.9)
    ax1.set_axisbelow(True)
    for spine in ("top", "right"):
        ax1.spines[spine].set_visible(False)
    ax1.set_title("코스피 — 09:57 5,192.66에서 53분 만에 88포인트 반납, 10:50 저점은 아침 저점보다 4.40p 낮았다",
                  fontsize=12.4, color=NAVY, fontweight="bold", pad=14, loc="left")

    x2 = [t for t, _ in kosdaq]
    y2 = [v for _, v in kosdaq]
    ax2.plot(x2, y2, color="#2b6f6a", lw=2.1, zorder=4)
    ax2.axvline(t_side, color="#b0372f", ls=(1, (2, 2)), lw=1.1, zorder=2)
    ax2.axvline(t_prev, color="#9aa3ad", ls=(0, (2, 2)), lw=1.1, zorder=2)
    lo2 = min(range(len(y2)), key=lambda i: y2[i])
    hi2 = max(range(len(y2)), key=lambda i: y2[i])
    ax2.scatter([x2[lo2]], [y2[lo2]], s=40, color=DOWN, zorder=7)
    ax2.annotate("09:06 저점 702.59 (−4.25%)", xy=(x2[lo2], y2[lo2]), xytext=(24, -20),
                 textcoords="offset points", fontsize=9.5, color=DOWN, ha="left", va="top",
                 arrowprops=dict(arrowstyle="-", color=DOWN, lw=0.9))
    ax2.scatter([x2[hi2]], [y2[hi2]], s=40, color=RES, zorder=7)
    ax2.annotate("09:55 고점 721.08 (−1.73%)", xy=(x2[hi2], y2[hi2]), xytext=(-8, 22),
                 textcoords="offset points", fontsize=9.5, color=RES, ha="right", va="bottom",
                 arrowprops=dict(arrowstyle="-", color=RES, lw=0.9))
    ax2.scatter([x2[-1]], [y2[-1]], s=54, color="#2b6f6a", zorder=8)
    ax2.annotate("11:32 714.16 (−2.67%)", xy=(x2[-1], y2[-1]), xytext=(-8, 24),
                 textcoords="offset points", fontsize=10.2, color="#2b6f6a", fontweight="bold",
                 ha="right", va="bottom",
                 arrowprops=dict(arrowstyle="-", color="#2b6f6a", lw=1.0))
    ax2.set_ylim(699.0, 726.0)
    ax2.set_ylabel("코스닥", fontsize=10.5, labelpad=8)
    ax2.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.2f}"))
    ax2.grid(axis="y", color=GRID, lw=0.9)
    ax2.set_axisbelow(True)
    for spine in ("top", "right"):
        ax2.spines[spine].set_visible(False)
    ax2.set_title("코스닥 — 고점 721.08에서 714.16으로, 오전 저점 702.59는 다시 오지 않았다",
                  fontsize=12.2, color=NAVY, fontweight="bold", pad=10, loc="left")

    ticks = x2[::6]
    ax2.set_xticks(ticks)
    ax2.set_xticklabels([t.strftime("%H:%M") for t in ticks], fontsize=9.0)
    ax2.set_xlim(x2[0], x2[-1])
    fig.tight_layout()
    fig.text(0.012, -0.012,
             "자료: 네이버금융 1분봉(한국거래소 집계, 2026-12-11 09:00~11:32). 코스피 09:00 시가 5,139.76(−3.95%), 코스닥 시가 709.22(−3.35%). 전일 종가(5,351.09·733.78)는 화면 위쪽 밖입니다.",
             fontsize=8.8, color="#5c6672")
    save(fig, f"{TAG}-index.png")


# ── 그림 2. 업종 등락률 ───────────────────────────────────────────────────
def chart_sectors():
    top = [
        ("소프트웨어", 9.29, 18, 52),
        ("부동산", 1.16, 10, 16),
        ("자동차부품", 0.30, 53, 84),
        ("방송·엔터", 0.29, 14, 32),
        ("식품", 0.11, 16, 68),
    ]
    bottom = [
        ("반도체·장비", -6.27, 7, 165),
        ("전자장비·기기", -6.22, 16, 80),
        ("은행", -5.08, 0, 10),
        ("전자제품", -5.05, 5, 10),
        ("생명보험", -4.38, 0, 3),
        ("전기장비", -4.03, 2, 30),
    ]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 6.0),
                                   gridspec_kw={"width_ratios": [1, 1]})
    fig.patch.set_facecolor("white")

    def draw(ax, data, title, positive):
        names = [d[0] for d in data][::-1]
        vals = [d[1] for d in data][::-1]
        y = list(range(len(vals)))
        ax.barh(y, vals, color=[UP if v > 0 else DOWN for v in vals], height=0.56, zorder=3)
        ax.set_yticks(y)
        ax.set_yticklabels(names, fontsize=11.2, color=INK)
        ax.axvline(0, color="#9aa3ad", lw=1.0, zorder=4)
        for yi, v, (_, _, r, f) in zip(y, vals, data[::-1]):
            if positive:
                ax.text(v + 0.3, yi, "%+.2f%%" % v, va="center", ha="left", fontsize=10.8,
                        color=UP, zorder=5, fontweight="bold")
                ax.text(-0.4, yi, "%d↑ / %d↓" % (r, f), va="center", ha="right",
                        fontsize=9.6, color="#7a838d", zorder=5)
            else:
                ax.text(v - 0.3, yi, "%+.2f%%" % v, va="center", ha="right", fontsize=10.8,
                        color=DOWN, zorder=5, fontweight="bold")
                ax.text(0.4, yi, "%d↑ / %d↓" % (r, f), va="center", ha="left",
                        fontsize=9.6, color="#7a838d", zorder=5)
        ax.set_xlim(-11.0, 11.0)
        ax.set_xticks([-9, -6, -3, 0, 3, 6, 9])
        ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
        ax.set_axisbelow(True)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
        ax.tick_params(axis="x", colors="#6b7280", labelsize=9.6, length=0)
        ax.tick_params(axis="y", length=0)
        ax.set_title(title, fontsize=12.6, color=NAVY, loc="left", pad=12, fontweight="bold")
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: "%+.0f%%" % v))
        ax.set_xlabel("막대 옆 숫자는 업종 등락률, 반대편 회색 숫자는 상승·하락 종목 수",
                      fontsize=9.4, color="#7a838d", labelpad=8)

    draw(ax1, top, "오른 업종 — 79개 중 5개", True)
    draw(ax2, bottom, "내린 업종 — 반도체·장비 174종목 중 165종목 하락", False)

    fig.suptitle("업종 등락률 — 플러스 업종이 09:38의 8개에서 5개로 줄었다",
                 fontsize=13.6, color=NAVY, fontweight="bold", x=0.012, ha="left", y=1.02)
    fig.tight_layout()
    fig.text(0.012, -0.035,
             "자료: 네이버금융 업종 랭킹(한국거래소 집계, 2026-12-11 11:31). 소프트웨어 +9.29%는 상장 첫날 엔키화이트햇(+190.61%)이 포함된 값이고, 77종목 가운데 오른 종목은 18개입니다.",
             fontsize=8.9, color="#5c6672")
    save(fig, f"{TAG}-sectors.png")


# ── 그림 3. 09:38 → 11:31 등락률 변화 ────────────────────────────────────
def chart_change():
    data = [
        ("인텔리빅스", -5.56, 29.96),
        ("한국피아이엠", 5.51, 22.60),
        ("하이젠알앤엠", 6.52, 21.74),
        ("브릴스", 8.20, 18.42),
        ("화신정공", 25.82, 17.60),
        ("서연이화", 18.35, 13.95),
        ("빅웨이브로보틱스", 0.37, 13.67),
        ("휴네시온", 21.15, 6.53),
        ("한국정보통신", 10.58, 3.47),
        ("삼성전자", -4.76, -5.40),
        ("한국전자인증", 3.50, -6.32),
        ("SK하이닉스", -6.55, -7.26),
    ]
    fig, ax = plt.subplots(figsize=(12.8, 7.6))
    fig.patch.set_facecolor("white")
    names = [d[0] for d in data][::-1]
    y = list(range(len(names)))
    X_OLD, X_NEW = -15.0, 37.0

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
    for x, lab in ((X_OLD, "09:38"), (X_NEW, "11:31")):
        ax.text(x, len(y) - 0.32, lab, fontsize=9.4, color="#8b949e", va="bottom",
                ha="left" if x < 0 else "right")
    ax.set_xlim(-16.5, 38.5)
    ax.set_ylim(-0.8, len(y) - 0.1)
    ax.set_xticks([-10, -5, 0, 5, 10, 15, 20, 25, 30])
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: "%+d%%" % v))
    ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(axis="x", colors="#6b7280", labelsize=9.6, length=0)
    ax.tick_params(axis="y", length=0)
    ax.set_title("같은 종목, 두 시간 뒤 — 왼쪽 숫자가 09:38(속 빈 점), 오른쪽 숫자가 11:31(색 점)",
                 fontsize=12.8, color=NAVY, fontweight="bold", loc="left", pad=12)
    fig.text(0.012, -0.02,
             "자료: 네이버금융 종목 목록 09:38·11:31(한국거래소 집계). 등락률은 전일 종가 대비입니다. 인텔리빅스는 11:07 상한가(+29.96%)에 도달했습니다.",
             fontsize=8.9, color="#5c6672")
    fig.tight_layout()
    save(fig, f"{TAG}-change.png")


# ── 그림 4. SK하이닉스 일봉 ───────────────────────────────────────────────
def chart_hynix():
    full = json.load(open(os.path.join(SRC, "day_hynix.json")))
    closes_all = [r["closePrice"] for r in full]

    def ma(n):
        out = []
        run = 0.0
        for i, c in enumerate(closes_all):
            run += c
            if i >= n:
                run -= closes_all[i - n]
            out.append(run / n if i + 1 >= n else None)
        return out

    ma_all = {k: ma(k) for k in (20, 60)}
    first = next(i for i, r in enumerate(full) if r["localDate"] >= "20260801")
    rows = full[first:-1]
    ma20 = ma_all[20][first:-1]
    ma60 = ma_all[60][first:-1]
    today = {"openPrice": 1189000, "highPrice": 1198000, "lowPrice": 1174000,
             "closePrice": 1176000, "accumulatedTradingVolume": 13100000}
    rows = rows + [dict(today, localDate="20261211")]
    n = len(rows)
    x = list(range(n))

    fig = plt.figure(figsize=(11.8, 7.2))
    gs = fig.add_gridspec(2, 1, height_ratios=[3.4, 1], hspace=0.06,
                          left=0.098, right=0.80, top=0.845, bottom=0.083)
    ax = fig.add_subplot(gs[0])
    axv = fig.add_subplot(gs[1], sharex=ax)
    fig.patch.set_facecolor("white")

    span = max(r["highPrice"] for r in rows) - min(r["lowPrice"] for r in rows)
    for i, r in zip(x, rows):
        color = UP if r["closePrice"] >= r["openPrice"] else DOWN
        ax.vlines(i, r["lowPrice"], r["highPrice"], color=color, lw=1.0, zorder=3)
        bottom = min(r["openPrice"], r["closePrice"])
        height = max(abs(r["closePrice"] - r["openPrice"]), span * 0.004)
        ax.bar(i, height, bottom=bottom, width=0.62, color=color, edgecolor=color, lw=0.5, zorder=3)
        axv.bar(i, r["accumulatedTradingVolume"], width=0.62, color=color, alpha=0.7, zorder=3)

    for series, color in ((ma20, MA20), (ma60, "#1f5f8b")):
        ys = [series[i] for i in range(n - 1)] + [None]
        pts = [(i, v) for i, v in zip(x, ys) if v is not None]
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color=color, lw=1.8, zorder=4)

    x_end = n + 4.0
    ax.set_xlim(-1, x_end)
    ax.set_ylim(1104000, 1960000)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.grid(axis="y", color=GRID, lw=0.8, zorder=0)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors="#6b7280", labelsize=10.4, length=0)
    plt.setp(ax.get_xticklabels(), visible=False)

    ax.axhline(1183600, color=SUP, ls=(0, (5, 3)), lw=1.3, zorder=2)
    ax.text(2, 1150000, "20일선 1,183,600원 (12/10 기준 20일 종가 평균)", fontsize=9.6, color=SUP,
            va="center", ha="left")

    ax.text(n - 2, 1903000, "12/11 11:32 1,176,000원 (−7.26%)\n09:38 1,185,000원(20일선 위) → 11:31 0.64% 아래로 이탈",
            fontsize=9.6, color=DOWN, ha="right", va="top", linespacing=1.5, zorder=8,
            bbox=dict(boxstyle="round,pad=0.32", fc="white", ec=DOWN, lw=0.8, alpha=0.96))

    axv.yaxis.set_major_formatter(FuncFormatter(lambda v, _: "{:,.0f}".format(v / 1e4)))
    axv.grid(axis="y", color=GRID, lw=0.8, zorder=0)
    axv.set_axisbelow(True)
    for side in ("top", "right", "left"):
        axv.spines[side].set_visible(False)
    axv.spines["bottom"].set_color(GRID)
    axv.tick_params(colors="#6b7280", labelsize=10.4, length=0)
    axv.set_ylim(0, max(r["accumulatedTradingVolume"] for r in rows) * 1.2)

    ticks, labels, seen = [], [], set()
    for i, r in enumerate(rows):
        d = datetime.strptime(r["localDate"], "%Y%m%d")
        key = (d.year, d.month)
        if key not in seen:
            seen.add(key)
            if d.day <= 5:
                ticks.append(i)
                labels.append("%d월" % d.month)
    axv.set_xticks(ticks)
    axv.set_xticklabels(labels, color="#6b7280", fontsize=10.6)
    for t in ticks:
        axv.axvline(t, color="#efebe3", lw=0.8, zorder=0)

    fig.text(0.098, 0.952, "SK하이닉스 (000660) · 코스피", fontsize=17.4, color=NAVY)
    fig.text(0.098, 0.905,
             "일봉 2026.08.01~12.10 + 12/11 11:32 현재 · 09:38에는 20일선 위(1,185,000원), 11:31에는 아래(1,176,000원)",
             fontsize=10.6, color="#6b7280")
    handles = [
        Line2D([0], [0], color=MA20, lw=1.6, label="20일선"),
        Line2D([0], [0], color="#1f5f8b", lw=1.6, label="60일선"),
        Line2D([0], [0], color=UP, lw=5, label="상승"),
        Line2D([0], [0], color=DOWN, lw=5, label="하락"),
    ]
    fig.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.094, 0.855), ncol=4,
               frameon=False, fontsize=10.4, handlelength=1.8, columnspacing=1.3)
    fig.text(0.012, 0.004,
             "자료: 네이버금융 일별 시세(2026-08-01~12-10)와 12/11 11:32 장중 시세. 20일선은 12/10까지 20거래일 종가 평균입니다. 거래량 단위 만주.",
             fontsize=8.7, color="#5c6672")
    save(fig, f"{TAG}-000660.png")


if __name__ == "__main__":
    setup_font()
    chart_index()
    chart_sectors()
    chart_change()
    chart_hynix()
