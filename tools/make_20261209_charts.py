#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — 2026-12-09 장전 리포트용 차트 생성기

1) 종목 일봉 3장 (지지·저항·이동평균) — 이글루·휴네시온·카페24
   데이터: 네이버 금융 일별 시세 API (data/naver-<코드>.json 캐시)
2) 간밤 미국 증시 요약 인포그래픽 1장 — 지수·보안/소프트웨어 종목 등락률
   데이터: 야후 파이낸스 일봉 (data/<티커>.json)

  python3 tools/make_20261209_charts.py --refetch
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

DATE_TAG = "2026-12-09-pre"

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
        "code": "067920",
        "name": "이글루",
        "market": "코스닥",
        "start": "2026-09-01",
        "pad": 0.10,
        "chg": 29.96,
        "res": [],
        "sup": [
            (9090, 9680, "9,090~9,680", "12/7 종가·12/8 시가·저가", 10),
            (7580, 7580, "7,580", "12/7 저가", -18),
        ],
        "note": "12/8 종가 12,580원은 52주 최고 — 위쪽 매물대 없음",
    },
    {
        "code": "290270",
        "name": "휴네시온",
        "market": "코스닥",
        "start": "2026-07-01",
        "pad": 0.14,
        "chg": 23.76,
        "res": [
            (5720, 5720, "5,720", "4/16 52주 최고", 14),
            (4320, 4320, "4,320", "12/8 고가(4월 이후 최고)", 12),
        ],
        "sup": [
            (3325, 3550, "3,325~3,550", "12/7 종가·12/8 저가", 12),
            (2900, 2900, "2,900", "12/4 고가", -16),
        ],
    },
    {
        "code": "042000",
        "name": "카페24",
        "market": "코스닥",
        "start": "2026-05-01",
        "pad": 0.10,
        "chg": 29.77,
        "res": [
            (22150, 24250, "22,150~24,250", "5월 중순·10월 초 고점대", 12),
        ],
        "sup": [
            (17030, 18840, "17,030~18,840", "12/7 종가·12/8 시가~저가", 8),
        ],
    },
]

US_INDICES = [
    ("나스닥100", 0.90),
    ("나스닥 종합", 0.84),
    ("다우존스", 0.63),
    ("S&P 500", 0.48),
    ("필라델피아 반도체", -0.65),
    ("VIX(변동성)", -7.18),
]

US_STOCKS = [
    ("포티넷 FTNT", 9.60),
    ("데이터독 DDOG", 8.15),
    ("옥타 OKTA", 7.06),
    ("IBM", 6.76),
    ("시스코 CSCO", 5.76),
    ("지스케일러 ZS", 4.93),
    ("크라우드스트라이크 CRWD", 4.79),
    ("보안 ETF CIBR", 4.55),
    ("MSFT", 3.99),
    ("팔로알토 PANW", 3.51),
    ("엔비디아 NVDA", -0.77),
    ("테슬라 TSLA", -0.93),
]


def naver(sym, start="20250101", end="20261209", refetch=False):
    path = os.path.join(DATA_DIR, "naver-%s.json" % sym)
    if refetch or not os.path.exists(path):
        url = (
            "https://api.finance.naver.com/siseJson.naver?symbol=%s"
            "&requestType=1&startTime=%s&endTime=%s&timeframe=day" % (sym, start, end)
        )
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        raw = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
        with open(path, "w") as f:
            f.write(raw)
        time.sleep(0.4)
    with open(path) as f:
        raw = f.read()
    data = json.loads(raw.replace("'", '"'))
    rows = []
    for r in data[1:]:
        d = datetime.strptime(r[0], "%Y%m%d").date()
        o, h, l, c, v = (float(x) for x in r[1:6])
        rows.append({"date": d, "o": o, "h": h, "l": l, "c": c, "v": v})
    return rows


def fetch_us(ticker):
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
    rows = naver(stock["code"])
    closes = [r["c"] for r in rows]
    ma = {n: moving_average(closes, n) for n in (20, 60, 120)}

    start = stock.get("start", "2026-09-01")
    idx = [i for i, r in enumerate(rows) if r["date"].isoformat() >= start]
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
        height = max(abs(r["c"] - r["o"]), span * 0.004)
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

    x_end = n + 2.6

    # 종가 아래의 신고가선(저항 없음) 표시
    close = show[-1]["c"]
    if not stock["res"]:
        ax.plot([-1.0, x_end], [close, close], color=RES,
                linewidth=1.45, linestyle=(0, (5, 3)), zorder=2)
        ax.annotate(
            "신고가 %s\n저항 없음" % "{:,.0f}".format(close),
            xy=(1.0, close), xycoords=("axes fraction", "data"),
            xytext=(7, 10), textcoords="offset points",
            va="center", ha="left", fontsize=11.4, color=RES, zorder=6,
            linespacing=1.42, annotation_clip=False,
            bbox=dict(boxstyle="round,pad=0.30", fc="white", ec=RES,
                      lw=0.8, alpha=0.97),
        )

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
    pad_top = (hi - lo) * stock.get("pad", 0.10)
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
    chg = stock.get("chg")
    if chg is None:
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


def draw_us_summary():
    fig = plt.figure(figsize=(11.4, 7.4), dpi=130)
    gs = fig.add_gridspec(1, 2, width_ratios=[1, 1.28], wspace=0.62,
                          left=0.145, right=0.975, top=0.80, bottom=0.09)

    fig.text(0.145, 0.945, "간밤 뉴욕 — 지수는 반등, 반도체만 5일째 내렸다", fontsize=19, color=NAVY)
    fig.text(0.145, 0.905,
             "2026년 12월 8일(현지) 정규장 마감 · 다우 50,738.80 · S&P500 7,257.08 · 나스닥 24,026.11 · 필라델피아 반도체 8,933.82",
             fontsize=11.6, color="#6b7280")

    for col, (title, items) in enumerate(
        (("지수·변동성", US_INDICES), ("소프트웨어·보안 종목", US_STOCKS))
    ):
        ax = fig.add_subplot(gs[0, col])
        names = [n for n, _ in items][::-1]
        vals = [v for _, v in items][::-1]
        colors = [UP if v >= 0 else DOWN for v in vals]
        y = list(range(len(vals)))
        ax.barh(y, vals, color=colors, height=0.62, zorder=3)
        ax.set_yticks(y)
        ax.set_yticklabels(names, fontsize=11.4, color=INK)
        ax.axvline(0, color="#9aa3ad", linewidth=1.0, zorder=4)
        for yi, v in zip(y, vals):
            off = 0.35 if v >= 0 else -0.35
            ax.text(v + off, yi, "%+.2f%%" % v,
                    va="center", ha="left" if v >= 0 else "right",
                    fontsize=11.2, color=UP if v >= 0 else DOWN)
        ax.set_xlim(min(vals) - 3.0, max(vals) + 3.4)
        ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
        ax.tick_params(axis="x", colors="#6b7280", labelsize=10.4, length=0)
        ax.tick_params(axis="y", length=0)
        ax.set_title(title, fontsize=13.4, color="#0e2a47", loc="left", pad=10)
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: "%+.0f%%" % v))

    fig.text(0.145, 0.035,
             "자료: 야후 파이낸스 일봉 종가 · 등락률은 12/7 종가 대비. VIX는 등락률(지수 아님). 매수·매도 의견 없음.",
             fontsize=10.2, color="#8a939d")

    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, "%s-us-summary.png" % DATE_TAG)
    fig.savefig(out, facecolor="white", dpi=130)
    plt.close(fig)
    print("saved", os.path.relpath(out, ROOT))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--refetch", action="store_true")
    args = ap.parse_args()
    setup_font()
    for s in STOCKS:
        naver(s["code"], refetch=args.refetch)
    for s in STOCKS:
        draw(s)
    if args.refetch:
        for t in ("FTNT", "DDOG", "OKTA", "IBM", "CSCO", "ZS", "CRWD", "CIBR", "MSFT", "PANW", "NVDA", "TSLA"):
            fetch_us(t)
            time.sleep(0.3)
    draw_us_summary()


if __name__ == "__main__":
    main()
