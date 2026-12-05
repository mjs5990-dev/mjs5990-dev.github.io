#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — 일요일 주간 결산 리포트용 차트 생성기

Yahoo Finance 공개 일봉(chart API)으로 지난주(11/30~12/4) 실제 등락률을 계산해
  ① 지수·업종·테마 주간 등락률 막대
  ② 필라델피아 반도체지수(SOX) 일봉
  ③ AI·반도체 vs 사이버보안 정규화(11/27=100) 흐름
세 장을 assets/charts/ 에 저장한다.

  python3 tools/make_weekly_charts.py            # data/*.json 재사용(없으면 받음)
  python3 tools/make_weekly_charts.py --refetch  # 항상 새로 받아서 그림
"""

import argparse
import json
import os
import time
import urllib.request
from datetime import date, datetime, timezone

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

DATE_TAG = "2026-12-06-week"
PREV_CLOSE_DAY = date(2026, 11, 28)   # 기준선(직전 주 마지막 거래일 종가)
LAST_DAY = date(2026, 12, 4)

INK = "#16202c"
NAVY = "#0e2a47"
GRID = "#e6e2d9"
UP = "#c02b26"
DOWN = "#1a5fa8"
GRAY = "#9aa3ad"

# 이름, 티커
INDICES = [
    ("다우존스", "^DJI"),
    ("S&P 500", "^GSPC"),
    ("나스닥", "^IXIC"),
    ("러셀 2000", "^RUT"),
    ("필라델피아 반도체", "^SOX"),
]

SECTORS = [
    ("산업재", "XLI"),
    ("에너지", "XLE"),
    ("유틸리티", "XLU"),
    ("소재", "XLB"),
    ("헬스케어", "XLV"),
    ("커뮤니케이션", "XLC"),
    ("부동산", "XLRE"),
    ("기술", "XLK"),
    ("경기소비재", "XLY"),
    ("필수소비재", "XLP"),
    ("금융", "XLF"),
]

THEMES = [
    ("사이버보안(HACK)", "HACK"),
    ("소프트웨어(IGV)", "IGV"),
    ("인프라(PAVE)", "PAVE"),
    ("반도체동일가중(XSD)", "XSD"),
    ("반도체(SMH)", "SMH"),
]

SOX = "^SOX"
SOX_START = date(2026, 11, 9)

ROTATION = [
    ("AI", [("엔비디아", "NVDA"), ("마이크로소프트", "MSFT"), ("오라클", "ORCL")]),
    ("보안", [("팔로알토", "PANW"), ("크라우드스트라이크", "CRWD"), ("보안ETF(HACK)", "HACK")]),
]
ROT_START = date(2026, 11, 27)


# ---------------------------------------------------------------------------
# 데이터
# ---------------------------------------------------------------------------

def fetch(ticker):
    url = "https://query1.finance.yahoo.com/v8/finance/chart/%s?range=1y&interval=1d" % ticker
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(os.path.join(DATA_DIR, ticker.replace("^", "IDX_") + ".json"), "w") as f:
        json.dump(payload, f)


def load(ticker, refetch=False):
    path = os.path.join(DATA_DIR, ticker.replace("^", "IDX_") + ".json")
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


def close_at(rows, day):
    cand = [r for r in rows if r["date"] <= day]
    return cand[-1] if cand else None


def weekly_change(ticker, refetch=False):
    rows = load(ticker, refetch)
    prev = close_at(rows, PREV_CLOSE_DAY)
    last = close_at(rows, LAST_DAY)
    return (last["c"] / prev["c"] - 1) * 100, prev["c"], last["c"]


def moving_average(closes, n):
    out, run = [], 0.0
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


# ---------------------------------------------------------------------------
# 그림 1 — 주간 등락률 막대
# ---------------------------------------------------------------------------

def draw_weekly_bars(refetch=False):
    idx = [(n, weekly_change(t, refetch)[0]) for n, t in INDICES]
    sec = [(n, weekly_change(t, refetch)[0]) for n, t in SECTORS]
    thm = [(n, weekly_change(t, refetch)[0]) for n, t in THEMES]
    sec.sort(key=lambda x: x[1])

    fig = plt.figure(figsize=(11.4, 6.6), dpi=130)
    gs = fig.add_gridspec(
        1, 2, width_ratios=[1.0, 1.32], wspace=0.42,
        left=0.115, right=0.975, top=0.815, bottom=0.115,
    )
    ax1 = fig.add_subplot(gs[0])
    ax2 = fig.add_subplot(gs[1])

    # --- 왼쪽: 지수 ---
    names = [n for n, _ in idx][::-1]
    vals = [v for _, v in idx][::-1]
    y = range(len(names))
    ax1.barh(list(y), vals, color=[UP if v >= 0 else DOWN for v in vals],
             height=0.56, alpha=0.9, zorder=3)
    for i, v in zip(y, vals):
        ax1.annotate("%+.2f%%" % v, xy=(v, i), xytext=(4 if v >= 0 else -4, 0),
                     textcoords="offset points", va="center",
                     ha="left" if v >= 0 else "right", fontsize=11.2,
                     color=UP if v >= 0 else DOWN)
    ax1.set_yticks(list(y))
    ax1.set_yticklabels(names, fontsize=11.2, color=INK)
    ax1.axvline(0, color="#8b9099", linewidth=1.0, zorder=4)
    ax1.set_title("주요 지수", fontsize=12.6, color=NAVY, pad=10, loc="left")
    ax1.set_xlim(min(vals + [0]) - 2.6, max(vals + [0]) + 2.6)

    # --- 오른쪽: 업종 + 테마 ---
    rows = [("· " + n, v, GRAY) for n, v in sec] + [("◆ " + n, v, NAVY) for n, v in thm]
    names2 = [r[0] for r in rows][::-1]
    vals2 = [r[1] for r in rows][::-1]
    colors2 = [(UP if r[1] >= 0 else DOWN) for r in rows][::-1]
    y2 = range(len(names2))
    ax2.barh(list(y2), vals2, color=colors2, height=0.62, zorder=3)
    for i, v in zip(y2, vals2):
        ax2.annotate("%+.2f%%" % v, xy=(v, i), xytext=(4 if v >= 0 else -4, 0),
                     textcoords="offset points", va="center",
                     ha="left" if v >= 0 else "right", fontsize=10.4,
                     color=UP if v >= 0 else DOWN)
    ax2.set_yticks(list(y2))
    ax2.set_yticklabels(names2, fontsize=10.4, color=INK)
    ax2.axvline(0, color="#8b9099", linewidth=1.0, zorder=4)
    ax2.set_title("S&P 500 업종(·) 및 테마 ETF(◆)", fontsize=12.6, color=NAVY,
                  pad=10, loc="left")
    ax2.set_xlim(min(vals2 + [0]) - 4.2, max(vals2 + [0]) + 4.2)

    for ax in (ax1, ax2):
        ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
        ax.tick_params(colors="#6b7280", length=0)
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: "%+.0f%%" % v))

    fig.text(0.115, 0.935, "지난주 미국 증시 — 지수는 제자리, 속은 갈렸다",
             fontsize=17.2, color=NAVY)
    fig.text(0.115, 0.885,
             "2026년 11월 27일 종가 → 12월 4일 종가 주간 등락률 · 야후 파이낸스 일봉으로 계산",
             fontsize=11.2, color="#6b7280")

    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, "%s-indices.png" % DATE_TAG)
    fig.savefig(out, facecolor="white", dpi=130)
    plt.close(fig)
    print("saved", os.path.relpath(out, ROOT))


# ---------------------------------------------------------------------------
# 그림 2 — SOX 일봉
# ---------------------------------------------------------------------------

def draw_sox(refetch=False):
    rows = load(SOX, refetch)
    closes = [r["c"] for r in rows]
    ma = {n: moving_average(closes, n) for n in (20, 60)}
    first = next(i for i, r in enumerate(rows) if r["date"] >= SOX_START)
    show = rows[first:]
    n = len(show)
    x = list(range(n))

    fig, ax = plt.subplots(figsize=(10.4, 6.1), dpi=130)
    fig.subplots_adjust(left=0.095, right=0.965, top=0.845, bottom=0.115)

    span = max(r["h"] for r in show) - min(r["l"] for r in show)
    for i, r in zip(x, show):
        color = UP if r["c"] >= r["o"] else DOWN
        ax.vlines(i, r["l"], r["h"], color=color, linewidth=1.1, zorder=3)
        bottom = min(r["o"], r["c"])
        height = max(abs(r["c"] - r["o"]), span * 0.0015)
        ax.bar(i, height, bottom=bottom, width=0.6, color=color,
               edgecolor=color, linewidth=0.5, zorder=3)

    for days, color, label in ((20, "#8e44ad", "20일선"),):
        ys = [ma[days][first + i] for i in x]
        pts = [(i, v) for i, v in zip(x, ys) if v is not None]
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color=color,
                linewidth=1.6, zorder=4, label=label)
    ma60_last = ma[60][first + n - 1]
    ax.plot([], [], color="#1f5f8b", linewidth=1.6,
            label="60일선 %s(화면 밖)" % "{:,.0f}".format(ma60_last))

    # 1만 선
    ax.axhline(10000, color="#d9741a", linewidth=1.3, linestyle=(0, (5, 3)), zorder=2)
    ax.annotate("10,000", xy=(n - 0.4, 10000), xytext=(2, 3),
                textcoords="offset points", fontsize=10.2, color="#d9741a")

    week = [r for r in show if r["date"] >= date(2026, 11, 30)]
    peak = max(week, key=lambda r: r["h"])
    ax.annotate("%d/%d 장중 %s\n(10월 이후 첫 1만선 돌파)"
                % (peak["date"].month, peak["date"].day, "{:,.2f}".format(peak["h"])),
                xy=(show.index(peak), peak["h"]), xytext=(-10, 20),
                textcoords="offset points", fontsize=9.8, color="#d9741a",
                ha="center", linespacing=1.35,
                arrowprops=dict(arrowstyle="-", color="#d9741a", lw=0.8))
    last = show[-1]
    ax.annotate("12/4 −6.40%%\n%s" % "{:,.2f}".format(last["c"]),
                xy=(n - 1, last["c"]), xytext=(-8, -30),
                textcoords="offset points", fontsize=9.8, color=DOWN,
                ha="right", linespacing=1.35)

    lo = min(r["l"] for r in show)
    hi = max(r["h"] for r in show)
    ax.set_ylim(lo - (hi - lo) * 0.05, hi + (hi - lo) * 0.10)
    ax.set_xlim(-1.0, n)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: "{:,.0f}".format(v)))
    ax.yaxis.get_offset_text().set_visible(False)
    ax.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors="#6b7280", labelsize=10.6, length=0)
    ax.legend(loc="lower left", frameon=False, fontsize=10.4, ncol=2)

    ticks = list(range(n))
    ax.set_xticks(ticks)
    ax.set_xticklabels(["%d/%d" % (show[i]["date"].month, show[i]["date"].day)
                        for i in ticks], color="#6b7280", fontsize=8.8)

    fig.text(0.095, 0.94, "필라델피아 반도체지수(SOX) 일봉",
             fontsize=17.0, color=NAVY)
    fig.text(0.095, 0.893,
             "2026.11.09~12.04 · 주간 +1.91%(9,186.71→9,362.48) · 12/4 하루 −6.40%",
             fontsize=11.4, color="#6b7280")

    out = os.path.join(OUT_DIR, "%s-sox.png" % DATE_TAG)
    fig.savefig(out, facecolor="white", dpi=130)
    plt.close(fig)
    print("saved", os.path.relpath(out, ROOT))


# ---------------------------------------------------------------------------
# 그림 3 — AI·반도체 vs 보안 정규화
# ---------------------------------------------------------------------------

def draw_rotation(refetch=False):
    fig, ax = plt.subplots(figsize=(10.2, 6.2), dpi=130)
    fig.subplots_adjust(left=0.088, right=0.80, top=0.83, bottom=0.12)

    styles = {
        "AI": [("#1a5fa8", "-"), ("#3d8bd4", "-"), ("#7fb3e0", "-")],
        "보안": [("#c02b26", "-"), ("#e0665f", "-"), ("#d9741a", "-")],
    }
    min_len = None
    cache = {}
    for gi, (group, items) in enumerate(ROTATION):
        for si, (name, ticker) in enumerate(items):
            rows = [r for r in load(ticker, refetch) if r["date"] >= ROT_START and r["date"] <= LAST_DAY]
            cache[ticker] = rows
            min_len = len(rows) if min_len is None else min(min_len, len(rows))

    dates = [r["date"] for r in cache[ROTATION[0][1][0][1]][-min_len:]]

    ends = []
    for gi, (group, items) in enumerate(ROTATION):
        for si, (name, ticker) in enumerate(items):
            rows = cache[ticker][-min_len:]
            base = rows[0]["c"]
            ys = [(r["c"] / base - 1) * 100 for r in rows]
            color, ls = styles[group][si]
            ax.plot(range(len(ys)), ys, color=color, linewidth=2.0 if si == 0 else 1.6,
                    linestyle=ls, zorder=4 if si == 0 else 3,
                    marker="o", markersize=4.2, markeredgecolor="white",
                    markeredgewidth=0.7)
            ends.append([ys[-1], name, ys[-1], color])

    # 무리별로 한 줄 요약 (라벨 겹침 방지)
    for group, color in (("AI·클라우드", "#1a5fa8"), ("사이버보안", "#c02b26")):
        vals = [e[0] for e in ends if e[1] in
                [n for g, items in ROTATION if g == ("AI" if group.startswith("AI") else "보안")
                 for n, _ in items]]
        lo, hi = min(vals), max(vals)
        ypos = (lo + hi) / 2
        ax.annotate("%s\n%+.1f~%+.1f%%" % (group, lo, hi),
                    xy=(min_len - 1, hi), xytext=(min_len - 1 + 0.30, ypos),
                    textcoords="data", va="center", fontsize=10.4,
                    color=color, annotation_clip=False, linespacing=1.4)

    ax.axhline(0, color="#8b9099", linewidth=1.0, zorder=2)
    ax.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors="#6b7280", labelsize=10.4, length=0)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: "%+.0f%%" % v))
    ticks = list(range(len(dates)))
    ax.set_xticks(ticks)
    ax.set_xticklabels(["%d/%d" % (dates[i].month, dates[i].day) for i in ticks],
                       color="#6b7280", fontsize=10.2)
    ax.set_xlim(-0.25, min_len - 1 + 0.2)

    handles = [
        Line2D([0], [0], color="#1a5fa8", lw=2.0, label="AI·클라우드"),
        Line2D([0], [0], color="#c02b26", lw=2.0, label="사이버보안"),
    ]
    ax.legend(handles=handles, loc="upper left", frameon=False, fontsize=11.0)

    fig.text(0.088, 0.935, "같은 한 주, 반대로 간 두 무리",
             fontsize=17.0, color=NAVY)
    fig.text(0.088, 0.888,
             "2026년 11월 27일 종가=0%% 기준 · 12월 4일까지 누적 등락 · 야후 파이낸스 일봉",
             fontsize=11.2, color="#6b7280")

    out = os.path.join(OUT_DIR, "%s-rotation.png" % DATE_TAG)
    fig.savefig(out, facecolor="white", dpi=130)
    plt.close(fig)
    print("saved", os.path.relpath(out, ROOT))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--refetch", action="store_true")
    args = ap.parse_args()
    setup_font()
    if args.refetch:
        for _, t in INDICES + SECTORS + THEMES + [("", SOX)]:
            fetch(t)
            time.sleep(0.4)
        for _, items in ROTATION:
            for _, t in items:
                if not t.startswith("HACK"):
                    fetch(t)
                time.sleep(0.4)
    draw_weekly_bars(args.refetch)
    draw_sox(args.refetch)
    draw_rotation(args.refetch)


if __name__ == "__main__":
    main()
