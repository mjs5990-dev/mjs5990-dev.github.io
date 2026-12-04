#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — 주말(미국장 중심) 장전 리포트용 차트 생성기

Yahoo Finance 공개 일봉(chart API)을 받아 캔들 + 거래량 + 이동평균 + 지지·저항
가격대를 그린 PNG를 assets/charts/ 에 저장한다.

  python3 tools/make_us_premarket_charts.py            # data/*.json 이 없으면 받아서 그림
  python3 tools/make_us_premarket_charts.py --refetch   # 항상 새로 받아서 그림

차트에 쓰는 지지·저항 가격대는 본문 표에 적은 값과 같은 값이다(아래 STOCKS).
이동평균선은 받은 일봉 종가로 직접 계산한다(20/60/120일, 앞 구간 데이터 포함).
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

START = "2026-09-01"           # 차트 표시 구간 시작일
DATE_TAG = "2026-12-05-pre"    # 파일명 접두어(글 발행일)

# 색
INK = "#16202c"
NAVY = "#0e2a47"
GRID = "#e6e2d9"
UP = "#c02b26"
DOWN = "#1a5fa8"
RES = "#d9741a"       # 저항 점선(주황)
SUP = "#1f8a4c"       # 지지 점선(초록)
MA20 = "#8e44ad"
MA60 = "#1f5f8b"
MA120 = "#8a6a3b"

STOCKS = [
    {
        "code": "NVDA",
        "ticker": "NVDA",
        "name": "엔비디아",
        "market": "나스닥",
        "res": [
            (171.50, 171.50, "171.5", "11/23 반등 고가", 0),
            (156.67, 159.98, "156.7~160.0", "12/1 종가·고가", 1),
            (146.10, 152.33, "146.1~152.3", "12/3 저가·고가", 2),
        ],
        "sup": [
            (136.51, 136.51, "136.5", "12/4 저가", 0),
            (124.50, 125.53, "124.5~125.5", "11/20 저가·종가(3개월 최저)", 1),
        ],
    },
    {
        "code": "ORCL",
        "ticker": "ORCL",
        "name": "오라클",
        "market": "뉴욕증권거래소",
        "res": [
            (113.04, 113.89, "113.0~113.9", "20일선·11/18 종가", 0),
            (107.13, 110.44, "107.1~110.4", "11/30~12/3 종가대", 1),
            (102.50, 104.28, "102.5~104.3", "12/4 고가·12/2 저가", 2),
        ],
        "sup": [
            (99.34, 100.25, "99.3~100.3", "11/25·11/20 저가", 0),
            (96.66, 96.66, "96.7", "12/4 저가(1년 최저)", 1),
        ],
    },
    {
        "code": "S",
        "ticker": "S",
        "name": "센티넬원",
        "market": "뉴욕증권거래소",
        "res": [
            (32.30, 32.30, "32.3", "12/4 고가(52주 최고)", 0),
        ],
        "sup": [
            (28.65, 29.21, "28.7~29.2", "12/4 시가·저가(갭 하단)", 0),
            (26.45, 26.60, "26.5~26.6", "12/3 고가·종가", 1),
            (23.98, 24.21, "24.0", "20일선 부근", 2),
        ],
    },
]


# ---------------------------------------------------------------------------
# 데이터
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# 그리기
# ---------------------------------------------------------------------------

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
        left=0.098, right=0.760, top=0.842, bottom=0.088,
    )
    ax = fig.add_subplot(gs[0])
    axv = fig.add_subplot(gs[1], sharex=ax)

    # ---- 캔들 ----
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

    # ---- 이동평균 ----
    for days, color in ((20, MA20), (60, MA60), (120, MA120)):
        series = ma[days]
        ys = [series[first + i] for i in x]
        pts = [(i, y) for i, y in zip(x, ys) if y is not None]
        ax.plot([p[0] for p in pts], [p[1] for p in pts],
                color=color, linewidth=1.7, zorder=4, solid_capstyle="round")

    # ---- 지지·저항 ----
    x_end = n + 0.3

    def draw_zone(lo, hi, kind, label, note, slot):
        color = RES if kind == "저항" else SUP
        if hi > lo:
            ax.fill_between([-1.0, x_end], lo, hi, color=color,
                            alpha=0.075, linewidth=0, zorder=1)
        for price in ({lo, hi} if hi > lo else {lo}):
            ax.plot([-1.0, x_end], [price, price], color=color,
                    linewidth=1.45, linestyle=(0, (5, 3)), zorder=2)
        zones.append((zone_mid(lo, hi), color, kind, label, note, slot))

    zones = []
    zone_mid = lambda lo, hi: (lo + hi) / 2.0

    for zone in stock["res"]:
        draw_zone(zone[0], zone[1], "저항", zone[2], zone[3], zone[4])
    for zone in stock["sup"]:
        draw_zone(zone[0], zone[1], "지지", zone[2], zone[3], zone[4])

    # ---- 축 범위 ----
    hi = max([r["h"] for r in show] + [z[1] for z in stock["res"]])
    lo = min([r["l"] for r in show] + [z[0] for z in stock["sup"]])
    pad_top = (hi - lo) * 0.10
    y0, y1 = lo - (hi - lo) * 0.05, hi + pad_top
    ax.set_ylim(y0, y1)
    ax.set_xlim(-1.0, x_end)

    # ---- 지지·저항 라벨: 가격 높낮이와 무관하게 오른쪽 여백에 일정 간격으로 ----
    SLOT_RES = [0.94, 0.80, 0.66, 0.52]
    SLOT_SUP = [0.40, 0.26, 0.12, -0.02]
    for mid, color, kind, label, note, slot in zones:
        slots = SLOT_RES if kind == "저항" else SLOT_SUP
        y_frac = slots[min(slot, len(slots) - 1)]
        mid_frac = (mid - y0) / (y1 - y0)
        ax.plot([1.015, 1.075], [mid_frac, y_frac],
                transform=ax.transAxes, color=color, linewidth=0.7,
                linestyle=(0, (2, 2)), zorder=5, clip_on=False)
        ax.annotate(
            "%s %s\n%s" % (kind, label, note),
            xy=(1.075, y_frac), xycoords="axes fraction",
            va="center", ha="left", fontsize=10.4, color=color, zorder=6,
            linespacing=1.36, annotation_clip=False,
            bbox=dict(boxstyle="round,pad=0.28", fc="white", ec=color,
                      lw=0.8, alpha=0.97),
        )

    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: "{:,.0f}".format(v)))
    ax.set_ylabel("주가($)", color="#6b7280", fontsize=11)
    ax.yaxis.set_label_coords(-0.105, 0.5)
    ax.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors="#6b7280", labelsize=11.2, length=0)
    plt.setp(ax.get_xticklabels(), visible=False)

    # ---- 거래량 축 ----
    axv.set_ylabel("거래량", color="#6b7280", fontsize=11)
    axv.yaxis.set_label_coords(-0.105, 0.5)
    axv.yaxis.set_major_formatter(FuncFormatter(lambda v, _: "{:,.0f}".format(v / 1e4)))
    axv.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    for side in ("top", "right", "left"):
        axv.spines[side].set_visible(False)
    axv.spines["bottom"].set_color(GRID)
    axv.tick_params(colors="#6b7280", labelsize=11.2, length=0)
    axv.set_ylim(0, max(r["v"] for r in show) * 1.18)

    # ---- x축: 월 경계 ----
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

    # ---- 제목 ----
    last = show[-1]
    prev = rows[first + n - 2]
    chg = (last["c"] / prev["c"] - 1) * 100
    fig.text(
        0.098, 0.952, "%s (%s)" % (stock["name"], stock["code"]),
        fontsize=18.4, color=NAVY,
    )
    fig.text(
        0.098, 0.908,
        "일봉 %s~%s · %d거래일 · %s 종가 $%s (%+.2f%%) · 거래량 %s만주"
        % (
            show[0]["date"].strftime("%Y.%m.%d"),
            last["date"].strftime("%m.%d"),
            n,
            last["date"].strftime("%m/%d"),
            "{:,.2f}".format(last["c"]),
            chg,
            "{:,.0f}".format(last["v"] / 1e4),
        ),
        fontsize=11.8, color="#6b7280",
    )

    # ---- 범례 ----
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


if __name__ == "__main__":
    main()
