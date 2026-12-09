#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — 2026-12-09 11:30 장중 시황용 차트 생성기

1) 11:45 장중 주도 섹터·주도주 (업종 등락률 + 종목 등락률 가로 바)
2) 09:43 → 11:45 두 시간의 온도차 (주도주·지수 등락률 비교)
3) 현대모비스 일봉 (지지·저항·이동평균)

  python3 tools/make_20261209_1130_charts.py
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
DATA_DIR = os.path.join(ROOT, "data")
OUT_DIR = os.path.join(ROOT, "assets", "charts")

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
MA60 = "#1f5f8b"

TAG = "2026-12-09-intraday-1130"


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
    path = os.path.join(OUT_DIR, name)
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("saved", path)


def bar_color(v):
    return UP if v > 0 else DOWN


# ── 그림 1. 11:45 주도 섹터·주도주 ──────────────────────────────────────────
def chart_leaders():
    sectors = [
        ("자동차부품", 5.14),
        ("항공화물운송·물류", 3.52),
        ("출판", 3.51),
        ("해운사", 3.39),
        ("생명과학 도구·서비스", 2.85),
        ("IT서비스", 2.27),
        ("화장품", 1.81),
        ("제약", 1.67),
        ("기계", 1.58),
        ("반도체·반도체장비", -2.37),
        ("전기장비(전력기기)", -2.57),
    ]
    stocks = [
        ("삼성공조", 29.92, "상한가"),
        ("이랜시스", 25.75, "812억"),
        ("케이엔솔", 22.88, "133억"),
        ("한국정보통신", 22.66, "510억"),
        ("에스투더블유", 21.95, "687억"),
        ("에이엘로봇", 17.70, "2,346억"),
        ("코오롱티슈진", 16.15, "1,128억"),
        ("삼현", 12.11, "656억"),
        ("현대모비스", 8.41, "1,630억"),
        ("클로봇", 8.90, "262억"),
        ("현대오토에버", 5.67, "622억"),
        ("GST", 5.48, "360억"),
        ("HMM", 3.33, "270억"),
        ("한컴위드", 0.43, "1,126억"),
        ("SK하이닉스", -2.52, "1조1,178억"),
        ("삼성전자", -2.35, "9,391억"),
        ("지니언스", -3.18, "1,746억"),
        ("HD현대일렉트릭", -6.16, "414억"),
    ]

    fig, axes = plt.subplots(1, 2, figsize=(15.2, 8.6), gridspec_kw={"width_ratios": [1, 1.34]})
    fig.patch.set_facecolor("white")

    ax = axes[0]
    names = [s[0] for s in sectors][::-1]
    vals = [s[1] for s in sectors][::-1]
    ax.barh(names, vals, color=[bar_color(v) for v in vals], height=0.62)
    for i, v in enumerate(vals):
        off = 0.16 if v >= 0 else -0.16
        ax.text(v + off, i, f"{v:+.2f}%", va="center",
                ha="left" if v >= 0 else "right", fontsize=10.5, color=INK, fontweight="bold")
    ax.axvline(0, color=INK, lw=1.1)
    ax.set_xlim(-4.2, 7.4)
    ax.set_title("업종 등락률 — 자동차부품이 1위, 반도체·전기장비가 하위",
                 fontsize=13.5, color=NAVY, fontweight="bold", pad=12, loc="left")
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", labelsize=11)
    ax.tick_params(axis="x", labelsize=9.5)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, p: f"{x:.0f}%"))
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)

    ax = axes[1]
    names = [f"{s[0]}  ({s[2]})" for s in stocks][::-1]
    vals = [s[1] for s in stocks][::-1]
    ax.barh(names, vals, color=[bar_color(v) for v in vals], height=0.66)
    for i, v in enumerate(vals):
        off = 0.45 if v >= 0 else -0.45
        ax.text(v + off, i, f"{v:+.2f}%", va="center",
                ha="left" if v >= 0 else "right", fontsize=10, color=INK, fontweight="bold")
    ax.axvline(0, color=INK, lw=1.1)
    ax.set_xlim(-11, 36)
    ax.set_title("개별 종목 — 괄호는 11:36~11:37 거래대금",
                 fontsize=13.5, color=NAVY, fontweight="bold", pad=12, loc="left")
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", labelsize=10.5)
    ax.tick_params(axis="x", labelsize=9.5)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, p: f"{x:.0f}%"))
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)

    fig.suptitle("12월 9일 11:45 장중 — 코스피는 반등을 반납했지만, 오른 업종은 자동차부품·해운·기계",
                 fontsize=15.5, color=INK, fontweight="bold", x=0.012, ha="left", y=1.02)
    fig.text(0.012, -0.015,
             "자료: 네이버금융 실시간 랭킹·업종(한국거래소 집계, 2026-12-09 11:36~11:45). 장중 잠정치이며 집계처·시각에 따라 달라질 수 있습니다.",
             fontsize=9, color="#5c6672")
    fig.tight_layout()
    save(fig, f"{TAG}-leaders.png")


# ── 그림 2. 09:43 → 11:45 두 시간의 온도차 ─────────────────────────────────
def chart_two_hours():
    rows = [
        ("삼성공조", 29.92, 29.92),
        ("케이엔솔", 23.14, 22.88),
        ("GST", 7.34, 5.48),
        ("에이엘로봇", 12.20, 17.70),
        ("현대모비스", 6.96, 8.41),
        ("현대오토에버", 6.41, 5.67),
        ("한컴위드", 3.46, 0.43),
        ("지니언스", -2.73, -3.18),
        ("SK하이닉스", -1.50, -2.52),
        ("삼성전자", -1.76, -2.35),
        ("코스피(지수)", -0.58, -0.91),
        ("코스닥(지수)", -0.85, 0.01),
    ]
    fig, ax = plt.subplots(figsize=(11.6, 8.4))
    fig.patch.set_facecolor("white")
    n = len(rows)
    ys = list(range(n))[::-1]
    h = 0.36
    old = [r[1] for r in rows]
    new = [r[2] for r in rows]
    ax.barh([y + h / 2 for y in ys], old, height=h, color="#b9c3cf", label="09:43 (오전 글 기준)")
    ax.barh([y - h / 2 for y in ys], new, height=h,
            color=[bar_color(v) for v in new], label="11:45 (지금)")
    for y, o, v in zip(ys, old, new):
        ax.text(o + (0.45 if o >= 0 else -0.45), y + h / 2, f"{o:+.2f}%",
                va="center", ha="left" if o >= 0 else "right", fontsize=9.3, color="#5c6672")
        ax.text(v + (0.45 if v >= 0 else -0.45), y - h / 2, f"{v:+.2f}%",
                va="center", ha="left" if v >= 0 else "right", fontsize=9.8, color=INK, fontweight="bold")
    ax.set_yticks(ys)
    ax.set_yticklabels([r[0] for r in rows], fontsize=11.5)
    ax.axvline(0, color=INK, lw=1.2)
    ax.set_xlim(-9, 36)
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, p: f"{x:.0f}%"))
    ax.tick_params(axis="x", labelsize=9.5)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.legend(loc="lower right", fontsize=10, frameon=False)
    ax.set_title("두 시간 사이에 무엇이 더 오르고 무엇이 더 빠졌나 — 09:43 vs 11:45",
                 fontsize=14.5, color=NAVY, fontweight="bold", pad=14, loc="left")
    fig.text(0.012, 0.005,
             "자료: 네이버금융 실시간 시세(한국거래소 집계, 2026-12-09 09:42~43 / 11:36~11:45). 코스피·코스닥은 지수 등락률입니다.",
             fontsize=9, color="#5c6672")
    fig.tight_layout()
    save(fig, f"{TAG}-twohours.png")


# ── 그림 3. 현대모비스 일봉 ────────────────────────────────────────────────
def naver(sym):
    path = os.path.join(DATA_DIR, "naver-%s.json" % sym)
    raw = open(path).read()
    data = json.loads(raw.replace("'", '"'))
    rows = []
    for r in data[1:]:
        d = datetime.strptime(r[0], "%Y%m%d").date()
        o, h, l, c, v = (float(x) for x in r[1:6])
        rows.append({"date": d, "o": o, "h": h, "l": l, "c": c, "v": v})
    return rows


def moving(rows, n, i):
    if i + 1 < n:
        return None
    return sum(r["c"] for r in rows[i + 1 - n:i + 1]) / n


def chart_mobis():
    rows = naver("012330")
    rows = [r for r in rows if r["date"] >= datetime(2026, 9, 1).date()]
    labels = [r["date"] for r in rows]
    closes = [r["c"] for r in rows]
    ma20 = [moving(rows, 20, i) for i in range(len(rows))]
    ma60 = [moving(rows, 60, i) for i in range(len(rows))]
    x = list(range(len(rows)))

    fig, (ax, axv) = plt.subplots(
        2, 1, figsize=(12.6, 8.8), gridspec_kw={"height_ratios": [3.05, 1]}, sharex=True
    )
    fig.patch.set_facecolor("white")

    for i, r in enumerate(rows):
        color = UP if r["c"] >= r["o"] else DOWN
        ax.plot([i, i], [r["l"], r["h"]], color=color, lw=1.0, zorder=2)
        ax.plot([i, i], [r["o"], r["c"]], color=color, lw=4.2, solid_capstyle="butt", zorder=3)
    ax.plot(x, [v if v else float("nan") for v in ma20], color=MA20, lw=1.5, label="20일선")
    ax.plot(x, [v if v else float("nan") for v in ma60], color=MA60, lw=1.5, label="60일선")

    prev_close = 345000
    ax.axhline(prev_close, color=RES, ls=(0, (6, 3)), lw=1.4)
    ax.text(0.4, 345000 + 1600, "12/8 종가 345,000원(저항)",
            ha="left", va="bottom", fontsize=9.6, color=RES)
    ax.axhline(384000, color="#8a6a3b", ls=(0, (2, 2)), lw=1.2)
    ax.text(0.4, 384000 + 1800, "오늘 고가 384,000원", ha="left", va="bottom",
            fontsize=9.6, color="#8a6a3b")
    ax.axhline(341000, color=SUP, ls=(0, (2, 2)), lw=1.2)
    ax.text(0.4, 341000 - 1800, "오늘 저가 341,000원", ha="left", va="top", fontsize=9.6, color=SUP)
    ax.scatter([len(rows) - 1], [closes[-1]], s=52, color=NAVY, zorder=6)
    ax.annotate("11:37 374,000원\n(+8.41%)",
                xy=(len(rows) - 1, closes[-1]), xytext=(-26, 34), textcoords="offset points",
                ha="right", fontsize=10.5, color=NAVY, fontweight="bold",
                arrowprops=dict(arrowstyle="-", color=NAVY, lw=1.0))

    ax.set_ylim(300000, 470000)
    ax.set_ylabel("주가(원)", fontsize=10.5)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax.grid(axis="y", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.legend(loc="lower left", fontsize=10, frameon=False)
    ax.set_title("현대모비스(012330) 일봉 2026-09-01~12-09 — 9월 고점에서 내려와 34만~38만원 박스, 오늘 장중 38만4,000원",
                 fontsize=13.2, color=NAVY, fontweight="bold", pad=14, loc="left")

    vol_colors = [UP if r["c"] >= r["o"] else DOWN for r in rows]
    axv.bar(x, [r["v"] / 1000 for r in rows], color=vol_colors, width=0.62)
    axv.set_ylabel("거래량(천주)", fontsize=9.5)
    axv.grid(axis="y", color=GRID, lw=0.8)
    axv.set_axisbelow(True)
    for spine in ("top", "right"):
        axv.spines[spine].set_visible(False)

    step = max(1, len(rows) // 12)
    ticks = list(range(0, len(rows), step))
    axv.set_xticks(ticks)
    axv.set_xticklabels([labels[i].strftime("%m/%d") for i in ticks], fontsize=9)
    fig.text(0.012, 0.005,
             "자료: 네이버금융 일별 시세(종가 기준 이동평균 계산). 오늘 봉은 11:37 현재가로 그린 장중 값입니다.",
             fontsize=9, color="#5c6672")
    fig.tight_layout()
    save(fig, f"{TAG}-012330.png")


if __name__ == "__main__":
    setup_font()
    chart_leaders()
    chart_two_hours()
    chart_mobis()
