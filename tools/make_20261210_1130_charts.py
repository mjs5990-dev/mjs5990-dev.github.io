#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — 2026-12-10 11:30 장중 시황용 차트 생성기

1) 09:00~11:33 코스피·코스닥 분봉 (갭 상승 → 10:47 저점 → 반등)
2) 업종 등락률 — 소프트웨어가 1위로 교체
3) 09:38 → 11:31 주도주 등락률 변화 (변화량 막대)
4) 지니언스 일봉 (52주 신고가)

  python3 tools/make_20261210_1130_charts.py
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
SRC = "/workspace/tmp/mk1130"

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

TAG = "2026-12-10-intraday-1130"

PREV_KOSPI = 5260.88
PREV_KOSDAQ = 724.63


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


def load_min(name):
    rows = json.load(open(os.path.join(SRC, name + ".json")))
    return [(datetime.strptime(r["localDateTime"], "%Y%m%d%H%M%S"), r["currentPrice"]) for r in rows]


# ── 그림 1. 코스피·코스닥 09:00~11:33 ─────────────────────────────────────
def chart_index():
    kospi = load_min("min_kospi")
    kosdaq = load_min("min_kosdaq")
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13.0, 9.2), sharex=True,
                                   gridspec_kw={"height_ratios": [1.3, 1]})
    fig.patch.set_facecolor("white")

    x1 = [t for t, _ in kospi]
    y1 = [v for _, v in kospi]
    ax1.plot(x1, y1, color=NAVY, lw=2.0, zorder=4)
    ax1.axhline(PREV_KOSPI, color="#8a6a3b", ls=(0, (6, 3)), lw=1.2, zorder=1)
    ax1.text(x1[-1], PREV_KOSPI + 5, "전일 종가 5,260.88", fontsize=9.3, color="#8a6a3b",
             va="bottom", ha="right")

    t938 = datetime(2026, 12, 10, 9, 38)
    ax1.axvline(t938, color="#6b7580", ls=(0, (1, 2.5)), lw=1.3, zorder=1)
    ax1.text(t938, 5471, "09:38 글 쓴 자리 5,392.89 (+2.51%)", fontsize=9.3, color="#4a5460",
             va="top", ha="right")

    ax1.axhline(5445.97, color=RES, ls=(0, (2, 2)), lw=1.1, zorder=2)
    ax1.axhline(5292.49, color=SUP, ls=(0, (2, 2)), lw=1.1, zorder=2)
    ax1.text(datetime(2026, 12, 10, 10, 50), 5292.49 - 5, "10:47 저점 5,292.49 (+0.60%)",
             fontsize=9.4, color=SUP, va="top", ha="left")

    pk = max(range(len(y1)), key=lambda i: y1[i])
    ax1.scatter([x1[pk]], [y1[pk]], s=40, color=RES, zorder=6)
    ax1.annotate("09:10 고점 5,445.97 (+3.52%)", xy=(x1[pk], y1[pk]), xytext=(52, -14),
                 textcoords="offset points", fontsize=9.4, color=RES, ha="left", va="top",
                 arrowprops=dict(arrowstyle="-", color=RES, lw=0.9))
    ax1.scatter([x1[-1]], [y1[-1]], s=54, color=UP, zorder=7)
    ax1.annotate("11:33 5,365.48\n(+1.99%)", xy=(x1[-1], y1[-1]), xytext=(-14, 34),
                 textcoords="offset points", fontsize=10.2, color=UP, fontweight="bold",
                 ha="right", arrowprops=dict(arrowstyle="-", color=UP, lw=1.0))
    ax1.set_ylim(5244, 5474)
    ax1.set_ylabel("코스피", fontsize=10.5, labelpad=8)
    ax1.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax1.grid(axis="y", color=GRID, lw=0.9)
    ax1.set_axisbelow(True)
    for spine in ("top", "right"):
        ax1.spines[spine].set_visible(False)
    ax1.set_title("코스피 — 3.10% 갭으로 열어 09:10 5,445.97, 10:47 5,292.49까지 밀렸다가 11시 이후 반등",
                  fontsize=13.2, color=NAVY, fontweight="bold", pad=12, loc="left")

    x2 = [t for t, _ in kosdaq]
    y2 = [v for _, v in kosdaq]
    ax2.plot(x2, y2, color="#2b6f6a", lw=2.0, zorder=4)
    ax2.axhline(PREV_KOSDAQ, color="#8a6a3b", ls=(0, (6, 3)), lw=1.2, zorder=1)
    ax2.text(x2[-1], PREV_KOSDAQ + 0.5, "전일 종가 724.63", fontsize=9.3, color="#8a6a3b",
             va="bottom", ha="right")
    ax2.axhline(746.43, color=RES, ls=(0, (2, 2)), lw=1.1, zorder=2)
    ax2.text(datetime(2026, 12, 10, 9, 16), 746.43 + 0.5, "09:07 고점 746.43 (+3.01%)",
             fontsize=9.4, color=RES, va="bottom", ha="left")
    ax2.axhline(721.36, color=SUP, ls=(0, (2, 2)), lw=1.1, zorder=2)
    ax2.text(datetime(2026, 12, 10, 10, 50), 721.36 - 0.5, "10:47 저점 721.36 (전일 종가 아래)",
             fontsize=9.4, color=SUP, va="top", ha="left")
    ax2.axvline(t938, color="#6b7580", ls=(0, (1, 2.5)), lw=1.2, zorder=1)
    ax2.scatter([x2[-1]], [y2[-1]], s=48, color="#2b6f6a", zorder=7)
    ax2.annotate("11:32 729.56\n(+0.68%)", xy=(x2[-1], y2[-1]), xytext=(-12, 34),
                 textcoords="offset points", fontsize=10.0, color="#2b6f6a", fontweight="bold",
                 ha="right", arrowprops=dict(arrowstyle="-", color="#2b6f6a", lw=1.0))
    ax2.set_ylim(716, 755)
    ax2.set_ylabel("코스닥", fontsize=10.5, labelpad=8)
    ax2.grid(axis="y", color=GRID, lw=0.9)
    ax2.set_axisbelow(True)
    for spine in ("top", "right"):
        ax2.spines[spine].set_visible(False)
    ax2.set_title("코스닥 — 09:07 746.43 고점, 10:47 721.36까지 전일 종가를 밑돌았다가 729선 회복",
                  fontsize=12.4, color=NAVY, fontweight="bold", pad=10, loc="left")

    step = 12
    ticks = x2[::step]
    ax2.set_xticks(ticks)
    ax2.set_xticklabels([t.strftime("%H:%M") for t in ticks], fontsize=8.6)
    ax2.set_xlim(x2[0], x2[-1])
    fig.text(0.012, 0.005,
             "자료: 네이버금융 1분봉(한국거래소 집계, 2026-12-10 09:00~11:33). 장중 값은 잠정치입니다.",
             fontsize=9, color="#5c6672")
    fig.tight_layout()
    save(fig, f"{TAG}-index.png")


# ── 그림 2. 업종 등락률 ────────────────────────────────────────────────────
def chart_sectors():
    rows = [
        ("소프트웨어", 5.90, "45↑ 21↓"),
        ("건강관리기술", 5.29, "10↑ 3↓"),
        ("전자제품", 4.79, "10↑ 5↓"),
        ("IT서비스", 3.27, "72↑ 39↓"),
        ("반도체·반도체장비", 2.82, "97↑ 74↓"),
        ("전자장비·기기", 2.56, "46↑ 52↓"),
        ("통신장비", 2.30, "27↑ 20↓"),
        ("전기제품", 2.22, "25↑ 35↓"),
        ("자동차부품", 1.48, "74↑ 62↓"),
        ("화학", 1.21, "50↑ 65↓"),
        ("은행", -0.64, "1↑ 10↓"),
        ("해운사", -0.68, "3↑ 7↓"),
        ("섬유·의류·신발", -0.89, "30↑ 44↓"),
        ("카드", -0.92, "0↑ 1↓"),
        ("손해보험", -1.08, "4↑ 7↓"),
        ("건축자재", -1.24, "9↑ 38↓"),
        ("가구", -1.36, "3↑ 7↓"),
        ("문구류", -1.76, "0↑ 1↓"),
    ]
    fig, ax = plt.subplots(figsize=(12.0, 9.4))
    fig.patch.set_facecolor("white")
    names = [f"{r[0]}   ({r[2]})" for r in rows][::-1]
    vals = [r[1] for r in rows][::-1]
    ys = list(range(len(rows)))
    ax.barh(names, vals, color=[bar_color(v) for v in vals], height=0.62)
    for y, v in zip(ys, vals):
        off = 0.14 if v >= 0 else -0.14
        ax.text(v + off, y, f"{v:+.2f}%", va="center",
                ha="left" if v >= 0 else "right", fontsize=10.4, color=INK, fontweight="bold")
    ax.axvline(0, color=INK, lw=1.1)
    ax.set_xlim(-3.0, 7.0)
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", labelsize=10.4)
    ax.tick_params(axis="x", labelsize=9.5)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, p: f"{x:.0f}%"))
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.set_title("업종 등락률 — 09:37의 1~2위(전자제품·반도체) 대신 소프트웨어가 1위로 올라섰다",
                 fontsize=13.2, color=NAVY, fontweight="bold", pad=12, loc="left")
    fig.text(0.012, 0.005,
             "자료: 네이버금융 업종 랭킹(한국거래소 집계, 2026-12-10 11:31). 괄호는 상승·하락 종목 수입니다.",
             fontsize=9, color="#5c6672")
    fig.tight_layout()
    save(fig, f"{TAG}-sectors.png")


# ── 그림 3. 09:38 → 11:31 변화 ────────────────────────────────────────────
def chart_change():
    rows = [
        ("지니언스", 3.74, 12.41, "3,203억"),
        ("안랩", 6.00, 12.26, "1,226억"),  # 09:38 값은 미확인 → 제외 처리
    ]
    # 09:38 값이 확인된 종목만 사용
    rows = [
        ("지니언스", 3.74, 12.41, "3,203억"),
        ("버넥트", 20.80, 26.59, "73억"),
        ("자이언트스텝", 26.08, 29.99, "61억"),
        ("이글루", -1.21, 1.28, "97억"),
        ("삼현", 17.96, 14.22, "4,169억"),
        ("한국피아이엠", 23.21, 17.41, "1,110억"),
        ("SK하이닉스", 4.39, 3.91, "2조 9,866억"),
        ("삼성전자", 3.67, 2.36, "2조 7,048억"),
        ("LG이노텍", 8.13, 6.99, "446억"),
        ("에스피지", 9.67, 5.37, "927억"),
        ("아톤", 15.38, 8.18, "1,995억"),
        ("레인보우로보틱스", 7.37, 1.89, "1,013억"),
        ("현대모비스", 3.05, 2.12, "1,028억"),
        ("현대약품", 2.51, -0.36, "800억"),
        ("에이엘로봇", -4.59, -7.68, "498억"),
        ("이랜시스", -0.14, -2.23, "332억"),
    ]
    rows = sorted(rows, key=lambda r: r[2] - r[1])
    fig, ax = plt.subplots(figsize=(13.2, 8.6))
    fig.patch.set_facecolor("white")
    deltas = [r[2] - r[1] for r in rows]
    names = [r[0] for r in rows]
    ys = list(range(len(rows)))
    ax.barh(names, deltas, color=[bar_color(d) for d in deltas], height=0.62)
    for y, r, d in zip(ys, rows, deltas):
        off = 0.22 if d >= 0 else -0.22
        ax.text(d + off, y, f"{d:+.2f}p", va="center", ha="left" if d >= 0 else "right",
                fontsize=10.0, color=INK, fontweight="bold")
        ax.text(10.9, y, f"{r[1]:+.2f}% → {r[2]:+.2f}%", va="center", ha="left",
                fontsize=9.8, color="#3a4450")
        ax.text(17.6, y, f"{r[3]}", va="center", ha="right", fontsize=9.6, color="#5c6672")
    ax.axvline(0, color=INK, lw=1.1)
    ax.set_xlim(-9.6, 17.8)
    ax.set_xticks([-8, -6, -4, -2, 0, 2, 4, 6, 8])
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", labelsize=10.8)
    ax.tick_params(axis="x", labelsize=9.4)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, p: f"{x:+.0f}p" if x else "0"))
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.text(10.9, len(rows) - 0.35, "09:38 → 11:31", fontsize=9.4, color="#7a848f",
            ha="left", va="bottom")
    ax.text(17.6, len(rows) - 0.35, "11:31 거래대금", fontsize=9.4, color="#7a848f",
            ha="right", va="bottom")
    ax.set_title("09:38 → 11:31 등락률 변화 — 두 자릿수로 더 오른 건 지니언스 하나, 나머지는 대부분 뒤로 밀렸다",
                 fontsize=12.8, color=NAVY, fontweight="bold", pad=14, loc="left")
    fig.text(0.012, 0.005,
             "자료: 네이버금융 종목 시세(2026-12-10 09:38·11:31, 넥스트레이드 합산). 막대는 등락률 변화량(퍼센트포인트)입니다.",
             fontsize=9, color="#5c6672")
    fig.tight_layout()
    save(fig, f"{TAG}-change.png")


# ── 그림 4. 지니언스 일봉 ─────────────────────────────────────────────────
def chart_jiniance():
    rows = json.load(open(os.path.join(SRC, "day_jiniance.json")))
    data = []
    for r in rows:
        d = datetime.strptime(r["localDate"], "%Y%m%d").date()
        data.append({"date": d, "o": r["openPrice"], "h": r["highPrice"],
                     "l": r["lowPrice"], "c": r["closePrice"], "v": r["accumulatedTradingVolume"]})
    data = [r for r in data if r["date"] >= datetime(2026, 8, 3).date()]
    data[-1]["c"] = 75200.0  # 오른쪽 봉은 11:31 현재가로
    closes = [r["c"] for r in data]

    def ma(n, i):
        if i + 1 < n:
            return None
        return sum(closes[i + 1 - n:i + 1]) / n

    ma20 = [ma(20, i) for i in range(len(data))]
    ma60 = [ma(60, i) for i in range(len(data))]
    x = list(range(len(data)))

    fig, (ax, axv) = plt.subplots(2, 1, figsize=(12.6, 8.8),
                                  gridspec_kw={"height_ratios": [3.05, 1]}, sharex=True)
    fig.patch.set_facecolor("white")
    for i, r in enumerate(data):
        color = UP if r["c"] >= r["o"] else DOWN
        ax.plot([i, i], [r["l"], r["h"]], color=color, lw=1.0, zorder=2)
        ax.plot([i, i], [r["o"], r["c"]], color=color, lw=4.0, solid_capstyle="butt", zorder=3)
    ax.plot(x, [v if v else float("nan") for v in ma20], color=MA20, lw=1.4, label="20일선")
    ax.plot(x, [v if v else float("nan") for v in ma60], color=MA60, lw=1.4, label="60일선")

    ax.axhline(66900, color="#8a6a3b", ls=(0, (2, 2)), lw=1.2)
    ax.text(0.3, 66900 - 2200, "전일 종가 66,900원 — 오늘 시가 64,500원", fontsize=9.4,
            color="#8a6a3b", va="top", ha="left")
    ax.axhline(76600, color="#b03a2e", ls=(0, (1, 2)), lw=1.2)
    ax.text(0.3, 76600 + 1300, "오늘 고가 76,600원 = 52주 신고가", fontsize=9.4,
            color="#b03a2e", va="bottom", ha="left")
    ax.scatter([len(data) - 1], [75200], s=54, color=NAVY, zorder=6)
    ax.annotate("11:31 75,200원\n(+12.41%)", xy=(len(data) - 1, 75200), xytext=(-18, 54),
                textcoords="offset points", ha="right", fontsize=10.2, color=NAVY,
                fontweight="bold", arrowprops=dict(arrowstyle="-", color=NAVY, lw=1.0))
    ax.set_ylim(10000, 88000)
    ax.set_ylabel("주가(원)", fontsize=10.5)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax.grid(axis="y", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.legend(loc="upper left", fontsize=10, frameon=False)
    ax.set_title("지니언스(263860) 일봉 2026-08-03~12-10 — 11월 24,000원대에서 세 배, 오늘 76,600원으로 52주 신고가",
                 fontsize=12.8, color=NAVY, fontweight="bold", pad=14, loc="left")

    vol_colors = [UP if r["c"] >= r["o"] else DOWN for r in data]
    axv.bar(x, [r["v"] / 1000 for r in data], color=vol_colors, width=0.62)
    axv.set_ylabel("거래량(천주)", fontsize=9.5)
    axv.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    axv.grid(axis="y", color=GRID, lw=0.8)
    axv.set_axisbelow(True)
    for spine in ("top", "right"):
        axv.spines[spine].set_visible(False)
    step = max(1, len(data) // 12)
    ticks = list(range(0, len(data), step))
    axv.set_xticks(ticks)
    axv.set_xticklabels([data[i]["date"].strftime("%m/%d") for i in ticks], fontsize=9)
    fig.text(0.012, 0.005,
             "자료: 네이버금융 일별 시세(종가 기준 이동평균 계산). 오른쪽 봉은 11:31 현재가로 그린 장중 값입니다.",
             fontsize=9, color="#5c6672")
    fig.tight_layout()
    save(fig, f"{TAG}-263860.png")


if __name__ == "__main__":
    setup_font()
    chart_index()
    chart_sectors()
    chart_change()
    chart_jiniance()
