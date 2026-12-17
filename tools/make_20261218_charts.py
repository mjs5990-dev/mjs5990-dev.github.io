#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — 2026-12-18(금) 장전 리포트용 차트 생성기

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

DATE_TAG = "2026-12-18-pre"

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
        "code": "053800",
        "name": "안랩",
        "market": "코스닥",
        "start": "2026-09-01",
        "pad": 0.05,
        "chg": 25.71,
        "res": [
            (309500, 309500, "309,500", "12/17 고가·52주 최고"),
        ],
        "sup": [
            (241500, 245000, "241,500~245,000", "12/17 저가·12/16 종가"),
            (191020, 191020, "191,020", "20일선"),
        ],
        "fix": {
            "2026-12-17": {"h": 309500, "c": 308000},
        },
        "sub": "12/17은 투자경고 해제 첫날 · 12/18 투자경고 지정예고(투자주의 1일)·재지정 예고 최초 판단일",
    },
    {
        "code": "0091L0",
        "name": "엔키화이트햇",
        "market": "코스닥",
        "start": "2026-12-11",
        "pad": 0.12,
        "chg": 23.34,
        "res": [
            (84100, 84100, "84,100", "12/17 고가=상한가"),
            (88400, 89000, "88,400~89,000", "12/15~16 고가"),
        ],
        "sup": [
            (64700, 64800, "64,700~64,800", "12/16 종가·12/17 저가"),
            (55100, 55100, "55,100", "12/11 상장일 종가"),
        ],
        "fix": {
            "2026-12-16": {"c": 64700},
            "2026-12-17": {"c": 79800, "v": 12880000},
        },
        "sub": "상장 5거래일(12/11~12/17) · 20·60·120일선 없음(5일선만) · 12/18 투자경고 지정예고(투자주의 1일)",
    },
    {
        "code": "033240",
        "name": "자화전자",
        "market": "코스피",
        "start": "2026-10-01",
        "pad": 0.06,
        "chg": 29.83,
        "res": [
            (23206, 24200, "23,206~24,200", "120일선·10월 중순 매물대"),
            (28300, 28550, "28,300~28,550", "10월 초 고점"),
        ],
        "sup": [
            (18230, 18710, "18,230~18,710", "12/17 저가·시가"),
            (16019, 16870, "16,019~16,870", "20일선·12/16 종가"),
        ],
        "fix": {
            "2026-12-16": {"c": 16560},
        },
        "sub": "12/16 정규장 종가 16,560원 기준 · 52주 고가 60,000원(5/15 장중)은 차트 범위 밖",
    },
]

US_INDICES = [
    ("VIX", -14.47),
    ("러셀2000", 2.34),
    ("다우존스", 2.21),
    ("S&P 500", 3.19),
    ("나스닥 종합", 4.14),
    ("나스닥100", 4.39),
    ("필라델피아 반도체", 8.65),
]

US_CHIPS = [
    ("엔비디아 NVDA", 11.75),
    ("AMD", 11.60),
    ("브로드컴 AVGO", 7.87),
    ("마이크론 MU", 7.24),
    ("TSMC ADR", 7.10),
    ("SK하이닉스 ADR", 6.60),
    ("알파벳", 5.23),
    ("샌디스크 SNDK", 4.93),
]

PRE_NUMBERS = [
    ("코스피200 야간선물", "812.95", "+3.59% · 06:00 마감", UP),
    ("원/달러", "1,340원대", "12/17 종가 1,344.80원", DOWN),
    ("미 10년물", "4.97%", "+8bp · 2년 4.80%", DOWN),
    ("달러인덱스", "106.04", "−0.54%", DOWN),
    ("WTI", "80.61달러", "+2.9% · 금 3,723.9달러", UP),
    ("SOX · 마이크론", "10,180.03", "+8.65% · MU 시간외 −4~5%", UP),
]


def num(x):
    if isinstance(x, (int, float)):
        return int(x)
    return int(str(x).replace(",", ""))


def naver(sym, refetch=False):
    path = os.path.join(DATA_DIR, "chart-20261218.json")
    cache = {}
    if os.path.exists(path):
        with open(path) as f:
            cache = json.load(f)
    if refetch or sym not in cache:
        url = ("https://api.stock.naver.com/chart/domestic/item/%s/day"
               "?startDateTime=202601010000&endDateTime=202612182300" % sym)
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0", "Referer": "https://m.stock.naver.com/"})
        d = json.loads(urllib.request.urlopen(req, timeout=30).read().decode("utf-8"))
        cache[sym] = d
        with open(path, "w") as f:
            json.dump(cache, f)
    out_rows = []
    for r in cache[sym]:
        if r["highPrice"] <= 0 or r["accumulatedTradingVolume"] <= 0:
            continue
        out_rows.append(
            {
                "date": datetime.strptime(r["localDate"], "%Y%m%d").date(),
                "o": int(r["openPrice"]),
                "h": int(r["highPrice"]),
                "l": int(r["lowPrice"]),
                "c": int(r["closePrice"]),
                "v": int(r["accumulatedTradingVolume"]),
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
    if stock.get("last"):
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

    fig.text(0.098, 0.945, "간밤 뉴욕 — 반도체가 1만 선을 되찾았고, 마이크론은 시간외에서 밀렸다",
             fontsize=18.6, color=NAVY)
    fig.text(0.098, 0.905,
             "2026년 12월 17일(현지) 정규장 마감 · 다우 48,973.79 · S&P500 7,196.60 · 나스닥 24,420.18 · 필라델피아 반도체 10,180.03 · 마이크론 859.81달러",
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
        if abs(v) >= 6.0:
            ax.text(v / 2.0, yi, "%+.2f%%" % v, va="center", ha="center",
                    fontsize=10.0, color="white", zorder=5)
        else:
            ax.text(v + (0.35 if v >= 0 else -0.35), yi, "%+.2f%%" % v, va="center",
                    ha="left" if v >= 0 else "right",
                    fontsize=10.0, color=UP if v >= 0 else DOWN, zorder=5)
    ax.set_xlim(-19.0, 19.0)
    ax.set_xticks([-15, -10, -5, 0, 5, 10, 15])
    ax.set_xticklabels(["−15%", "−10%", "−5%", "0%", "+5%", "+10%", "+15%"])
    ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(axis="x", colors="#6b7280", labelsize=9.8, length=0)
    ax.tick_params(axis="y", length=0)
    ax.set_title("① 주요 지수 (등락률) — VIX −14.47%, 반도체가 가장 크게 올랐다", fontsize=12.6,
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
    ax.set_xlim(0, 15.0)
    ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(axis="x", colors="#6b7280", labelsize=9.8, length=0)
    ax.tick_params(axis="y", length=0)
    ax.set_title("② 반도체·기술주 — 루트닉 청문회에 엔비디아 +11.75%", fontsize=12.6,
                 color=NAVY, loc="left", pad=10)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: "%+.0f%%" % v))

    # ③ 개장 전 숫자
    ax = fig.add_subplot(gs[1, 0])
    ax.axis("off")
    ax.set_title("③ 개장 전 숫자 (12/18 07시 무렵)", fontsize=12.6, color=NAVY,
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
    ax.set_title("④ 코스피200 야간선물 — 784.95에서 815.10까지, 812.95 마감",
                 fontsize=12.6, color=NAVY, loc="left", pad=10)
    ax.set_xlim(-2.05, 2.75)
    ax.set_ylim(780.0, 819.8)
    ax.plot([0.35, 0.35], [784.95, 815.10], color="#c9c2b4", linewidth=12.0,
            solid_capstyle="round", zorder=2)
    ax.plot([0.35, 2.5], [784.75, 784.75], color="#9aa3ad", linewidth=1.3,
            linestyle=(0, (4, 3)), zorder=3)
    ax.scatter([0.35], [786.45], s=70, color=INK, zorder=5)
    ax.scatter([0.35], [815.10], s=70, color=UP, zorder=5)
    ax.scatter([0.35], [812.95], s=110, marker="s", color=UP, zorder=6)
    ax.scatter([0.35], [784.95], s=70, color=DOWN, zorder=5)
    ax.text(-0.02, 784.95, "야간 저가 784.95", va="center", ha="right",
            fontsize=10.4, color=DOWN, zorder=6)
    ax.text(0.72, 816.4, "야간 고가 815.10", va="center", ha="left",
            fontsize=10.4, color=UP, zorder=6)
    ax.text(0.72, 811.4, "야간 마감 812.95 (+3.59%)", va="center", ha="left",
            fontsize=10.4, color=UP, zorder=6)
    ax.text(2.50, 787.3, "주간 종가 784.75 · 야간 시가 786.45", va="center", ha="right",
            fontsize=9.8, color="#6b7280", zorder=6)
    ax.set_xticks([])
    ax.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    for side in ("top", "right", "left", "bottom"):
        ax.spines[side].set_visible(False)
    ax.tick_params(axis="y", colors="#6b7280", labelsize=9.8, length=0)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: "{:,.0f}".format(v)))

    fig.text(0.098, 0.068,
             "오늘 개장 전 · 코스피200 야간선물 812.95 (12/18 06:00 마감 · 시가 786.45·고 815.10·저 784.95·24,560계약) · 원/달러 1,340원대 · 미 10년물 4.97% · 달러인덱스 106.04",
             fontsize=10.2, color=INK)
    fig.text(0.098, 0.040,
             "마이크론 FQ1 매출 636.1억 달러(+366%)·조정 EPS 39.93달러(예상 38.34) → 시간외 −4~5% · ECB 예금금리 2.75% 인상 · BOE 4.00% 동결 · 12/18 11:30 BOJ(1.5% 전망)·23:30 미 동시만기",
             fontsize=10.2, color=INK)
    fig.text(0.098, 0.012,
             "자료: 야후 파이낸스·한국거래소 야간시장·네이버금융·연합뉴스 · 등락률은 12/16 종가 대비. 매수·매도 의견 없음.",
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
