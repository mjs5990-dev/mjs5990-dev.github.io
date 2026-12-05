#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — '과대낙폭 분석' 코너용 차트 생성기

1) 종목별 일봉 캔들 + 거래량 + 이동평균(20/60/120) + 지지·저항 가격대
2) 12월 4일 낙폭 상위 종목의 '장중 고가 대비 종가' 반납률 비교 막대 그래프

  python3 tools/make_oversold_charts.py              # data/*.json 이 없으면 받아서 그림
  python3 tools/make_oversold_charts.py --refetch    # 항상 새로 받아서 그림

지지·저항 가격대는 본문 표에 적은 값과 같은 값이다(아래 STOCKS).
"""

import argparse
import json
import os
import time
import urllib.request
from datetime import datetime, timezone

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
OUT_DIR = os.path.join(ROOT, "assets", "charts")

FONT_CANDIDATES = [
    "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
]

START = "2026-09-01"
DATE_TAG = "2026-12-05-oversold"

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

STOCKS = [
    {
        "code": "005930",
        "ticker": "005930.KS",
        "name": "삼성전자",
        "market": "코스피",
        "res": [
            (201000, 210500, "201,000~210,500", "12/3 종가·12/4 고가", 10),
        ],
        "sup": [
            (188400, 188400, "188,400", "12/4 저가", 14),
            (170700, 179100, "170,700~179,100", "11월 저점~11/27 종가", -14),
        ],
    },
    {
        "code": "000660",
        "ticker": "000660.KS",
        "name": "SK하이닉스",
        "market": "코스피",
        "res": [
            (1337000, 1431000, "1,337,000~1,431,000", "12/3 종가·12/4 고가", 10),
        ],
        "sup": [
            (1245000, 1245000, "1,245,000", "12/4 저가", 12),
            (1178000, 1178000, "1,178,000", "20일선(12/4)", -14),
            (1030000, 1030000, "1,030,000", "11월 저점", -22),
        ],
    },
    {
        "code": "267260",
        "ticker": "267260.KS",
        "name": "HD현대일렉트릭",
        "market": "코스피",
        "res": [
            (592000, 615000, "592,000~615,000", "12/3 종가·12/4 고가", 16),
        ],
        "sup": [
            (526000, 526000, "526,000", "12/4 저가", 14),
            (453000, 493000, "453,000~493,000", "12/3 상승 갭 구간", -20),
        ],
    },
]

# 12월 4일 장중 고가 대비 종가 반납률(%), 등락률(%) — 코스콤 종가·Yahoo 일봉 기준
DROP_BARS = [
    ("프롬바이오", 1734, -18.78, -16.2, "코스닥"),
    ("레인보우로보틱스", 512000, -14.09, -13.4, "코스닥"),
    ("대한전선", 20950, -11.79, -13.1, "코스피"),
    ("HD현대일렉트릭", 528000, -10.81, -14.1, "코스피"),
    ("효성중공업", 2167000, -9.86, -13.2, "코스피"),
    ("주성엔지니어링", 154600, -9.80, -13.0, "코스닥"),
    ("두산에너빌리티", 49500, -9.51, -11.4, "코스피"),
    ("삼성전기", 965000, -8.96, -12.6, "코스피"),
    ("SK하이닉스", 1253000, -6.28, -12.4, "코스피"),
    ("삼성전자", 188800, -6.07, -10.3, "코스피"),
]


def fetch(ticker):
    url = (
        "https://query1.finance.yahoo.com/v8/finance/chart/%s"
        "?range=1y&interval=1d" % ticker
    )
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(os.path.join(DATA_DIR, ticker + ".json"), "w") as f:
        json.dump(payload, f)


def load(ticker, refetch=False):
    path = os.path.join(DATA_DIR, ticker + ".json")
    if refetch or not os.path.exists(path):
        fetch(ticker)
    with open(path) as f:
        payload = json.load(f)
    result = payload["chart"]["result"][0]
    q = result["indicators"]["quote"][0]
    rows = []
    for ts, o, h, l, c, v in zip(
        result["timestamp"], q["open"], q["high"], q["low"], q["close"], q["volume"]
    ):
        if None in (o, h, l, c):
            continue
        rows.append(
            {
                "date": datetime.fromtimestamp(ts, tz=timezone.utc).date(),
                "o": float(o),
                "h": float(h),
                "l": float(l),
                "c": float(c),
                "v": float(v or 0),
            }
        )
    return rows


def moving_average(closes, n):
    out = []
    run = 0.0
    for i, c in enumerate(closes):
        run += c
        if i >= n:
            run -= closes[i - n]
        out.append(run / n if i + 1 >= n else None)
    return out


def setup_font():
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            fm.fontManager.addfont(path)
            name = fm.FontProperties(fname=path).get_name()
            plt.rcParams["font.family"] = name
            break
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["font.size"] = 10


def draw(stock):
    rows = load(stock["ticker"])
    closes = [r["c"] for r in rows]
    ma = {n: moving_average(closes, n) for n in (20, 60, 120)}

    idx = [i for i, r in enumerate(rows) if r["date"].isoformat() >= START]
    first = idx[0]
    show = rows[first:]
    n = len(show)
    x = list(range(n))

    fig = plt.figure(figsize=(10.0, 6.8), dpi=130)
    gs = fig.add_gridspec(
        2, 1, height_ratios=[3.3, 1], hspace=0.07,
        left=0.098, right=0.788, top=0.842, bottom=0.088,
    )
    ax = fig.add_subplot(gs[0])
    axv = fig.add_subplot(gs[1], sharex=ax)

    span = max(r["h"] for r in show) - min(r["l"] for r in show)
    for i, r in zip(x, show):
        color = UP if r["c"] >= r["o"] else DOWN
        ax.vlines(i, r["l"], r["h"], color=color, linewidth=1.05, zorder=3)
        bottom = min(r["o"], r["c"])
        height = max(abs(r["c"] - r["o"]), span * 0.0012)
        ax.bar(i, height, bottom=bottom, width=0.62, color=color,
               edgecolor=color, linewidth=0.5, zorder=3)
        axv.bar(i, r["v"], width=0.62, color=color, alpha=0.72,
                edgecolor="none", zorder=3)

    for days, color in ((20, MA20), (60, MA60), (120, MA120)):
        series = ma[days]
        ys = [series[first + i] for i in x]
        pts = [(i, y) for i, y in zip(x, ys) if y is not None]
        ax.plot([p[0] for p in pts], [p[1] for p in pts],
                color=color, linewidth=1.7, zorder=4, solid_capstyle="round")

    x_end = n + 0.3

    def draw_zone(lo, hi, kind, label, note, dy=0):
        color = RES if kind == "저항" else SUP
        if hi > lo:
            ax.fill_between([-1.0, x_end], lo, hi, color=color,
                            alpha=0.075, linewidth=0, zorder=1)
        for price in ({lo, hi} if hi > lo else {lo}):
            ax.plot([-1.0, x_end], [price, price], color=color,
                    linewidth=1.45, linestyle=(0, (5, 3)), zorder=2)
        mid = (lo + hi) / 2.0
        ax.annotate(
            "%s %s\n%s" % (kind, label, note),
            xy=(1.0, mid), xycoords=("axes fraction", "data"),
            xytext=(7, dy), textcoords="offset points",
            va="center", ha="left", fontsize=11.4, color=color, zorder=6,
            linespacing=1.42, annotation_clip=False,
            bbox=dict(boxstyle="round,pad=0.30", fc="white", ec=color,
                      lw=0.8, alpha=0.97),
        )

    for zone in stock["res"]:
        draw_zone(zone[0], zone[1], "저항", zone[2], zone[3],
                  dy=zone[4] if len(zone) > 4 else 0)
    for zone in stock["sup"]:
        draw_zone(zone[0], zone[1], "지지", zone[2], zone[3],
                  dy=zone[4] if len(zone) > 4 else 0)

    hi = max([r["h"] for r in show] + [z[1] for z in stock["res"]])
    lo = min([r["l"] for r in show] + [z[0] for z in stock["sup"]])
    pad_top = (hi - lo) * 0.10
    ax.set_ylim(lo - (hi - lo) * 0.05, hi + pad_top)
    ax.set_xlim(-1.0, x_end)

    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: "{:,.0f}".format(v)))
    ax.set_ylabel("주가", color="#6b7280", fontsize=11)
    ax.yaxis.set_label_coords(-0.105, 0.5)
    ax.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors="#6b7280", labelsize=11.2, length=0)
    plt.setp(ax.get_xticklabels(), visible=False)

    axv.set_ylabel("거래량", color="#6b7280", fontsize=11)
    axv.yaxis.set_label_coords(-0.105, 0.5)
    axv.yaxis.set_major_formatter(FuncFormatter(lambda v, _: "{:,.0f}".format(v / 1e4)))
    axv.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    for side in ("top", "right", "left"):
        axv.spines[side].set_visible(False)
    axv.spines["bottom"].set_color(GRID)
    axv.tick_params(colors="#6b7280", labelsize=11.2, length=0)
    axv.set_ylim(0, max(r["v"] for r in show) * 1.18)

    ticks, labels = [], []
    seen = set()
    for i, r in enumerate(show):
        key = (r["date"].year, r["date"].month)
        if key not in seen:
            seen.add(key)
            if r["date"].day <= 5:
                ticks.append(i)
                labels.append("%d월" % r["date"].month)
    if ticks and ticks[0] != 0:
        ticks.insert(0, 0)
        labels.insert(0, "%d/%d" % (show[0]["date"].month, show[0]["date"].day))
    axv.set_xticks(ticks)
    axv.set_xticklabels(labels, color="#6b7280", fontsize=11.4)
    for t in ticks:
        axv.axvline(t, color="#efebe3", linewidth=0.8, zorder=0)

    last = show[-1]
    prev = rows[first + n - 2]
    chg = (last["c"] / prev["c"] - 1) * 100
    fig.text(
        0.098, 0.952, "%s (%s) · %s" % (stock["name"], stock["code"], stock["market"]),
        fontsize=18.4, color=NAVY,
    )
    fig.text(
        0.098, 0.908,
        "일봉 %s~%s · %d거래일 · %s 종가 %s원 (%+.2f%%) · 거래량 %s만주"
        % (
            show[0]["date"].strftime("%Y.%m.%d"),
            last["date"].strftime("%m.%d"),
            n,
            last["date"].strftime("%m/%d"),
            "{:,.0f}".format(last["c"]),
            chg,
            "{:,.0f}".format(last["v"] / 1e4),
        ),
        fontsize=11.8, color="#6b7280",
    )

    handles = [
        Line2D([0], [0], color=MA20, lw=1.5, label="20일선"),
        Line2D([0], [0], color=MA60, lw=1.5, label="60일선"),
        Line2D([0], [0], color=MA120, lw=1.5, label="120일선"),
        Line2D([0], [0], color=RES, lw=1.3, ls=(0, (5, 3)), label="저항 가격대"),
        Line2D([0], [0], color=SUP, lw=1.3, ls=(0, (5, 3)), label="지지 가격대"),
        Line2D([0], [0], color=UP, lw=5, label="상승"),
        Line2D([0], [0], color=DOWN, lw=5, label="하락"),
    ]
    fig.legend(
        handles=handles, loc="lower left", bbox_to_anchor=(0.094, 0.856),
        ncol=7, frameon=False, fontsize=11.4, handlelength=2.0,
        columnspacing=1.4, handletextpad=0.6,
    )

    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, "%s-%s.png" % (DATE_TAG, stock["code"]))
    fig.savefig(out, facecolor="white", dpi=130)
    plt.close(fig)
    print("saved", os.path.relpath(out, ROOT))


def draw_drop_bars():
    """12월 4일 종목별 등락률과 장중 고가 대비 종가 반납률을 나란히 비교."""
    names = [b[0] for b in DROP_BARS][::-1]
    chg = [b[2] for b in DROP_BARS][::-1]
    give = [b[3] for b in DROP_BARS][::-1]
    y = list(range(len(names)))

    fig, ax = plt.subplots(figsize=(10.0, 6.4), dpi=130)
    fig.subplots_adjust(left=0.235, right=0.955, top=0.795, bottom=0.10)
    h = 0.38
    ax.barh([i + h / 2 for i in y], chg, height=h, color=DOWN,
            label="종가 등락률(전일 대비)", zorder=3)
    ax.barh([i - h / 2 for i in y], give, height=h, color="#7fa9cd",
            label="장중 고가 대비 종가", zorder=3)

    for i, (c, g) in enumerate(zip(chg, give)):
        ax.text(c - 0.25, i + h / 2, "%.2f%%" % c, va="center", ha="right",
                fontsize=10.6, color=DOWN)
        ax.text(g - 0.25, i - h / 2, "%.1f%%" % g, va="center", ha="right",
                fontsize=10.6, color="#3f6d96")

    ax.set_yticks(y)
    ax.set_yticklabels(names, fontsize=11.6, color=INK)
    ax.set_xlim(min(give) - 4.5, 1.2)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: "%.0f%%" % v))
    ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors="#6b7280", labelsize=11, length=0)
    ax.axvline(0, color="#b9b2a4", linewidth=0.9, zorder=4)

    handles = [
        Line2D([0], [0], color=DOWN, lw=6, label="종가 등락률(전일 종가 대비)"),
        Line2D([0], [0], color="#7fa9cd", lw=6, label="장중 고가 대비 종가"),
    ]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.055, 0.868),
               ncol=2, frameon=False, fontsize=11.4, handlelength=1.8,
               columnspacing=1.6, handletextpad=0.6)

    fig.text(0.055, 0.945, "12월 4일 낙폭 상위 10종목 — 얼마나 빠졌고, 얼마나 반납했나",
             fontsize=17.2, color=NAVY)
    fig.text(0.055, 0.905,
             "종가 등락률은 전일 종가 대비, 고가 대비는 당일 장중 최고가에서 종가까지 밀린 비율. "
             "코스콤 종가·Yahoo 일봉 기준.",
             fontsize=11.2, color="#6b7280")

    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, "%s-dropbars.png" % DATE_TAG)
    fig.savefig(out, facecolor="white", dpi=130)
    plt.close(fig)
    print("saved", os.path.relpath(out, ROOT))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--refetch", action="store_true")
    args = ap.parse_args()
    setup_font()
    if args.refetch:
        for s in STOCKS:
            fetch(s["ticker"])
            time.sleep(0.5)
    for s in STOCKS:
        draw(s)
    draw_drop_bars()


if __name__ == "__main__":
    main()
