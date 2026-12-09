#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — 2026-12-09 장후 리포트용 차트 생성기

- 당일 시장 수급·업종 등락 인포그래픽 1장
- 20% 이상 급등주 3종목(현대약품·이랜시스·에스투더블유) 일봉 지지·저항 차트 3장

일봉은 Yahoo Finance chart API(정규장 종가)를 쓰고, 마지막 봉의 고가·저가는 종가를
포함하도록 보정한다(마감 동시호가 체결가가 고가보다 위로 찍히는 경우가 있음).

  python3 tools/make_20261209_after_charts.py --refetch
"""

import argparse
import json
import os
import urllib.request
from datetime import datetime, timezone, timedelta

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

KST = timezone(timedelta(hours=9))
START = "2026-09-01"
DATE_TAG = "2026-12-09-after"
TODAY = "2026-12-09"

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
        "code": "004310",
        "ticker": "004310.KS",
        "name": "현대약품",
        "market": "코스피",
        "res": [
            (10500, 10500, "10,500", "9/17 종가·9월 매물대", 4),
            (9000, 9270, "9,000~9,270", "9/21~9/30 지지→저항", -4),
        ],
        "sup": [
            (7331, 7331, "7,331", "60일선", 4),
            (6450, 6450, "6,450", "12/8 종가", -4),
            (6270, 6270, "6,270", "12/9 저가", -14),
        ],
    },
    {
        "code": "264850",
        "ticker": "264850.KQ",
        "name": "이랜시스",
        "market": "코스닥",
        "res": [
            (9530, 9530, "9,530", "52주 최고", 8),
            (7340, 7340, "7,340", "12/9 고가", -4),
        ],
        "sup": [
            (5670, 5670, "5,670", "12/8 종가", 6),
            (5460, 5460, "5,460", "12/8 저가", -4),
            (5224, 5224, "5,224", "20일선", -14),
        ],
    },
    {
        "code": "488280",
        "ticker": "488280.KQ",
        "name": "에스투더블유",
        "market": "코스닥",
        "res": [
            (17850, 18640, "17,850~18,640", "10/6 종가·고가", 6),
            (16340, 16340, "16,340", "12/9 고가", -6),
        ],
        "sup": [
            (12800, 12800, "12,800", "12/8 종가", 6),
            (12460, 12460, "12,460", "12/9 저가", -4),
            (10236, 10236, "10,236", "20일선", -14),
        ],
    },
]

# 당일 마감 수치(2026-12-09)
FLOWS = {
    "코스피": [("외국인", -9233), ("기관", -3721), ("개인", 3437), ("기타법인", 9491), ("프로그램", -6637)],
    "코스닥": [("외국인", -1259), ("기관", 780), ("개인", 645), ("프로그램", -1484)],
}

INDUSTRY_UP = [("자동차부품", 5.25), ("출판", 3.66), ("해운사", 3.14), ("가전·생활용품", 3.01), ("항공화물·물류", 2.86)]
INDUSTRY_DOWN = [("전기장비", -2.75), ("반도체·장비", -2.66), ("전자제품", -2.00), ("전자장비·기기", -1.94), ("복합기업", -1.79)]


def setup_font():
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            fm.fontManager.addfont(path)
            plt.rcParams["font.family"] = fm.FontProperties(fname=path).get_name()
            break
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["font.size"] = 10


def fetch(ticker):
    url = "https://query1.finance.yahoo.com/v8/finance/chart/%s?range=1y&interval=1d" % ticker
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(os.path.join(DATA_DIR, "yahoo-" + ticker + ".json"), "w") as f:
        json.dump(payload, f)


def rows_of(ticker):
    with open(os.path.join(DATA_DIR, "yahoo-" + ticker + ".json")) as f:
        payload = json.load(f)
    result = payload["chart"]["result"][0]
    q = result["indicators"]["quote"][0]
    rows = []
    for ts, o, h, l, c, v in zip(result["timestamp"], q["open"], q["high"], q["low"], q["close"], q["volume"]):
        if None in (o, h, l, c):
            continue
        rows.append({
            "date": datetime.fromtimestamp(ts, tz=KST).strftime("%Y-%m-%d"),
            "o": float(o), "h": float(h), "l": float(l), "c": float(c), "v": float(v or 0),
        })
    if rows and rows[-1]["date"] == TODAY:
        last = rows[-1]
        last["h"] = max(last["h"], last["c"])
        last["l"] = min(last["l"], last["c"])
    return rows


def moving_average(closes, n):
    out, run = [], 0.0
    for i, c in enumerate(closes):
        run += c
        if i >= n:
            run -= closes[i - n]
        out.append(run / n if i + 1 >= n else None)
    return out


def draw_stock(stock):
    rows = rows_of(stock["ticker"])
    closes = [r["c"] for r in rows]
    ma = {n: moving_average(closes, n) for n in (20, 60, 120)}

    idx = [i for i, r in enumerate(rows) if r["date"] >= START]
    first = idx[0]
    show = rows[first:]
    n = len(show)
    x = list(range(n))

    fig = plt.figure(figsize=(10.0, 6.8), dpi=130)
    gs = fig.add_gridspec(2, 1, height_ratios=[3.3, 1], hspace=0.07,
                          left=0.098, right=0.788, top=0.842, bottom=0.088)
    ax = fig.add_subplot(gs[0])
    axv = fig.add_subplot(gs[1], sharex=ax)

    span = max(r["h"] for r in show) - min(r["l"] for r in show)
    for i, r in zip(x, show):
        color = UP if r["c"] >= r["o"] else DOWN
        ax.vlines(i, r["l"], r["h"], color=color, linewidth=1.05, zorder=3)
        bottom = min(r["o"], r["c"])
        height = max(abs(r["c"] - r["o"]), span * 0.0012)
        ax.bar(i, height, bottom=bottom, width=0.62, color=color, edgecolor=color, linewidth=0.5, zorder=3)
        axv.bar(i, r["v"], width=0.62, color=color, alpha=0.72, edgecolor="none", zorder=3)

    for days, color in ((20, MA20), (60, MA60), (120, MA120)):
        series = ma[days]
        pts = [(i, series[first + i]) for i in x if series[first + i] is not None]
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color=color, linewidth=1.7, zorder=4, solid_capstyle="round")

    x_end = n + 0.3

    def draw_zone(lo, hi, kind, label, note, dy=0):
        color = RES if kind == "저항" else SUP
        if hi > lo:
            ax.fill_between([-1.0, x_end], lo, hi, color=color, alpha=0.075, linewidth=0, zorder=1)
        for price in ({lo, hi} if hi > lo else {lo}):
            ax.plot([-1.0, x_end], [price, price], color=color, linewidth=1.45, linestyle=(0, (5, 3)), zorder=2)
        mid = (lo + hi) / 2.0
        ax.annotate("%s %s\n%s" % (kind, label, note), xy=(1.0, mid), xycoords=("axes fraction", "data"),
                    xytext=(7, dy), textcoords="offset points", va="center", ha="left",
                    fontsize=11.4, color=color, zorder=6, linespacing=1.42, annotation_clip=False,
                    bbox=dict(boxstyle="round,pad=0.30", fc="white", ec=color, lw=0.8, alpha=0.97))

    for zone in stock["res"]:
        draw_zone(zone[0], zone[1], "저항", zone[2], zone[3], dy=zone[4] if len(zone) > 4 else 0)
    for zone in stock["sup"]:
        draw_zone(zone[0], zone[1], "지지", zone[2], zone[3], dy=zone[4] if len(zone) > 4 else 0)

    hi = max([r["h"] for r in show] + [z[1] for z in stock["res"]])
    lo = min([r["l"] for r in show] + [z[0] for z in stock["sup"]])
    ax.set_ylim(lo - (hi - lo) * 0.05, hi + (hi - lo) * 0.10)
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

    ticks, labels, seen = [], [], set()
    for i, r in enumerate(show):
        key = (r["date"][:4], r["date"][5:7])
        if key not in seen:
            seen.add(key)
            if int(r["date"][8:10]) <= 5:
                ticks.append(i)
                labels.append("%d월" % int(r["date"][5:7]))
    if ticks and ticks[0] != 0:
        ticks.insert(0, 0)
        labels.insert(0, "%d/%d" % (int(show[0]["date"][5:7]), int(show[0]["date"][8:10])))
    axv.set_xticks(ticks)
    axv.set_xticklabels(labels, color="#6b7280", fontsize=11.4)
    for t in ticks:
        axv.axvline(t, color="#efebe3", linewidth=0.8, zorder=0)

    last = show[-1]
    prev = rows[first + n - 2]
    chg = (last["c"] / prev["c"] - 1) * 100
    fig.text(0.098, 0.952, "%s (%s) · %s" % (stock["name"], stock["code"], stock["market"]),
             fontsize=18.4, color=NAVY)
    fig.text(0.098, 0.908,
             "일봉 %s~%s · %d거래일 · %s 종가 %s원 (%+.2f%%) · 거래량 %s만주"
             % (show[0]["date"].replace("-", "."), last["date"][5:].replace("-", "."), n,
                "%d/%d" % (int(last["date"][5:7]), int(last["date"][8:10])),
                "{:,.0f}".format(last["c"]), chg, "{:,.0f}".format(last["v"] / 1e4)),
             fontsize=11.8, color="#6b7280")

    handles = []
    for days, color in ((20, MA20), (60, MA60), (120, MA120)):
        if ma[days][first + n - 1] is not None:
            handles.append(Line2D([0], [0], color=color, lw=1.5, label="%d일선" % days))
    handles += [
        Line2D([0], [0], color=RES, lw=1.3, ls=(0, (5, 3)), label="저항 가격대"),
        Line2D([0], [0], color=SUP, lw=1.3, ls=(0, (5, 3)), label="지지 가격대"),
        Line2D([0], [0], color=UP, lw=5, label="상승"),
        Line2D([0], [0], color=DOWN, lw=5, label="하락"),
    ]
    fig.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.094, 0.856), ncol=7,
               frameon=False, fontsize=11.4, handlelength=2.0, columnspacing=1.4, handletextpad=0.6)

    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, "%s-%s.png" % (DATE_TAG, stock["code"]))
    fig.savefig(out, facecolor="white", dpi=130)
    plt.close(fig)
    print("saved", os.path.relpath(out, ROOT))


def draw_infographic():
    fig = plt.figure(figsize=(11.2, 8.2), dpi=130)
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.15], hspace=0.34, wspace=0.32,
                          left=0.168, right=0.962, top=0.855, bottom=0.075)
    ax1 = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[0, 1])
    ax3 = fig.add_subplot(gs[1, :])

    for ax, market in ((ax1, "코스피"), (ax2, "코스닥")):
        items = FLOWS[market]
        labels = [i[0] for i in items]
        vals = [i[1] for i in items]
        colors = [UP if v > 0 else DOWN for v in vals]
        bars = ax.bar(range(len(items)), vals, color=colors, width=0.6, zorder=3)
        ax.axhline(0, color="#9aa3ad", linewidth=0.9, zorder=2)
        for b, v in zip(bars, vals):
            ax.annotate(("%s" % format(v, ",d")).replace("-", "−"), (b.get_x() + b.get_width() / 2, v),
                        textcoords="offset points", xytext=(0, 5 if v > 0 else -13),
                        ha="center", fontsize=11.2, color=UP if v > 0 else DOWN)
        ax.set_xticks(range(len(items)))
        ax.set_xticklabels(labels, fontsize=11.2, color="#3d4652")
        ax.set_title("%s 투자주체별 순매수 (12/9 확정, 억원)" % market, fontsize=13.2, color=NAVY, pad=9)
        ax.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
        ax.tick_params(colors="#6b7280", labelsize=10.6, length=0)
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: "{:,.0f}".format(v)))
        lim = max(abs(v) for v in vals) * 1.32
        ax.set_ylim(-lim, lim)

    ax3.axhline(0, color="#9aa3ad", linewidth=0.9, zorder=2)
    names = [i[0] for i in INDUSTRY_UP] + [i[0] for i in INDUSTRY_DOWN]
    vals = [i[1] for i in INDUSTRY_UP] + [i[1] for i in INDUSTRY_DOWN]
    colors = [UP if v > 0 else DOWN for v in vals]
    pos = list(range(len(vals)))
    ax3.barh(pos, vals, color=colors, height=0.62, zorder=3)
    for p, v in zip(pos, vals):
        ax3.annotate("%+.2f%%" % v, (v, p), textcoords="offset points",
                     xytext=(6 if v > 0 else -6, 0), va="center",
                     ha="left" if v > 0 else "right", fontsize=11.2, color=UP if v > 0 else DOWN)
    ax3.set_yticks(pos)
    ax3.set_yticklabels(names, fontsize=11.2, color="#3d4652")
    ax3.invert_yaxis()
    ax3.set_xlim(min(vals) * 1.45, max(vals) * 1.45)
    ax3.set_title("코스피 업종 등락률 상위 5 · 하위 5 (12/9 마감)", fontsize=13.2, color=NAVY, pad=9)
    ax3.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    for side in ("top", "right", "left"):
        ax3.spines[side].set_visible(False)
    ax3.spines["bottom"].set_color(GRID)
    ax3.tick_params(colors="#6b7280", labelsize=10.6, length=0)
    ax3.xaxis.set_major_formatter(FuncFormatter(lambda v, _: "%+.0f%%" % v))

    fig.text(0.045, 0.945, "12월 9일 마감 — 외국인·기관이 1조 2,954억을 팔고, 기타법인이 9,491억을 샀다",
             fontsize=15.6, color=NAVY)
    fig.text(0.045, 0.905,
             "코스피 5,260.88 (−1.27%) · 코스닥 724.63 (−0.67%) · 거래대금 코스피 12조 679억 + 코스닥 6조 3,330억 = 18조 4,009억 · 원/달러 1,320.30원",
             fontsize=10.8, color="#6b7280")

    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, "%s-market.png" % DATE_TAG)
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
    draw_infographic()
    for s in STOCKS:
        draw_stock(s)


if __name__ == "__main__":
    main()
