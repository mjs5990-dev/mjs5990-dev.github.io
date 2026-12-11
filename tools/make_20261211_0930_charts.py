#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — 2026-12-11 09:30 장중 시황용 차트 생성기

1) 코스피·코스닥 09:00~09:37 분봉 (갭 하락 → 09:12 저점 → 되돌림)
2) 업종 등락률 상위 6·하위 6
3) 오늘 장을 거스른 주도주 등락률 + 거래대금
4) 삼성전자 일봉 (오늘 갭 하락을 부분 봉으로 표시)

  python3 tools/make_20261211_0930_charts.py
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
SRC = "/workspace/tmp/mk1211"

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
MA120 = "#8a6a3b"

TAG = "2026-12-11-intraday-0930"
PREV_KOSPI = 5351.09
PREV_KOSDAQ = 733.78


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


# ── 그림 1. 코스피·코스닥 09:00~09:37 ─────────────────────────────────────
def chart_index():
    kospi = load_min("min_kospi")
    kosdaq = load_min("min_kosdaq")
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13.0, 9.4), sharex=True,
                                   gridspec_kw={"height_ratios": [1.25, 1]})
    fig.patch.set_facecolor("white")

    x1 = [t for t, _ in kospi]
    y1 = [v for _, v in kospi]
    ax1.plot(x1, y1, color=NAVY, lw=2.1, zorder=4)

    t_side = datetime(2026, 12, 11, 9, 7)
    ax1.axvline(t_side, color="#b0372f", ls=(0, (4, 2)), lw=1.4, zorder=2)
    ax1.annotate("09:07 매도 사이드카\n(코스피200 선물 −5.22%)", xy=(t_side, 5160),
                 xytext=(9, 0), textcoords="offset points", fontsize=9.2,
                 color="#b0372f", va="top", ha="left", linespacing=1.35)

    ax1.axhline(5112, color=SUP, ls=(0, (5, 3)), lw=1.3, zorder=2)
    ax1.text(x1[-1], 5112 + 0.7, "20일선 5,112", fontsize=9.4, color=SUP, va="bottom", ha="right")

    lo_i = min(range(len(y1)), key=lambda i: y1[i])
    hi_i = max(range(len(y1)), key=lambda i: y1[i])
    ax1.scatter([x1[lo_i]], [y1[lo_i]], s=46, color=DOWN, zorder=7)
    ax1.annotate("09:12 저점 5,109.02 (−4.52%, 20일선 3p 아래)", xy=(x1[lo_i], y1[lo_i]),
                 xytext=(24, -58), textcoords="offset points", fontsize=9.6, color=DOWN,
                 ha="left", va="top", linespacing=1.38,
                 arrowprops=dict(arrowstyle="-", color=DOWN, lw=0.9))
    ax1.scatter([x1[hi_i]], [y1[hi_i]], s=42, color=RES, zorder=7)
    ax1.annotate("09:29 고점 5,152.92", xy=(x1[hi_i], y1[hi_i]),
                 xytext=(-30, 26), textcoords="offset points", fontsize=9.6, color=RES,
                 ha="right", va="bottom",
                 arrowprops=dict(arrowstyle="-", color=RES, lw=0.9))
    ax1.annotate("09:00 시가 5,139.76 (−3.95%)", xy=(x1[0], y1[0]), xytext=(10, 20),
                 textcoords="offset points", fontsize=9.5, color="#4a5460", ha="left", va="bottom")

    ax1.scatter([x1[-1]], [y1[-1]], s=58, color=UP, zorder=8)
    ax1.annotate("09:37 5,141.43\n(−3.92%)", xy=(x1[-1], y1[-1]), xytext=(-10, 30),
                 textcoords="offset points", fontsize=10.4, color=UP, fontweight="bold",
                 ha="right", va="bottom",
                 arrowprops=dict(arrowstyle="-", color=UP, lw=1.0))
    ax1.set_ylim(5098, 5162)
    ax1.set_ylabel("코스피", fontsize=10.5, labelpad=8)
    ax1.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax1.grid(axis="y", color=GRID, lw=0.9)
    ax1.set_axisbelow(True)
    for spine in ("top", "right"):
        ax1.spines[spine].set_visible(False)
    ax1.set_title("코스피 — 3.95% 갭으로 5,139.76 출발, 09:12 5,109.02까지 밀린 뒤 17분 만에 43.90포인트 회복",
                  fontsize=12.8, color=NAVY, fontweight="bold", pad=12, loc="left")

    x2 = [t for t, _ in kosdaq]
    y2 = [v for _, v in kosdaq]
    ax2.plot(x2, y2, color="#2b6f6a", lw=2.1, zorder=4)
    ax2.axvline(t_side, color="#b0372f", ls=(0, (4, 2)), lw=1.3, zorder=2)
    lo2 = min(range(len(y2)), key=lambda i: y2[i])
    ax2.scatter([x2[lo2]], [y2[lo2]], s=42, color=DOWN, zorder=7)
    ax2.annotate("09:10 저점 702.59 (−4.25%)", xy=(x2[lo2], y2[lo2]), xytext=(30, -26),
                 textcoords="offset points", fontsize=9.6, color=DOWN, ha="left", va="top",
                 arrowprops=dict(arrowstyle="-", color=DOWN, lw=0.9))
    ax2.scatter([x2[-1]], [y2[-1]], s=52, color="#2b6f6a", zorder=8)
    ax2.annotate("09:37 713.19 (−2.81%)", xy=(x2[-1], y2[-1]), xytext=(-10, 26),
                 textcoords="offset points", fontsize=10.2, color="#2b6f6a", fontweight="bold",
                 ha="right", va="bottom",
                 arrowprops=dict(arrowstyle="-", color="#2b6f6a", lw=1.0))
    ax2.annotate("09:00 시가 709.22 (−3.35%)", xy=(x2[0], y2[0]), xytext=(6, 20),
                 textcoords="offset points", fontsize=9.5, color="#4a5460", ha="left", va="bottom")
    ax2.set_ylim(699.0, 717.0)
    ax2.set_ylabel("코스닥", fontsize=10.5, labelpad=8)
    ax2.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.2f}"))
    ax2.grid(axis="y", color=GRID, lw=0.9)
    ax2.set_axisbelow(True)
    for spine in ("top", "right"):
        ax2.spines[spine].set_visible(False)
    ax2.set_title("코스닥 — 시가 709.22로 열려 09:10 702.59까지 밀렸다가 713선까지 낙폭 축소",
                  fontsize=12.2, color=NAVY, fontweight="bold", pad=10, loc="left")

    ticks = x2[::5]
    ax2.set_xticks(ticks)
    ax2.set_xticklabels([t.strftime("%H:%M") for t in ticks], fontsize=9.0)
    ax2.set_xlim(x2[0], x2[-1])
    fig.tight_layout()
    fig.text(0.012, -0.012,
             "자료: 네이버금융 1분봉(한국거래소 집계, 2026-12-11 09:00~09:37). 전일 종가 코스피 5,351.09·코스닥 733.78은 화면 위쪽 밖. 장중 값은 잠정치입니다.",
             fontsize=8.8, color="#5c6672")
    save(fig, f"{TAG}-index.png")


# ── 그림 2. 업종 등락률 ───────────────────────────────────────────────────
def chart_sectors():
    top = [
        ("소프트웨어", 8.60, 10, 58),
        ("가정용품", 1.62, 4, 5),
        ("부동산", 0.39, 10, 15),
        ("방송·엔터", 0.28, 16, 31),
        ("창업투자", 0.20, 18, 38),
        ("담배", 0.18, 1, 0),
    ]
    bottom = [
        ("전자장비·기기", -6.40, 16, 81),
        ("반도체·장비", -5.63, 7, 163),
        ("전자제품", -5.30, 4, 10),
        ("전기장비", -4.68, 0, 30),
        ("생물공학", -4.21, 6, 48),
        ("항공사", -3.43, 2, 7),
    ]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 6.0),
                                   gridspec_kw={"width_ratios": [1, 1]})
    fig.patch.set_facecolor("white")

    def draw(ax, data, title, positive):
        names = [d[0] for d in data][::-1]
        vals = [d[1] for d in data][::-1]
        y = list(range(len(vals)))
        ax.barh(y, vals, color=[UP if v > 0 else DOWN for v in vals], height=0.58, zorder=3)
        ax.set_yticks(y)
        ax.set_yticklabels(names, fontsize=11.2, color=INK)
        ax.axvline(0, color="#9aa3ad", lw=1.0, zorder=4)
        for yi, v, (_, _, r, f) in zip(y, vals, data[::-1]):
            if positive:
                ax.text(v + 0.25, yi, "%+.2f%%" % v, va="center", ha="left", fontsize=10.8,
                        color=UP, zorder=5, fontweight="bold")
                ax.text(-0.5, yi, "%d↑ / %d↓" % (r, f), va="center", ha="right",
                        fontsize=9.6, color="#7a838d", zorder=5)
            else:
                ax.text(v - 0.25, yi, "%+.2f%%" % v, va="center", ha="right", fontsize=10.8,
                        color=DOWN, zorder=5, fontweight="bold")
                ax.text(0.5, yi, "%d↑ / %d↓" % (r, f), va="center", ha="left",
                        fontsize=9.6, color="#7a838d", zorder=5)
        ax.set_xlim(-9.8, 9.8)
        ax.set_xticks([-8, -5, -2, 0, 2, 5, 8])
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

    draw(ax1, top, "오른 업종 — 소프트웨어 하나뿐", True)
    draw(ax2, bottom, "내린 업종 — 반도체·장비가 아래", False)

    fig.suptitle("업종 등락률 — 79개 업종 가운데 플러스는 8개, 코스피·코스닥 지수는 −3.8%·−2.7%",
                 fontsize=13.6, color=NAVY, fontweight="bold", x=0.012, ha="left", y=1.02)
    fig.tight_layout()
    fig.text(0.012, -0.035,
             "자료: 네이버금융 업종 랭킹(한국거래소 집계, 2026-12-11 09:36). 소프트웨어 업종은 상장 첫날 엔키화이트햇(+190%)이 포함된 값이고, 77종목 가운데 오른 종목은 10개입니다.",
             fontsize=8.9, color="#5c6672")
    save(fig, f"{TAG}-sectors.png")


# ── 그림 3. 오늘 장을 거스른 주도주 ───────────────────────────────────────
def chart_leaders():
    data = [
        ("엔키화이트햇", 190.61, 3448, "상장 첫날·공모가 대비"),
        ("화신정공", 25.82, 353, "보스턴다이내믹스 부품 기대"),
        ("휴네시온", 21.15, 37, "보안·인증 후발"),
        ("서연이화", 18.35, 49, "로봇 공급망 후보군"),
        ("한국정보통신", 10.58, 591, "인증·보안 순환"),
        ("알멕", 7.91, 53, "로봇·자동차 부품"),
        ("뉴로메카", 6.96, 153, "협동로봇"),
        ("한국전자인증", 3.50, 290, "인증주"),
        ("한라캐스트", 3.31, 590, "로봇 금속 부품"),
        ("에스피지", 2.66, 293, "감속기"),
        ("로보티즈", 2.30, 253, "로봇 손 모듈"),
        ("안랩", 0.23, 452, "보안 대형주"),
    ]
    fig, ax = plt.subplots(figsize=(12.2, 7.0))
    fig.patch.set_facecolor("white")
    names = [d[0] for d in data][::-1]
    vals = [d[1] for d in data][::-1]
    vols = [d[2] for d in data][::-1]
    notes = [d[3] for d in data][::-1]
    y = list(range(len(vals)))

    ax.barh(y, vals, color=[UP if v > 0 else DOWN for v in vals], height=0.58, zorder=3)
    ax.set_yticks(y)
    ax.set_yticklabels(names, fontsize=11.2, color=INK)
    ax.axvline(0, color="#9aa3ad", lw=1.0, zorder=4)
    for yi, v, vol, note in zip(y, vals, vols, notes):
        ax.text(v + 4.0, yi, "%+.2f%%" % v, va="center", ha="left", fontsize=10.6,
                color=UP, fontweight="bold", zorder=5)
        ax.text(v + 34.0, yi, "거래대금 %s억 · %s" % (format(vol, ","), note), va="center",
                ha="left", fontsize=9.0, color="#5c6672", zorder=5)

    ax.set_xlim(0, 330)
    ax.set_xticks([0, 50, 100, 150, 200])
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: "%d%%" % v))
    ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(axis="x", colors="#6b7280", labelsize=9.6, length=0)
    ax.tick_params(axis="y", length=0)
    ax.set_title("지수가 −3.8% 빠진 30분에 오른 종목 — 로봇 부품과 보안 신규 상장주로 돈이 몰렸다",
                 fontsize=13.2, color=NAVY, fontweight="bold", loc="left", pad=12)
    fig.text(0.012, -0.02,
             "자료: 네이버금융 종목 목록(한국거래소 집계, 2026-12-11 09:37). 등락률은 전일 종가 대비, 엔키화이트햇은 공모가(16,500원) 대비입니다. 거래대금 단위 억원.",
             fontsize=8.9, color="#5c6672")
    fig.tight_layout()
    save(fig, f"{TAG}-leaders.png")


# ── 그림 4. 삼성전자 일봉 ─────────────────────────────────────────────────
def chart_samsung():
    full = json.load(open(os.path.join(SRC, "day_005930.json")))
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

    ma_all = {k: ma(k) for k in (20, 60, 120)}
    first = next(i for i, r in enumerate(full) if r["localDate"] >= "20260803")
    rows = full[first:]
    ma20 = ma_all[20][first:]
    ma60 = ma_all[60][first:]
    ma120 = ma_all[120][first:]
    today = {"openPrice": 182000, "highPrice": 182000, "lowPrice": 177000, "closePrice": 178000,
             "accumulatedTradingVolume": 3200000}
    rows = rows + [dict(today, localDate="20261211")]
    n = len(rows)
    x = list(range(n))

    fig = plt.figure(figsize=(11.6, 7.2))
    gs = fig.add_gridspec(2, 1, height_ratios=[3.4, 1], hspace=0.06,
                          left=0.093, right=0.80, top=0.845, bottom=0.083)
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

    for series, color in ((ma20, MA20), (ma60, MA60), (ma120, MA120)):
        ys = [series[i] for i in range(n - 1)] + [None]
        pts = [(i, v) for i, v in zip(x, ys) if v is not None]
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color=color, lw=1.8, zorder=4)

    x_end = n + 3.2
    ax.set_xlim(-1, x_end)
    ax.set_ylim(158000, 296000)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.grid(axis="y", color=GRID, lw=0.8, zorder=0)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors="#6b7280", labelsize=10.4, length=0)
    plt.setp(ax.get_xticklabels(), visible=False)

    ax.axhline(186700, color="#8a6a3b", ls=(0, (5, 3)), lw=1.2, zorder=2)
    ax.text(x_end, 186700 + 3400, "12/10 종가 186,700", fontsize=9.6, color="#8a6a3b",
            va="bottom", ha="left",
            bbox=dict(boxstyle="round,pad=0.22", fc="white", ec="none", alpha=0.9))
    ax.axhline(166000, color=SUP, ls=(0, (5, 3)), lw=1.2, zorder=2)
    ax.text(x_end, 166000, "11/25 저점 166,000", fontsize=9.6, color=SUP, va="center", ha="left")

    ax.annotate("12/11 09:00 시가 182,000\n09:37 현재 178,000 (−4.76%)\n20일선 188,005 아래로 갭 하락",
                xy=(n - 1, 181000), xytext=(n - 44, 214000),
                textcoords="data", fontsize=9.9, color=DOWN, ha="left", va="center",
                linespacing=1.5, zorder=8,
                bbox=dict(boxstyle="round,pad=0.32", fc="white", ec=DOWN, lw=0.8, alpha=0.96),
                arrowprops=dict(arrowstyle="-", color=DOWN, lw=0.9))

    axv.yaxis.set_major_formatter(FuncFormatter(lambda v, _: "{:,.0f}".format(v / 1e4)))
    axv.grid(axis="y", color=GRID, lw=0.8, zorder=0)
    axv.set_axisbelow(True)
    for side in ("top", "right", "left"):
        axv.spines[side].set_visible(False)
    axv.spines["bottom"].set_color(GRID)
    axv.tick_params(colors="#6b7280", labelsize=10.4, length=0)
    axv.set_ylim(0, max(r["accumulatedTradingVolume"] for r in rows) * 1.18)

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

    fig.text(0.093, 0.952, "삼성전자 (005930) · 코스피", fontsize=17.4, color=NAVY)
    fig.text(0.093, 0.905,
             "일봉 2026.08.03~12.10 + 12/11 09:37 현재 · 오늘 시가 182,000원은 20일선(188,005원)을 6,005원 아래에서 출발",
             fontsize=10.8, color="#6b7280")
    handles = [
        Line2D([0], [0], color=MA20, lw=1.6, label="20일선"),
        Line2D([0], [0], color=MA60, lw=1.6, label="60일선"),
        Line2D([0], [0], color=MA120, lw=1.6, label="120일선"),
        Line2D([0], [0], color=UP, lw=5, label="상승"),
        Line2D([0], [0], color=DOWN, lw=5, label="하락"),
    ]
    fig.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.089, 0.855), ncol=5,
               frameon=False, fontsize=10.4, handlelength=1.8, columnspacing=1.3)
    fig.text(0.012, 0.004,
             "자료: 네이버금융 일별 시세(2026-08-03~12-10)와 12/11 09:37 장중 시세. 8월 중순 고점 288,000원, 11/25 저점 166,000원. 거래량 단위 만주.",
             fontsize=8.7, color="#5c6672")
    save(fig, f"{TAG}-005930.png")


def main():
    setup_font()
    chart_index()
    chart_sectors()
    chart_leaders()
    chart_samsung()


if __name__ == "__main__":
    main()
