#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — 2026-12-19(토) 주말 장전 리포트용 차트 생성기

1) 간밤 미국 증시 요약 인포그래픽 1장
   — 지수 / S&P500 11개 업종 / 그날의 두 갈래(메모리 vs 보안·소비)
2) 미국장 특징 종목 일봉 3장 (지지·저항·이동평균) — 마이크론·엔비디아·크라우드스트라이크

데이터: Yahoo Finance 공개 일봉(chart API), 2025-12~2026-12-18.
지지·저항 값은 본문 표에 적은 값과 같은 값이다(STOCKS).

  python3 tools/make_20261219_charts.py            # 캐시(data/yq_*.json)가 있으면 재사용
  python3 tools/make_20261219_charts.py --refetch  # 항상 새로 받아서 그림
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
    "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf",
    "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
]

DATE_TAG = "2026-12-19-pre"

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

# ---------------------------------------------------------------------------
# 요약 인포그래픽 데이터 (2026-12-18 현지 정규장 마감, 등락률은 12/17 종가 대비)
# ---------------------------------------------------------------------------
US_INDICES = [
    ("다우존스", 1.23),
    ("S&P 500", 1.46),
    ("나스닥", 1.92),
    ("나스닥100", 1.53),
    ("러셀 2000", 0.72),
    ("필라델피아 반도체", 0.14),
]

US_SECTORS = [
    ("에너지(XLE)", 2.37),
    ("경기소비재(XLY)", 2.10),
    ("기술(XLK)", 1.78),
    ("커뮤니케이션(XLC)", 1.63),
    ("산업재(XLI)", 1.40),
    ("필수소비재(XLP)", 1.31),
    ("금융(XLF)", 1.23),
    ("소재(XLB)", 1.03),
    ("유틸리티(XLU)", 0.62),
    ("헬스케어(XLV)", 0.14),
    ("부동산(XLRE)", 0.13),
]

US_SPLIT = [
    ("앤트로픽", 12.78),
    ("크라우드스트라이크", 5.82),
    ("지스케일러", 5.78),
    ("포티넷", 5.76),
    ("테슬라", 4.60),
    ("SK하이닉스 ADR", -3.33),
    ("웨스턴디지털", -3.93),
    ("샌디스크", -4.38),
    ("마이크론", -6.22),
    ("나이키", -6.65),
]

STOCKS = [
    {
        "code": "MU",
        "ticker": "MU",
        "name": "마이크론",
        "market": "나스닥",
        "start": "2026-09-01",
        "res": [
            (811.00, 813.00, "811~813", "12/16·12/18 고가", 0),
            (837.74, 837.74, "837.7", "60일선", 1),
            (877.00, 877.00, "877.0", "12/17 고가", 2),
            (889.93, 892.08, "889.9~892.1", "120일선·11/2 고가", 3),
        ],
        "sup": [
            (764.38, 764.38, "764.4", "12/18 저가", 0),
            (738.27, 743.26, "738.3~743.3", "12/14 저가·12/15 종가", 1),
            (705.00, 715.48, "705.0~715.5", "20일선·12/10 저가", 2),
            (653.88, 665.15, "653.9~665.2", "12/7 저가·12/8 종가", 3),
        ],
    },
    {
        "code": "NVDA",
        "ticker": "NVDA",
        "name": "엔비디아",
        "market": "나스닥",
        "start": "2026-09-01",
        "res": [
            (141.18, 141.71, "141.2~141.7", "12/4·12/18 고가", 0),
            (149.30, 151.72, "149.3~151.7", "11/25·12/2 종가", 1),
            (156.67, 159.98, "156.7~160.0", "12/1 종가·고가", 2),
            (183.79, 183.79, "183.8", "60일선", 3),
        ],
        "sup": [
            (139.39, 139.39, "139.4", "20일선", 0),
            (134.57, 134.57, "134.6", "12/18 저가", 1),
            (130.35, 130.87, "130.4~130.9", "12/17 저가·12/7 종가", 2),
            (118.25, 119.22, "118.3~119.2", "12/15~16 저가·52주 최저", 3),
        ],
    },
    {
        "code": "CRWD",
        "ticker": "CRWD",
        "name": "크라우드스트라이크",
        "market": "나스닥",
        "start": "2026-09-01",
        "res": [
            (262.90, 264.08, "262.9~264.1", "12/18 고가·12/8 고가", 0),
            (271.62, 273.54, "271.6~273.5", "12/3 종가·10/2 고가", 1),
            (278.37, 286.99, "278.4~287.0", "12/3 고가·10/6 52주 최고", 2),
        ],
        "sup": [
            (243.77, 246.86, "243.8~246.9", "60일선·12/18 저가", 0),
            (234.61, 236.38, "234.6~236.4", "12/17 저가·20일선", 1),
            (222.05, 226.44, "222.1~226.4", "12/15 저가·120일선", 2),
            (194.70, 208.97, "194.7~209.0", "11/23 종가·11/25 저가", 3),
        ],
    },
]


def cache_path(ticker):
    name = ticker.replace("^", "IDX_").replace("=", "_").replace("-", "_").replace(".", "_")
    return os.path.join(DATA_DIR, "yq_%s.json" % name)


def fetch(ticker):
    url = (
        "https://query1.finance.yahoo.com/v8/finance/chart/%s"
        "?range=1y&interval=1d" % ticker
    )
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(cache_path(ticker), "w") as f:
        json.dump(payload, f)
    time.sleep(0.25)


def load(ticker, refetch=False):
    path = cache_path(ticker)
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


# ---------------------------------------------------------------------------
# ① 종목 일봉
# ---------------------------------------------------------------------------

def draw(stock):
    rows = load(stock["ticker"])
    closes = [r["c"] for r in rows]
    ma = {n: moving_average(closes, n) for n in (20, 60, 120)}

    idx = [i for i, r in enumerate(rows) if r["date"].isoformat() >= stock["start"]]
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

    zones = []
    x_end = n + 1.0
    zone_mid = lambda lo, hi: (lo + hi) / 2.0

    def draw_zone(lo, hi, kind, label, note, slot):
        color = RES if kind == "저항" else SUP
        if hi > lo:
            ax.fill_between([-1.0, x_end], lo, hi, color=color,
                            alpha=0.075, linewidth=0, zorder=1)
        for price in ({lo, hi} if hi > lo else {lo}):
            ax.plot([-1.0, x_end], [price, price], color=color,
                    linewidth=1.45, linestyle=(0, (5, 3)), zorder=2)
        zones.append((zone_mid(lo, hi), color, kind, label, note, slot))

    for slot, zone in enumerate(sorted(stock["res"], key=lambda z: -zone_mid(z[0], z[1]))):
        draw_zone(zone[0], zone[1], "저항", zone[2], zone[3], slot)
    for slot, zone in enumerate(sorted(stock["sup"], key=lambda z: -zone_mid(z[0], z[1]))):
        draw_zone(zone[0], zone[1], "지지", zone[2], zone[3], slot)

    hi = max([r["h"] for r in show] + [z[1] for z in stock["res"]])
    lo = min([r["l"] for r in show] + [z[0] for z in stock["sup"]])
    pad_top = (hi - lo) * 0.10
    y0, y1 = lo - (hi - lo) * 0.05, hi + pad_top
    ax.set_ylim(y0, y1)
    ax.set_xlim(-1.0, x_end)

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
    fig.text(0.098, 0.952, "%s (%s) · %s" % (stock["name"], stock["code"], stock["market"]),
             fontsize=18.4, color=NAVY)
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


# ---------------------------------------------------------------------------
# ② 간밤 미장 요약 인포그래픽
# ---------------------------------------------------------------------------

def draw_us_summary():
    fig = plt.figure(figsize=(13.6, 7.6), dpi=130)
    gs = fig.add_gridspec(1, 3, width_ratios=[1.0, 1.28, 1.28], wspace=0.62,
                          left=0.092, right=0.985, top=0.80, bottom=0.13)

    fig.text(0.092, 0.945, "간밤 뉴욕 — 반도체는 멈췄고, 시장은 넓게 올랐다",
             fontsize=19, color=NAVY)
    fig.text(0.092, 0.905,
             "2026년 12월 18일(현지) 정규장 마감 · 다우 49,574.63 · S&P500 7,301.33 · 나스닥 24,888.18 · 필라델피아 반도체 10,194.41",
             fontsize=11.2, color="#6b7280")

    for col, (title, items) in enumerate((
        ("지수 — 3대 지수 사흘 연속 상승", US_INDICES),
        ("S&P500 11개 업종 — 전부 상승", US_SECTORS),
        ("그날의 두 갈래 — 메모리 vs 보안·소비", US_SPLIT),
    )):
        ax = fig.add_subplot(gs[0, col])
        names = [n for n, _ in items][::-1]
        vals = [v for _, v in items][::-1]
        colors = [UP if v >= 0 else DOWN for v in vals]
        y = list(range(len(vals)))
        ax.barh(y, vals, color=colors, height=0.62, zorder=3)
        ax.set_yticks(y)
        ax.set_yticklabels(names, fontsize=10.4, color=INK)
        ax.axvline(0, color="#9aa3ad", linewidth=1.0, zorder=4)
        for yi, v in zip(y, vals):
            if abs(v) >= 3.4:
                ax.text(v / 2.0, yi, "%+.2f%%" % v, va="center", ha="center",
                        fontsize=10.2, color="white", zorder=5)
            else:
                off = 0.20 if abs(v) < 1.2 else 0.42
                ax.text(v + (off if v >= 0 else -off), yi, "%+.2f%%" % v, va="center",
                        ha="left" if v >= 0 else "right",
                        fontsize=10.2, color=UP if v >= 0 else DOWN, zorder=5)
        lo, hi = min(vals), max(vals)
        if lo >= 0:
            xmin, xmax = -0.32, hi * 1.35 + 0.45
        elif hi <= 0:
            xmin, xmax = lo * 1.35 - 0.45, 0.32
        else:
            xmin, xmax = lo * 1.28, hi * 1.30
        ax.set_xlim(xmin, xmax)
        ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
        ax.tick_params(axis="x", colors="#6b7280", labelsize=9.8, length=0)
        ax.tick_params(axis="y", length=0)
        ax.set_title(title, fontsize=12.4, color="#0e2a47", loc="left", pad=10)
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: "%+.0f%%" % v))

    fig.text(0.092, 0.056,
             "VIX 17.39(−14.7%) · 미 10년물 4.98% · 달러인덱스 106.44 · WTI 81.25달러·브렌트 90.02달러 · 원/달러 1,343원 안팎 · 동시만기·S&P500·나스닥100 리밸런싱(12/21 적용)",
             fontsize=10.3, color=INK)
    fig.text(0.092, 0.024,
             "자료: 연합뉴스·이데일리·뉴스핌·Reuters·Yahoo Finance 정규장 종가 · 등락률은 12/17 종가 대비 · 매수·매도 의견 없음.",
             fontsize=9.6, color="#8a939d")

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
    if args.refetch:
        for t in ["MU", "NVDA", "CRWD"]:
            fetch(t)
    for s in STOCKS:
        draw(s)
    draw_us_summary()


if __name__ == "__main__":
    main()
