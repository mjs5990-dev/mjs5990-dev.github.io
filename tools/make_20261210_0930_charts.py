#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — 2026-12-10 09:30 장중 시황용 차트 생성기

1) 09:00~09:38 코스피·코스닥 분봉 경로 (갭 상승 후 되돌림)
2) 업종 등락률 — 전자제품·반도체가 위, 은행·보험·항공이 아래
3) 주도주 등락률 + 거래대금
4) 삼현 일봉 (지지·저항·이동평균)

  python3 tools/make_20261210_0930_charts.py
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
SRC = "/workspace/tmp/mk10"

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

TAG = "2026-12-10-intraday-0930"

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
    out = []
    for r in rows:
        t = r["localDateTime"]
        out.append((datetime.strptime(t, "%Y%m%d%H%M%S"), r["currentPrice"]))
    return out


# ── 그림 1. 코스피·코스닥 09:00~09:38 ─────────────────────────────────────
def chart_index():
    kospi = load_min("min_kospi")
    kosdaq = load_min("min_kosdaq")
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12.8, 8.6), sharex=True,
                                   gridspec_kw={"height_ratios": [1.25, 1]})
    fig.patch.set_facecolor("white")

    x1 = [t for t, _ in kospi]
    y1 = [v for _, v in kospi]
    ax1.plot(x1, y1, color=NAVY, lw=2.0)
    ax1.axhline(PREV_KOSPI, color="#8a6a3b", ls=(0, (6, 3)), lw=1.2)
    ax1.text(x1[0], PREV_KOSPI + 3, "전일 종가 5,260.88", fontsize=9.5, color="#8a6a3b", va="bottom")
    ax1.axhline(5445.97, color=RES, ls=(0, (2, 2)), lw=1.2)
    ax1.text(x1[-1], 5445.97 + 3, "09:10 고점 5,445.97 (+3.52%)", fontsize=9.6, color=RES,
             va="bottom", ha="right")
    ax1.axhline(5367.74, color=SUP, ls=(0, (2, 2)), lw=1.2)
    ax1.text(x1[6], 5367.74 - 5, "09:24 저점 5,367.74 (+2.03%)", fontsize=9.6, color=SUP,
             va="top", ha="left")
    ax1.scatter([x1[0]], [y1[0]], s=40, color=INK, zorder=5)
    ax1.annotate("시가 5,424.23 (+3.10%)", xy=(x1[0], y1[0]), xytext=(20, -44),
                 textcoords="offset points", fontsize=9.8, color=INK, ha="left",
                 arrowprops=dict(arrowstyle="-", color=INK, lw=0.9))
    ax1.scatter([x1[-1]], [y1[-1]], s=52, color=UP, zorder=6)
    ax1.annotate("09:37 5,392.89\n(+2.51%)", xy=(x1[-1], y1[-1]), xytext=(-10, 26),
                 textcoords="offset points", fontsize=10.2, color=UP, fontweight="bold", ha="right",
                 arrowprops=dict(arrowstyle="-", color=UP, lw=1.0))
    ax1.set_ylim(5230, 5470)
    ax1.set_ylabel("코스피", fontsize=10.5)
    ax1.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax1.grid(axis="y", color=GRID, lw=0.9)
    ax1.set_axisbelow(True)
    for spine in ("top", "right"):
        ax1.spines[spine].set_visible(False)
    ax1.set_title("코스피 — 3.10% 갭 상승으로 출발, 09:10 고점 뒤 78포인트를 반납했다가 다시 5,390선",
                  fontsize=13.4, color=NAVY, fontweight="bold", pad=12, loc="left")

    x2 = [t for t, _ in kosdaq]
    y2 = [v for _, v in kosdaq]
    ax2.plot(x2, y2, color="#2b6f6a", lw=2.0)
    ax2.axhline(PREV_KOSDAQ, color="#8a6a3b", ls=(0, (6, 3)), lw=1.2)
    ax2.text(x2[0], PREV_KOSDAQ + 0.5, "전일 종가 724.63", fontsize=9.5, color="#8a6a3b", va="bottom")
    ax2.axhline(746.43, color=RES, ls=(0, (2, 2)), lw=1.2)
    ax2.text(x2[-1], 746.43 + 0.4, "09:07 고점 746.43 (+3.01%)", fontsize=9.6, color=RES,
             va="bottom", ha="right")
    ax2.axhline(737.53, color=SUP, ls=(0, (2, 2)), lw=1.2)
    ax2.text(x2[5], 737.53 - 0.45, "09:36 저점 737.53 (+1.78%)", fontsize=9.6, color=SUP,
             va="top", ha="left")
    ax2.scatter([x2[-1]], [y2[-1]], s=48, color="#2b6f6a", zorder=6)
    ax2.annotate("09:37 738.69\n(+1.94%)", xy=(x2[-1], y2[-1]), xytext=(-14, 40),
                 textcoords="offset points", fontsize=10.0, color="#2b6f6a", fontweight="bold",
                 ha="right", arrowprops=dict(arrowstyle="-", color="#2b6f6a", lw=1.0))
    ax2.set_ylim(722, 752)
    ax2.set_ylabel("코스닥", fontsize=10.5)
    ax2.grid(axis="y", color=GRID, lw=0.9)
    ax2.set_axisbelow(True)
    for spine in ("top", "right"):
        ax2.spines[spine].set_visible(False)
    ax2.set_title("코스닥 — 09:07 고점 746.43을 찍고 30분 내내 흘러내려 738선, 지수보다 먼저 힘이 빠졌다",
                  fontsize=12.4, color=NAVY, fontweight="bold", pad=10, loc="left")

    step = 3
    ticks = x2[::step]
    ax2.set_xticks(ticks)
    ax2.set_xticklabels([t.strftime("%H:%M") for t in ticks], fontsize=9, rotation=0)
    ax2.tick_params(axis="x", labelsize=8.5)
    fig.text(0.012, 0.005,
             "자료: 네이버금융 1분봉(한국거래소 집계, 2026-12-10 09:00~09:37). 장중 값은 잠정치입니다.",
             fontsize=9, color="#5c6672")
    fig.tight_layout()
    save(fig, f"{TAG}-index.png")


# ── 그림 2. 업종 등락률 ────────────────────────────────────────────────────
def chart_sectors():
    rows = [
        ("전자제품", 4.49, "12↑ 1↓"),
        ("반도체·반도체장비", 3.65, "158↑ 11↓"),
        ("전자장비·기기", 3.47, "87↑ 9↓"),
        ("전기제품", 3.47, "55↑ 5↓"),
        ("화학", 2.91, "85↑ 26↓"),
        ("소프트웨어", 2.90, "48↑ 21↓"),
        ("통신장비", 2.87, "38↑ 12↓"),
        ("IT서비스", 2.81, "83↑ 30↓"),
        ("핸드셋", 2.79, "44↑ 12↓"),
        ("자동차부품", 2.43, "114↑ 24↓"),
        ("담배", -0.78, "0↑ 1↓"),
        ("부동산", -0.89, "8↑ 17↓"),
        ("항공사", -0.90, "0↑ 6↓"),
        ("손해보험", -1.30, "3↑ 8↓"),
        ("은행", -1.65, "0↑ 11↓"),
    ]
    fig, ax = plt.subplots(figsize=(11.8, 8.4))
    fig.patch.set_facecolor("white")
    names = [f"{r[0]}   ({r[2]})" for r in rows][::-1]
    vals = [r[1] for r in rows][::-1]
    ys = list(range(len(rows)))
    ax.barh(names, vals, color=[bar_color(v) for v in vals], height=0.62)
    for y, v in zip(ys, vals):
        off = 0.12 if v >= 0 else -0.12
        ax.text(v + off, y, f"{v:+.2f}%", va="center",
                ha="left" if v >= 0 else "right", fontsize=10.5, color=INK, fontweight="bold")
    ax.axvline(0, color=INK, lw=1.1)
    ax.set_xlim(-2.6, 5.4)
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", labelsize=10.5)
    ax.tick_params(axis="x", labelsize=9.5)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, p: f"{x:.0f}%"))
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.set_title("업종 등락률 — 위쪽 5개가 전부 전자·반도체 계열, 아래쪽은 은행·보험·항공",
                 fontsize=13.6, color=NAVY, fontweight="bold", pad=12, loc="left")
    fig.text(0.012, 0.005,
             "자료: 네이버금융 업종 랭킹(한국거래소 집계, 2026-12-10 09:37). 괄호는 상승·하락 종목 수입니다.",
             fontsize=9, color="#5c6672")
    fig.tight_layout()
    save(fig, f"{TAG}-sectors.png")


# ── 그림 3. 주도주 등락률·거래대금 ────────────────────────────────────────
def chart_leaders():
    stocks = [
        ("자이언트스텝", 26.08, "48억"),
        ("한국피아이엠", 23.21, "781억"),
        ("버넥트", 20.80, "44억"),
        ("삼현", 17.96, "2,731억"),
        ("아톤", 15.38, "863억"),
        ("에스피지", 9.67, "1,433억"),
        ("LG이노텍", 8.13, "471억"),
        ("레인보우로보틱스", 7.37, "1,499억"),
        ("SK하이닉스", 4.39, "1조 6,387억"),
        ("삼성SDI", 4.21, "1,259억"),
        ("지니언스", 3.74, "870억"),
        ("삼성전자", 3.67, "1조 3,474억"),
        ("삼성전기", 3.27, "4,755억"),
        ("현대모비스", 3.05, "1,011억"),
        ("현대약품", 2.51, "527억"),
        ("이랜시스", -0.14, "243억"),
        ("이글루", -1.21, "52억"),
        ("에이엘로봇", -4.59, "290억"),
    ]
    fig, ax = plt.subplots(figsize=(12.2, 9.0))
    fig.patch.set_facecolor("white")
    names = [f"{s[0]}  ({s[2]})" for s in stocks][::-1]
    vals = [s[1] for s in stocks][::-1]
    ys = list(range(len(stocks)))
    colors = [bar_color(v) for v in vals]
    # 전일 급등 뒤 차익 실현 3종은 회색 계열로 구분
    for i, (nm, v, _) in enumerate(stocks[::-1]):
        if nm in ("이랜시스", "에이엘로봇", "이글루"):
            colors[i] = "#8895a7"
    ax.barh(names, vals, color=colors, height=0.64)
    for y, v in zip(ys, vals):
        off = 0.5 if v >= 0 else -0.5
        ax.text(v + off, y, f"{v:+.2f}%", va="center",
                ha="left" if v >= 0 else "right", fontsize=10.5, color=INK, fontweight="bold")
    ax.axvline(0, color=INK, lw=1.1)
    ax.set_xlim(-8, 31)
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", labelsize=11)
    ax.tick_params(axis="x", labelsize=9.5)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, p: f"{x:.0f}%"))
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.set_title("12월 10일 09:37 주도주 — 괄호는 거래대금(NXT 합산), 회색은 전일 급등주의 차익 실현",
                 fontsize=13.0, color=NAVY, fontweight="bold", pad=12, loc="left")
    fig.text(0.012, 0.005,
             "자료: 네이버금융 종목 상세(한국거래소·넥스트레이드 합산, 2026-12-10 09:37). 장중 잠정치입니다.",
             fontsize=9, color="#5c6672")
    fig.tight_layout()
    save(fig, f"{TAG}-leaders.png")


# ── 그림 4. 삼현 일봉 ─────────────────────────────────────────────────────
def chart_samhyun():
    rows = json.load(open(os.path.join(SRC, "day_samhyun.json")))
    data = []
    for r in rows:
        d = datetime.strptime(r["localDate"], "%Y%m%d").date()
        data.append({"date": d, "o": r["openPrice"], "h": r["highPrice"],
                     "l": r["lowPrice"], "c": r["closePrice"], "v": r["accumulatedTradingVolume"]})
    data = [r for r in data if r["date"] >= datetime(2026, 8, 3).date()]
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
    ax.plot(x, [v if v else float("nan") for v in ma20], color=MA20, lw=1.5, label="20일선")
    ax.plot(x, [v if v else float("nan") for v in ma60], color=MA60, lw=1.5, label="60일선")

    ax.axhline(74800, color=RES, ls=(0, (6, 3)), lw=1.3)
    ax.text(0.4, 74800 + 1200, "11/30 장중 고점 74,800원 — 오늘 넘어섰다", fontsize=9.6, color=RES,
            va="bottom")
    ax.axhline(66800, color="#8a6a3b", ls=(0, (2, 2)), lw=1.2)
    ax.text(0.4, 66800 - 1400, "전일 종가 66,800원 — 장중 저가 66,900원", fontsize=9.6, color="#8a6a3b", va="top")
    ax.axhline(82100, color="#b03a2e", ls=(0, (1, 2)), lw=1.2)
    ax.text(0.4, 82100 + 1300, "오늘 고가 82,100원 — 시가 69,300원", fontsize=9.6,
            color="#b03a2e", va="bottom", ha="left")
    ax.scatter([len(data) - 1], [closes[-1]], s=52, color=NAVY, zorder=6)
    ax.annotate("09:37 78,800원\n(+17.96%)",
                xy=(len(data) - 1, closes[-1]), xytext=(-14, 52), textcoords="offset points",
                ha="right", fontsize=10.4, color=NAVY, fontweight="bold",
                arrowprops=dict(arrowstyle="-", color=NAVY, lw=1.0))
    ax.set_ylim(25000, 93000)
    ax.set_ylabel("주가(원)", fontsize=10.5)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax.grid(axis="y", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.legend(loc="center left", fontsize=10, frameon=False)
    ax.set_title("삼현(437730) 일봉 2026-08-03~12-10 — 11월 말 74,800원을 넘어 8월 이후 최고가",
                 fontsize=13.0, color=NAVY, fontweight="bold", pad=14, loc="left")

    vol_colors = [UP if r["c"] >= r["o"] else DOWN for r in data]
    axv.bar(x, [r["v"] / 1000 for r in data], color=vol_colors, width=0.62)
    axv.set_ylabel("거래량(천주)", fontsize=9.5)
    axv.grid(axis="y", color=GRID, lw=0.8)
    axv.set_axisbelow(True)
    for spine in ("top", "right"):
        axv.spines[spine].set_visible(False)
    step = max(1, len(data) // 12)
    ticks = list(range(0, len(data), step))
    axv.set_xticks(ticks)
    axv.set_xticklabels([data[i]["date"].strftime("%m/%d") for i in ticks], fontsize=9)
    fig.text(0.012, 0.005,
             "자료: 네이버금융 일별 시세(종가 기준 이동평균 계산). 오른쪽 봉은 09:37 현재가로 그린 장중 값입니다.",
             fontsize=9, color="#5c6672")
    fig.tight_layout()
    save(fig, f"{TAG}-437730.png")


if __name__ == "__main__":
    setup_font()
    chart_index()
    chart_sectors()
    chart_leaders()
    chart_samhyun()
