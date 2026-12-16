#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — 2026-12-17(목) 장전 리포트용 차트 생성기

1) 간밤 미국 증시 요약 인포그래픽 1장
   — ① 지수 ② 반도체 개별 ③ 개장 전 숫자 ④ 코스피200 야간선물(765.40 → 793.75 → 791.25)
2) 종목 일봉 3장 (지지·저항·이동평균)
   — 영광와이케이엠씨(345290)·한국피아이엠(448900)·퓨런티어(370090)
   데이터: 네이버 금융 모바일 일별 API (data/m-<코드>.json 캐시)

  ※ 네이버 일별 값에는 시간외 단일가가 섞여 있어, 확인된 정규장 값으로 덮어쓴다.
    영광와이케이엠씨 12/15 7,320원(기준가) → 12/16 상한가 9,510원
    한국피아이엠 12/15 85,500원·12/16 102,800원(시 84,400·고 106,200·저 81,900)
    퓨런티어 12/15 4,670원 → 12/16 상한가 6,070원

  python3 tools/make_20261217_charts.py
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

DATE_TAG = "2026-12-17-pre"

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
        "code": "345290",
        "name": "영광와이케이엠씨",
        "market": "코스닥",
        "start": "2026-11-17",
        "pad": 0.05,
        "chg": 29.92,
        "res": [
            (11000, 11000, "11,000", "공모가"),
        ],
        "sup": [
            (7210, 7400, "7,210~7,400", "12/16 저가·시가"),
            (5740, 5740, "5,740", "11/26 저가"),
        ],
        "last": {"o": 7400, "h": 9510, "l": 7210, "c": 9510, "v": 12325408},
        "note": "12/16 상한가 9,510원",
        "sub": "상장일(11/16) 시초가 16,170원·고가 16,500원은 차트 범위 밖",
        "fix": {"2026-12-15": {"c": 7320}},
    },
    {
        "code": "448900",
        "name": "한국피아이엠",
        "market": "코스닥",
        "start": "2026-06-01",
        "pad": 0.05,
        "chg": 20.23,
        "res": [
            (106200, 111100, "106,200~111,100", "12/16 고가·상한가"),
        ],
        "sup": [
            (81900, 85500, "81,900~85,500", "12/16 저가·12/15 종가"),
            (61970, 61970, "61,970", "20일선"),
        ],
        "last": {"o": 84400, "h": 106200, "l": 81900, "c": 102800, "v": 1427291},
        "note": "12/16 종가 102,800원",
        "fix": {
            "2026-12-15": {"c": 85500},
            "2026-12-16": {"o": 84400, "h": 106200, "l": 81900, "c": 102800},
        },
    },
    {
        "code": "370090",
        "name": "퓨런티어",
        "market": "코스닥",
        "start": "2026-06-01",
        "pad": 0.08,
        "chg": 29.98,
        "res": [
            (6330, 6470, "6,330~6,470", "9~10월 고가대"),
        ],
        "sup": [
            (4670, 4700, "4,670~4,700", "12/16 시가·저가"),
            (4415, 4415, "4,415", "20일선"),
            (3600, 3600, "3,600", "11/23 저가"),
        ],
        "last": {"o": 4700, "h": 6070, "l": 4700, "c": 6070, "v": 1394469},
        "note": "12/16 상한가 6,070원",
        "fix": {"2026-12-15": {"c": 4670}},
    },
]

US_INDICES = [
    ("VIX", -6.42),
    ("필라델피아 반도체", 5.99),
    ("나스닥100", 2.04),
    ("나스닥 종합", 1.48),
    ("S&P 500", 1.17),
    ("다우존스", 0.43),
]

US_CHIPS = [
    ("AMD", 9.30),
    ("ARM", 9.17),
    ("램리서치 LRCX", 7.94),
    ("마이크론 MU", 7.87),
    ("퀄컴 QCOM", 7.69),
    ("ASML ADR", 4.52),
    ("엔비디아 NVDA", 3.41),
    ("브로드컴 AVGO", 3.07),
]

PRE_NUMBERS = [
    ("코스피200 야간선물", "791.25", "+3.37% · 06:00 마감", UP),
    ("원/달러", "1,355원", "12/16 종가 1,350.0원", UP),
    ("미 10년물", "4.89%", "+5bp", DOWN),
    ("달러인덱스", "106.59", "+0.82% · 장중 106.65", DOWN),
    ("WTI", "78.34달러", "+2.97%", UP),
    ("금", "3,677.4달러", "−1.62%", UP),
]


def num(x):
    if isinstance(x, (int, float)):
        return int(x)
    return int(str(x).replace(",", ""))


def naver(sym, refetch=False):
    path = os.path.join(DATA_DIR, "m-%s.json" % sym)
    if refetch or not os.path.exists(path):
        out = []
        for page in range(1, 9):
            url = "https://m.stock.naver.com/api/stock/%s/price?pageSize=60&page=%d" % (sym, page)
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            d = json.loads(urllib.request.urlopen(req, timeout=30).read().decode("utf-8"))
            if not d:
                break
            out += d
            time.sleep(0.3)
        rows = [
            {
                "d": r["localTradedAt"],
                "o": num(r["openPrice"]),
                "h": num(r["highPrice"]),
                "l": num(r["lowPrice"]),
                "c": num(r["closePrice"]),
                "v": num(r["accumulatedTradingVolume"]),
            }
            for r in out
        ]
        rows.sort(key=lambda x: x["d"])
        with open(path, "w") as f:
            json.dump(rows, f)
    with open(path) as f:
        rows = json.load(f)
    out_rows = []
    for r in rows:
        if r["h"] <= 0 or r["v"] <= 0:  # 체결이 없는 구간(무거래)은 봉을 그리지 않는다
            continue
        out_rows.append(
            {
                "date": datetime.strptime(r["d"], "%Y-%m-%d").date(),
                "o": r["o"],
                "h": r["h"],
                "l": r["l"],
                "c": r["c"],
                "v": r["v"],
            }
        )
    return out_rows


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
    for r in rows:
        key = r["date"].isoformat()
        if key in stock.get("fix", {}):
            r.update(stock["fix"][key])
    rows[-1].update(stock["last"])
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
        left=0.098, right=0.665, top=0.842, bottom=0.088,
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
    gap_px = 43.0
    anchors = [{"z": z, "y": (z[0] + z[1]) / 2.0} for z in zones]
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
    ma20_txt = "{:,.0f}".format(ma[20][-1]) if ma[20][-1] else "—"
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
            ma20_txt,
        ),
        fontsize=11.4, color="#6b7280",
    )
    if stock.get("sub"):
        fig.text(0.098, 0.030, stock["sub"], fontsize=10.2, color="#8a939d")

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
    gs = fig.add_gridspec(2, 2, width_ratios=[1.0, 1.12], height_ratios=[1.0, 1.0],
                          wspace=0.50, hspace=0.42,
                          left=0.115, right=0.978, top=0.792, bottom=0.118)

    fig.text(0.098, 0.945, "간밤 뉴욕 — 반도체 30종목이 모두 올랐고, 달러는 21개월 최고로 갔다",
             fontsize=18.6, color=NAVY)
    fig.text(0.098, 0.905,
             "2026년 12월 16일(현지) 정규장 마감 · 다우 47,916.42 · S&P500 6,974.08 · 나스닥 23,448.50 · 필라델피아 반도체 9,369.85 · 마이크론 801.79달러",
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
        if abs(v) >= 1.6:
            ax.text(v / 2.0, yi, "%+.2f%%" % v, va="center", ha="center",
                    fontsize=10.0, color="white", zorder=5)
        else:
            ax.text(v + (0.12 if v >= 0 else -0.12), yi, "%+.2f%%" % v, va="center",
                    ha="left" if v >= 0 else "right",
                    fontsize=10.0, color=UP if v >= 0 else DOWN, zorder=5)
    ax.set_xlim(-7.6, 7.6)
    ax.set_xticks([-6, -3, 0, 3, 6])
    ax.set_xticklabels(["−6%", "−3%", "0%", "+3%", "+6%"])
    ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(axis="x", colors="#6b7280", labelsize=9.8, length=0)
    ax.tick_params(axis="y", length=0)
    ax.set_title("① 주요 지수 (등락률) — VIX −6.42%, 공포가 줄었다", fontsize=12.6,
                 color=NAVY, loc="left", pad=10)

    # ② 반도체 개별
    ax = fig.add_subplot(gs[0, 1])
    names = [n for n, _ in US_CHIPS][::-1]
    vals = [v for _, v in US_CHIPS][::-1]
    y = list(range(len(vals)))
    ax.barh(y, vals, color=UP, height=0.62, zorder=3)
    ax.set_yticks(y)
    ax.set_yticklabels(names, fontsize=9.6, color=INK)
    ax.axvline(0, color="#9aa3ad", linewidth=1.0, zorder=4)
    for yi, v in zip(y, vals):
        ax.text(v + 0.22, yi, "%+.2f%%" % v, va="center", ha="left",
                fontsize=9.8, color=UP, zorder=5)
    ax.set_xlim(0, 11.4)
    ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(axis="x", colors="#6b7280", labelsize=9.8, length=0)
    ax.tick_params(axis="y", length=0)
    ax.set_title("② 반도체 개별 — 애플·마이크론 85억 달러 계약", fontsize=12.6,
                 color=NAVY, loc="left", pad=10)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: "%+.0f%%" % v))

    # ③ 개장 전 숫자
    ax = fig.add_subplot(gs[1, 0])
    ax.axis("off")
    ax.set_title("③ 개장 전 숫자 (12/17 07시 무렵)", fontsize=12.6, color=NAVY,
                 loc="left", pad=10)
    for i, (label, value, note, co) in enumerate(PRE_NUMBERS):
        col, row = i % 2, i // 2
        x0 = col * 0.50
        y0 = 0.70 - row * 0.33
        ax.add_patch(plt.Rectangle((x0 + 0.005, y0), 0.482, 0.275,
                                   transform=ax.transAxes, facecolor="#f7f5f0",
                                   edgecolor=GRID, linewidth=0.8, zorder=1))
        ax.text(x0 + 0.022, y0 + 0.214, label, transform=ax.transAxes,
                fontsize=9.6, color="#6b7280", zorder=2)
        ax.text(x0 + 0.022, y0 + 0.118, value, transform=ax.transAxes,
                fontsize=13.0, color=INK, zorder=2)
        ax.text(x0 + 0.022, y0 + 0.038, note, transform=ax.transAxes,
                fontsize=8.4, color=co, zorder=2)

    # ④ 야간선물
    ax = fig.add_subplot(gs[1, 1])
    ax.set_title("④ 코스피200 야간선물 — 764.00에서 793.75까지, 791.25 마감",
                 fontsize=12.6, color=NAVY, loc="left", pad=10)
    ax.set_xlim(-1.95, 2.75)
    ax.set_ylim(758.5, 799.5)
    ax.plot([0.35, 0.35], [764.00, 793.75], color="#c9c2b4", linewidth=12.0,
            solid_capstyle="round", zorder=2)
    ax.plot([0.35, 2.5], [765.45, 765.45], color="#9aa3ad", linewidth=1.3,
            linestyle=(0, (4, 3)), zorder=3)
    ax.scatter([0.35], [765.40], s=70, color=INK, zorder=5)
    ax.scatter([0.35], [793.75], s=70, color=UP, zorder=5)
    ax.scatter([0.35], [791.25], s=110, marker="s", color=UP, zorder=6)
    ax.scatter([0.35], [764.00], s=70, color=DOWN, zorder=5)
    ax.text(-0.02, 764.00, "야간 저가 764.00", va="center", ha="right",
            fontsize=10.4, color=DOWN, zorder=6)
    ax.text(0.72, 794.4, "야간 고가 793.75", va="center", ha="left",
            fontsize=10.4, color=UP, zorder=6)
    ax.text(0.72, 789.6, "야간 마감 791.25 (+3.37%)", va="center", ha="left",
            fontsize=10.4, color=UP, zorder=6)
    ax.text(2.50, 767.6, "주간 종가 765.45 · 야간 시가 765.40", va="center", ha="right",
            fontsize=9.8, color="#6b7280", zorder=6)
    ax.set_xticks([])
    ax.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    for side in ("top", "right", "left", "bottom"):
        ax.spines[side].set_visible(False)
    ax.tick_params(axis="y", colors="#6b7280", labelsize=9.8, length=0)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: "{:,.0f}".format(v)))

    fig.text(0.098, 0.068,
             "오늘 개장 전 · 코스피200 야간선물 791.25 (12/17 06:00 마감 · 시가 765.40·고 793.75·저 764.00·27,512계약) · 원/달러 1,355원 · 미 10년물 4.89% · 달러인덱스 106.59",
             fontsize=10.2, color=INK)
    fig.text(0.098, 0.040,
             "미 11월 소매판매 0.0%(예상 부합)·통제집단 +0.7% · 산업생산 −0.1% · S&P글로벌 12월 종합 PMI 51.3(9개월 최저) · 마이크론 12/18 06:30 실적 · 국내 개장 09:00",
             fontsize=10.2, color=INK)
    fig.text(0.098, 0.012,
             "자료: 야후 파이낸스·한국거래소 야간시장·네이버금융·연합뉴스 · 등락률은 12/15 종가 대비. 매수·매도 의견 없음.",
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
