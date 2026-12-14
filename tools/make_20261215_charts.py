#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — 2026-12-15(화) 장전 리포트용 차트 생성기

1) 간밤 미국 증시 요약 인포그래픽 1장
   — ① 지수 ② 반도체·기술 ③ 오라클 FY27 2분기 ④ 코스피200 야간선물(796.80 → 771.80)
2) 종목 일봉 3장 (지지·저항·이동평균) — 유수홀딩스(000700)·안랩(053800)·파수AI(150900)
   데이터: 네이버 금융 일별 시세 API (data/naver-<코드>.json 캐시)

  ※ 유수홀딩스 12/11 봉은 네이버 일별 값(종가 6,500)에 시간외가 섞여 있어
    정규장 값(시 6,300·고 6,300·저 6,210·종 6,300)으로 덮어쓴다. 여러 보도가
    12/11 정규장 종가를 6,300원으로 적었고, 12/14 상한가 8,190원도 6,300×1.3이다.

  python3 tools/make_20261215_charts.py
"""

import argparse
import json
import os
import time
import urllib.request
from datetime import datetime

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

DATE_TAG = "2026-12-15-pre"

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
        "code": "000700",
        "name": "유수홀딩스",
        "market": "코스피",
        "start": "2026-06-01",
        "pad": 0.05,
        "chg": 30.00,
        "res": [],
        "sup": [
            (6300, 6556, "6,300~6,556", "12/11 종가·이평선"),
            (5000, 5100, "5,000~5,100", "1년 저가대"),
        ],
        "last": {"o": 8190, "h": 8190, "l": 8190, "c": 8190, "v": 111856},
        "note": "12/14 상한가 8,190원",
        "fix": {"20261211": {"o": 6300, "h": 6300, "l": 6210, "c": 6300, "v": 9423}},
    },
    {
        "code": "053800",
        "name": "안랩",
        "market": "코스닥",
        "start": "2026-09-01",
        "pad": 0.12,
        "chg": 23.95,
        "res": [
            (279000, 279000, "279,000", "12/14 장중 고가(52주 최고)"),
        ],
        "sup": [
            (215000, 215000, "215,000", "12/11 종가"),
            (200000, 203500, "200,000~203,500", "12/11 저가·시가"),
            (165760, 165760, "165,760", "20일선"),
        ],
        "last": {"o": 216500, "h": 279000, "l": 216000, "c": 266500, "v": 1206954},
        "note": "12/14 종가 266,500원",
    },
    {
        "code": "150900",
        "name": "파수AI",
        "market": "코스닥",
        "start": "2026-09-01",
        "pad": 0.13,
        "chg": 26.56,
        "res": [
            (12800, 12800, "12,800", "12/14 장중 고가(52주 최고)"),
        ],
        "sup": [
            (9940, 9940, "9,940", "12/11 종가"),
            (8322, 8322, "8,322", "20일선"),
            (5649, 5649, "5,649", "60일선"),
        ],
        "last": {"o": 9990, "h": 12800, "l": 9990, "c": 12580, "v": 1845813},
        "note": "12/14 종가 12,580원",
    },
]

US_INDICES = [
    ("러셀 2000", -0.67),
    ("나스닥 종합", -1.18),
    ("나스닥100", -1.37),
    ("S&P 500", -1.15),
    ("다우존스", -1.01),
    ("필라델피아 반도체", -3.07),
]

US_CHIPS = [
    ("테슬라 TSLA", 3.84),
    ("시스코 CSCO", 1.22),
    ("마이크론 MU", -2.26),
    ("TSMC ADR", -2.35),
    ("AMD", -2.80),
    ("엔비디아 NVDA", -3.07),
    ("ASML ADR", -3.16),
    ("SK하이닉스 ADR", -3.66),
    ("퀄컴 QCOM", -4.69),
    ("인텔 INTC", -5.11),
]

ORACLE_STATS = [
    ("매출", "221억 달러", "+38% · 예상 213억", UP),
    ("클라우드 매출", "143억 달러", "+80% · 예상 134억", UP),
    ("클라우드 인프라", "100억 달러", "+146%", UP),
    ("수주잔고 RPO", "6,380억 달러", "전분기 6,640억 (−4%)", DOWN),
    ("조정 EPS", "2.04달러", "예상 1.89달러", UP),
    ("발표 뒤 시간외", "+3.75%", "정규장 마감 뒤", UP),
]


def naver(sym, start="20251201", end="20261215", refetch=False):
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
        if h <= 0 or v <= 0:  # 체결이 없는 구간(무거래)은 봉을 그리지 않는다
            continue
        rows.append({"date": d, "o": o, "h": h, "l": l, "c": c, "v": v, "key": r[0]})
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
    rows = naver(stock["code"])
    fix = stock.get("fix") or {}
    for r in rows:
        if r["key"] in fix:
            r.update(fix[r["key"]])
    last_row = rows[-1]
    last_row.update(stock["last"])
    closes = [r["c"] for r in rows]
    ma = {n: moving_average(closes, n) for n in (20, 60, 120)}
    print(
        "%s(%s) MA20=%s MA60=%s MA120=%s"
        % (
            stock["name"],
            stock["code"],
            "%.0f" % ma[20][-1] if ma[20][-1] else "n/a",
            "%.0f" % ma[60][-1] if ma[60][-1] else "n/a",
            "%.0f" % ma[120][-1] if ma[120][-1] else "n/a",
        )
    )

    start = stock.get("start", "2026-09-01")
    idx = [i for i, r in enumerate(rows) if r["date"].isoformat() >= start]
    first = idx[0]
    show = rows[first:]
    n = len(show)
    x = list(range(n))

    fig = plt.figure(figsize=(10.0, 6.8), dpi=130)
    gs = fig.add_gridspec(
        2, 1, height_ratios=[3.3, 1], hspace=0.07,
        left=0.098, right=0.712, top=0.842, bottom=0.088,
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
        # 시·고·저·종가가 모두 같은 봉(상한가 직행)은 봉이 보이지 않아 전일 종가에서 잇는다.
        if r["h"] - r["l"] <= 0 and i > 0:
            pc = show[i - 1]["c"]
            ax.vlines(i, min(pc, r["c"]), max(pc, r["c"]), color=color,
                      linewidth=1.2, alpha=0.45, zorder=3)
        axv.bar(i, r["v"], width=0.62, color=color, alpha=0.72,
                edgecolor="none", zorder=3)

    x_end = n + 2.6

    close = show[-1]["c"]
    if not stock["res"]:
        ax.plot([-1.0, x_end], [close, close], color=RES,
                linewidth=1.45, linestyle=(0, (5, 3)), zorder=2)
        ax.annotate(
            "신고가 %s · 저항 없음" % "{:,.0f}".format(close),
            xy=(1.0, close), xycoords=("axes fraction", "data"),
            xytext=(7, 16), textcoords="offset points",
            va="center", ha="left", fontsize=11.4, color=RES, zorder=6,
            linespacing=1.42, annotation_clip=False,
            bbox=dict(boxstyle="round,pad=0.30", fc="white", ec=RES,
                      lw=0.8, alpha=0.97),
        )

    hi = max([r["h"] for r in show] + [z[1] for z in stock["res"]])
    lo = min([r["l"] for r in show] + [z[0] for z in stock["sup"]])
    pad_top = (hi - lo) * stock.get("pad", 0.10)
    y_bottom = lo - (hi - lo) * 0.05
    y_top = hi + pad_top
    ax.set_ylim(y_bottom, y_top)
    ax.set_xlim(-1.0, x_end)

    # 이동평균은 축 안에 들어오는 구간만 잇는다(이력이 짧은 종목은 선이 없다).
    ma_handles = []
    for days, color, label in ((20, MA20, "20일선"), (60, MA60, "60일선"), (120, MA120, "120일선")):
        series = ma[days]
        ys = [series[first + i] for i in x]
        pts = [(i, y) for i, y in zip(x, ys)
               if y is not None and y_bottom <= y <= y_top]
        if len(pts) < 2:
            continue
        ax.plot([p[0] for p in pts], [p[1] for p in pts],
                color=color, linewidth=1.7, zorder=4, solid_capstyle="round")
        ma_handles.append(Line2D([0], [0], color=color, lw=1.5, label=label))

    def draw_zone(zlo, zhi, kind):
        co = RES if kind == "저항" else SUP
        if zhi > zlo:
            ax.fill_between([-1.0, x_end], zlo, zhi, color=co,
                            alpha=0.075, linewidth=0, zorder=1)
        for price in ({zlo, zhi} if zhi > zlo else {zlo}):
            ax.plot([-1.0, x_end], [price, price], color=co,
                    linewidth=1.45, linestyle=(0, (5, 3)), zorder=2)

    zones = [(z[0], z[1], "저항", z[2], z[3]) for z in stock["res"]] + [
        (z[0], z[1], "지지", z[2], z[3]) for z in stock["sup"]]
    for z in zones:
        draw_zone(z[0], z[1], z[2])

    # 라벨이 겹치지 않도록 화면 픽셀 기준으로 위에서부터 최소 간격을 강제한다.
    fig.canvas.draw()
    bbox = ax.get_window_extent()
    px_per_unit = bbox.height / (y_top - y_bottom)
    gap_px = 34.0
    anchors = []
    for z in zones:
        anchors.append({"z": z, "y": (z[0] + z[1]) / 2.0})
    anchors.sort(key=lambda a: -a["y"])
    prev_px = None
    for a in anchors:
        px = (a["y"] - y_bottom) * px_per_unit
        if prev_px is not None and prev_px - px < gap_px:
            px = prev_px - gap_px
        a["px"] = px
        prev_px = px
    for a in anchors:
        y = y_bottom + a["px"] / px_per_unit
        y = min(max(y, y_bottom + (y_top - y_bottom) * 0.02),
                y_top - (y_top - y_bottom) * 0.02)
        kind, label, note = a["z"][2], a["z"][3], a["z"][4]
        co = RES if kind == "저항" else SUP
        ax.annotate(
            "%s %s · %s" % (kind, label, note),
            xy=(1.0, y), xycoords=("axes fraction", "data"),
            xytext=(7, 0), textcoords="offset points",
            va="center", ha="left", fontsize=10.4, color=co, zorder=6,
            linespacing=1.42, annotation_clip=False,
            bbox=dict(boxstyle="round,pad=0.30", fc="white", ec=co,
                      lw=0.8, alpha=0.97),
        )

    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: "{:,.0f}".format(v)))
    ax.set_ylabel("주가", color="#6b7280", fontsize=11)
    ax.yaxis.set_label_coords(-0.105, 0.5)
    ax.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors="#6b7280", labelsize=11.2, length=0)
    plt.setp(ax.get_xticklabels(), visible=False)

    axv.set_ylabel("거래량(만주)", color="#6b7280", fontsize=11)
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
    chg = stock.get("chg")
    fig.text(
        0.098, 0.952, "%s (%s) · %s" % (stock["name"], stock["code"], stock["market"]),
        fontsize=18.4, color=NAVY,
    )
    fig.text(
        0.098, 0.908,
        "일봉 %s~%s · %d거래일 · %s 정규장 종가 %s원 (%+.2f%%) · 거래량 %s만주 · 20일선 %s원"
        % (
            show[0]["date"].strftime("%Y.%m.%d"),
            last["date"].strftime("%m.%d"),
            n,
            last["date"].strftime("%m/%d"),
            "{:,.0f}".format(last["c"]),
            chg,
            "{:,.0f}".format(last["v"] / 1e4),
            "{:,.0f}".format(ma[20][-1]),
        ),
        fontsize=11.4, color="#6b7280",
    )

    handles = ma_handles + [
        Line2D([0], [0], color=RES, lw=1.3, ls=(0, (5, 3)), label="저항 가격대"),
        Line2D([0], [0], color=SUP, lw=1.3, ls=(0, (5, 3)), label="지지 가격대"),
        Line2D([0], [0], color=UP, lw=5, label="상승"),
        Line2D([0], [0], color=DOWN, lw=5, label="하락"),
    ]
    fig.legend(
        handles=handles, loc="lower left", bbox_to_anchor=(0.094, 0.856),
        ncol=len(handles), frameon=False, fontsize=11.4, handlelength=2.0,
        columnspacing=1.4, handletextpad=0.6,
    )

    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, "%s-%s.png" % (DATE_TAG, stock["code"]))
    fig.savefig(out, facecolor="white", dpi=130)
    plt.close(fig)
    print("saved", os.path.relpath(out, ROOT))


def draw_us_summary():
    fig = plt.figure(figsize=(13.2, 7.8), dpi=130)
    gs = fig.add_gridspec(2, 2, width_ratios=[1.0, 1.16], height_ratios=[1.0, 1.0],
                          wspace=0.52, hspace=0.42,
                          left=0.098, right=0.982, top=0.795, bottom=0.115)

    fig.text(0.098, 0.945, "간밤 뉴욕 — 지수는 1%를 잃고 반도체는 3.07%를 잃었다",
             fontsize=19, color=NAVY)
    fig.text(0.098, 0.905,
             "2026년 12월 14일(현지) 정규장 마감 · 다우 48,499.55 · S&P500 6,984.58 · 나스닥 23,308.75 · 필라델피아 반도체 8,886.08 · VIX 24.23",
             fontsize=11.2, color="#6b7280")

    # ① 지수
    ax = fig.add_subplot(gs[0, 0])
    names = [n for n, _ in US_INDICES][::-1]
    vals = [v for _, v in US_INDICES][::-1]
    colors = [UP if v >= 0 else DOWN for v in vals]
    y = list(range(len(vals)))
    ax.barh(y, vals, color=colors, height=0.62, zorder=3)
    ax.set_yticks(y)
    ax.set_yticklabels(names, fontsize=10.4, color=INK)
    ax.axvline(0, color="#9aa3ad", linewidth=1.0, zorder=4)
    for yi, v in zip(y, vals):
        if abs(v) >= 2.2:
            ax.text(v / 2.0, yi, "%+.2f%%" % v, va="center", ha="center",
                    fontsize=10.0, color="white", zorder=5)
        else:
            off = 0.10 if v >= 0 else -0.10
            ax.text(v + off, yi, "%+.2f%%" % v, va="center",
                    ha="left" if v >= 0 else "right",
                    fontsize=10.0, color=UP if v >= 0 else DOWN, zorder=5)
    ax.set_xlim(-3.9, 0.9)
    ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(axis="x", colors="#6b7280", labelsize=9.8, length=0)
    ax.tick_params(axis="y", length=0)
    ax.set_title("① 주요 지수 (등락률)", fontsize=12.6, color=NAVY, loc="left", pad=10)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: "0%" if v == 0 else "%+.0f%%" % v))

    # ② 반도체·기술
    ax = fig.add_subplot(gs[0, 1])
    names = [n for n, _ in US_CHIPS][::-1]
    vals = [v for _, v in US_CHIPS][::-1]
    colors = [UP if v >= 0 else DOWN for v in vals]
    y = list(range(len(vals)))
    ax.barh(y, vals, color=colors, height=0.62, zorder=3)
    ax.set_yticks(y)
    ax.set_yticklabels(names, fontsize=10.0, color=INK)
    ax.axvline(0, color="#9aa3ad", linewidth=1.0, zorder=4)
    for yi, v in zip(y, vals):
        if abs(v) >= 2.6:
            ax.text(v / 2.0, yi, "%+.2f%%" % v, va="center", ha="center",
                    fontsize=9.8, color="white", zorder=5)
        else:
            off = 0.14 if v >= 0 else -0.14
            ax.text(v + off, yi, "%+.2f%%" % v, va="center",
                    ha="left" if v >= 0 else "right",
                    fontsize=9.8, color=UP if v >= 0 else DOWN, zorder=5)
    ax.set_xlim(-7.2, 5.5)
    ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(axis="x", colors="#6b7280", labelsize=9.8, length=0)
    ax.tick_params(axis="y", length=0)
    ax.set_title("② 반도체·기술 개별 (엔비디아 123.60달러 · 19개월 최저)",
                 fontsize=12.6, color=NAVY, loc="left", pad=10)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: "%+.0f%%" % v))

    # ③ 오라클 FY27 2분기
    ax = fig.add_subplot(gs[1, 0])
    ax.axis("off")
    ax.set_title("③ 오라클 FY27 2분기 (12/14 장 마감 뒤 발표)",
                 fontsize=12.6, color=NAVY, loc="left", pad=10)
    for i, (label, value, note, co) in enumerate(ORACLE_STATS):
        col, row = i % 2, i // 2
        x0 = col * 0.50
        y0 = 0.72 - row * 0.28
        ax.add_patch(plt.Rectangle((x0 + 0.005, y0), 0.482, 0.225,
                                   transform=ax.transAxes, facecolor="#f7f5f0",
                                   edgecolor=GRID, linewidth=0.8, zorder=1))
        ax.text(x0 + 0.022, y0 + 0.176, label, transform=ax.transAxes,
                fontsize=9.6, color="#6b7280", zorder=2)
        ax.text(x0 + 0.022, y0 + 0.098, value, transform=ax.transAxes,
                fontsize=13.0, color=co, zorder=2)
        ax.text(x0 + 0.022, y0 + 0.028, note, transform=ax.transAxes,
                fontsize=8.6, color=INK, zorder=2)

    # ④ 야간선물
    ax = fig.add_subplot(gs[1, 1])
    ax.set_title("④ 코스피200 야간선물 — 796.80까지 갔다가 771.80으로 마감",
                 fontsize=12.6, color=NAVY, loc="left", pad=10)
    ax.set_xlim(-0.65, 1.95)
    ax.set_ylim(768, 800)
    ax.plot([0.35, 0.35], [771.80, 796.80], color="#c9c2b4", linewidth=7.0,
            solid_capstyle="round", zorder=2)
    ax.axhline(779.15, color="#9aa3ad", linewidth=1.3, linestyle=(0, (4, 3)), zorder=3)
    ax.scatter([0.35], [778.15], s=70, color=INK, zorder=5)
    ax.scatter([0.35], [796.80], s=70, color=UP, zorder=5)
    ax.scatter([0.35], [771.80], s=90, marker="s", color=DOWN, zorder=5)
    ax.annotate("야간 시가 778.15", xy=(0.33, 778.15), xytext=(0.28, 773.8),
                va="center", ha="right", fontsize=10.2, color=INK, zorder=6,
                arrowprops=dict(arrowstyle="-", color="#9aa3ad", lw=1.0,
                                connectionstyle="arc3,rad=0"))
    ax.annotate("주간 종가 779.15", xy=(0.40, 779.15), xytext=(0.80, 786.2),
                va="center", ha="left", fontsize=10.2, color="#6b7280", zorder=6,
                arrowprops=dict(arrowstyle="-", color="#9aa3ad", lw=1.0,
                                connectionstyle="arc3,rad=0"))
    ax.text(0.42, 796.80, "야간 고가 796.80", va="center", ha="left",
            fontsize=10.2, color=UP, zorder=6)
    ax.text(0.42, 771.80, "야간 마감 771.80 (−0.94%)", va="center", ha="left",
            fontsize=10.2, color=DOWN, zorder=6)
    ax.set_xticks([])
    ax.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    for side in ("top", "right", "left", "bottom"):
        ax.spines[side].set_visible(False)
    ax.tick_params(axis="y", colors="#6b7280", labelsize=9.8, length=0)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: "{:,.0f}".format(v)))

    fig.text(0.098, 0.066,
             "오늘 개장 전 · 코스피200 야간선물 771.80 (12/15 06:00 마감 · 21,883계약) · 원/달러 1,324.4원 · 미 10년물 4.88% · 달러인덱스 105.92",
             fontsize=10.2, color=INK)
    fig.text(0.098, 0.038,
             "WTI 77.39달러 (+0.25%) · 브렌트 84.85달러 (+0.09%) · VIX 24.23 (+4.22%) · 국내 개장 09:00, 오라클 콘퍼런스콜 07:00",
             fontsize=10.2, color=INK)
    fig.text(0.098, 0.010,
             "자료: 야후 파이낸스 일봉·오라클 IR·한국거래소 야간시장·네이버금융 · 등락률은 12/11 종가 대비. 매수·매도 의견 없음.",
             fontsize=9.4, color="#8a939d")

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
    draw_us_summary()


if __name__ == "__main__":
    main()
