#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — 2026-12-08 장후 리포트용 지지·저항 차트 생성기

에스피소프트(443670)·이글루(067920)는 Yahoo Finance 일봉(chart API),
에이엘로봇(471800)은 네이버 일별시세(siseJson)를 쓴다(Yahoo에 상장 초기 이력이 없음).
마지막 봉(2026-12-08)의 종가는 정규장 종가(15:30)로 덮어쓴다.

  python3 tools/make_20261208_after_charts.py --refetch
"""

import argparse
import json
import os
import re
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
DATE_TAG = "2026-12-08-after"
TODAY = "2026-12-08"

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
        "code": "443670",
        "ticker": "443670.KQ",
        "name": "에스피소프트",
        "market": "코스닥",
        "source": "yahoo",
        "res": [(9980, 9980, "9,980", "12/8 상한가·52주 최고", 4)],
        "sup": [
            (7470, 7680, "7,470~7,680", "12/8 시가·12/7 종가", 6),
            (6840, 6840, "6,840", "12/8 저가", -6),
            (6030, 6030, "6,030", "12/7 저가", -14),
        ],
    },
    {
        "code": "067920",
        "ticker": "067920.KQ",
        "name": "이글루",
        "market": "코스닥",
        "source": "yahoo",
        "res": [(12580, 12580, "12,580", "12/8 상한가·52주 최고", 4)],
        "sup": [
            (9680, 9680, "9,680", "12/7 종가·12/8 시가", 8),
            (9090, 9090, "9,090", "12/8 저가", -4),
            (7580, 7580, "7,580", "12/7 저가", -16),
        ],
    },
    {
        "code": "471800",
        "ticker": "471800.KQ",
        "name": "에이엘로봇",
        "market": "코스닥",
        "source": "naver",
        "chg_label": "+22.02",
        "res": [
            (18690, 18690, "18,690", "52주 최고(11월)", 8),
            (17800, 17800, "17,800", "12/8 고가", -8),
        ],
        "sup": [
            (14470, 14470, "14,470", "12/8 저가", 6),
            (14180, 14180, "14,180", "12/7 종가", -4),
            (13140, 13140, "13,140", "12/7 저가", -14),
        ],
    },
]

# 정규장 종가(15:30) — Yahoo 일봉·네이버 분봉으로 확인한 값
REG_CLOSE = {"443670": 9980, "067920": 12580, "471800": 17290}


def fetch_yahoo(ticker):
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


def fetch_naver(code):
    url = (
        "https://api.finance.naver.com/siseJson.naver?symbol=%s"
        "&requestType=1&startTime=20260501&endTime=20261231&timeframe=day" % code
    )
    req = urllib.request.Request(
        url, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://finance.naver.com/"}
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        text = resp.read().decode("euc-kr", "replace")
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(os.path.join(DATA_DIR, "naver-" + code + ".txt"), "w") as f:
        f.write(text)


def rows_yahoo(ticker):
    with open(os.path.join(DATA_DIR, ticker + ".json")) as f:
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
                "date": datetime.fromtimestamp(ts, tz=KST).strftime("%Y-%m-%d"),
                "o": float(o), "h": float(h), "l": float(l), "c": float(c),
                "v": float(v or 0),
            }
        )
    return rows


def rows_naver(code):
    with open(os.path.join(DATA_DIR, "naver-" + code + ".txt")) as f:
        text = f.read()
    rows = []
    for m in re.finditer(
        r'\["(\d{4})(\d{2})(\d{2})",\s*([\d.]+),\s*([\d.]+),\s*([\d.]+),\s*([\d.]+),\s*(\d+)',
        text,
    ):
        y, mo, d, o, h, l, c, v = m.groups()
        rows.append(
            {
                "date": "%s-%s-%s" % (y, mo, d),
                "o": float(o), "h": float(h), "l": float(l), "c": float(c),
                "v": float(v),
            }
        )
    return rows


def load(stock):
    if stock["source"] == "yahoo":
        rows = rows_yahoo(stock["ticker"])
    else:
        rows = rows_naver(stock["code"])
    fix = REG_CLOSE.get(stock["code"])
    if fix and rows and rows[-1]["date"] == TODAY:
        rows[-1]["c"] = float(fix)
        rows[-1]["h"] = max(rows[-1]["h"], float(fix))
        rows[-1]["l"] = min(rows[-1]["l"], float(fix))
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
    rows = load(stock)
    closes = [r["c"] for r in rows]
    ma = {n: moving_average(closes, n) for n in (20, 60, 120)}

    idx = [i for i, r in enumerate(rows) if r["date"] >= START]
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
        pts = [(i, series[first + i]) for i in x if series[first + i] is not None]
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
    if stock.get("chg_label"):
        chg = float(stock["chg_label"])
    else:
        chg = (last["c"] / prev["c"] - 1) * 100
    fig.text(
        0.098, 0.952, "%s (%s) · %s" % (stock["name"], stock["code"], stock["market"]),
        fontsize=18.4, color=NAVY,
    )
    fig.text(
        0.098, 0.908,
        "일봉 %s~%s · %d거래일 · %s 종가 %s원 (%+.2f%%) · 거래량 %s만주"
        % (
            show[0]["date"].replace("-", "."),
            last["date"][5:].replace("-", "."),
            n,
            "%d/%d" % (int(last["date"][5:7]), int(last["date"][8:10])),
            "{:,.0f}".format(last["c"]),
            chg,
            "{:,.0f}".format(last["v"] / 1e4),
        ),
        fontsize=11.8, color="#6b7280",
    )

    handles = []
    for days, color in ((20, MA20), (60, MA60), (120, MA120)):
        if ma[days][first + n - 1] is not None:
            handles.append(Line2D([0], [0], color=color, lw=1.5,
                                  label="%d일선" % days))
    handles += [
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
            if s["source"] == "yahoo":
                fetch_yahoo(s["ticker"])
            else:
                fetch_naver(s["code"])
    for s in STOCKS:
        draw(s)


if __name__ == "__main__":
    main()
