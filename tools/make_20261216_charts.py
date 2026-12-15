#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — 2026-12-16(수) 장전 리포트용 차트 생성기

1) 간밤 미국 증시 요약 인포그래픽 1장
   — ① 지수 ② 개별(오라클 +9.86%·엔비디아 −3.56%) ③ 개장 전 숫자 ④ 코스피200 야간선물(766.65 → 748.15)
2) 종목 일봉 3장 (지지·저항·이동평균) — 쿠콘(294570)·유수홀딩스(000700)·코나아이(052400)
   데이터: 네이버 금융 일별 시세 API (data/naver-<코드>.json 캐시)

  ※ 네이버 일별 API의 마지막 봉에는 시간외 단일가가 섞여 있어,
    12/14·12/15 봉은 확인된 정규장 값으로 덮어쓴다(아래 fix·last).
    쿠콘 12/14 종가 27,200원(27,200×1.3=35,360 → 상한가 35,350),
    유수홀딩스 12/11 6,300원·12/15 10,640원(시=고=저=종),
    코나아이 12/14 28,500원·12/15 종가 34,700원.

  python3 tools/make_20261216_charts.py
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

DATE_TAG = "2026-12-16-pre"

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
        "code": "294570",
        "name": "쿠콘",
        "market": "코스닥",
        "start": "2026-06-01",
        "pad": 0.06,
        "chg": 29.96,
        "res": [
            (39850, 39850, "39,850", "1년 최고(2/26)"),
        ],
        "sup": [
            (27200, 27900, "27,200~27,900", "12/14~15 종가·저가"),
            (22264, 22264, "22,264", "20일선"),
        ],
        "last": {"o": 28100, "h": 35350, "l": 27900, "c": 35350, "v": 2645969},
        "note": "12/15 상한가 35,350원",
        "fix": {"20261214": {"o": 24300, "h": 28250, "l": 24300, "c": 27200, "v": 402006}},
    },
    {
        "code": "000700",
        "name": "유수홀딩스",
        "market": "코스피",
        "start": "2026-06-01",
        "pad": 0.02,
        "chg": 29.91,
        "res": [
            (13000, 13000, "13,000", "공개매수가·절차 기준"),
        ],
        "sup": [
            (8190, 8190, "8,190", "12/14 종가"),
            (6300, 6500, "6,300~6,500", "12/11 종가대"),
            (6765, 6765, "6,765", "20일선"),
        ],
        "last": {"o": 10640, "h": 10640, "l": 10640, "c": 10640, "v": 38840},
        "note": "12/15 상한가 10,640원",
        "fix": {
            "20261211": {"o": 6300, "h": 6300, "l": 6210, "c": 6300, "v": 9423},
            "20261214": {"o": 8190, "h": 8190, "l": 8190, "c": 8190, "v": 111856},
        },
    },
    {
        "code": "052400",
        "name": "코나아이",
        "market": "코스닥",
        "start": "2026-06-01",
        "pad": 0.10,
        "chg": 21.75,
        "res": [
            (36400, 36400, "36,400", "12/15 장중 고가"),
        ],
        "sup": [
            (27350, 28500, "27,350~28,500", "12/14~15 종가·저가"),
            (22724, 22724, "22,724", "20일선"),
        ],
        "last": {"o": 27750, "h": 36400, "l": 27350, "c": 34700, "v": 3991051},
        "note": "12/15 종가 34,700원",
        "fix": {"20261214": {"o": 25550, "h": 29100, "l": 25550, "c": 28500, "v": 852935}},
    },
]

US_INDICES = [
    ("러셀 2000", -1.16),
    ("나스닥100", -0.86),
    ("나스닥 종합", -0.87),
    ("S&P 500", -1.30),
    ("다우존스", -1.62),
    ("필라델피아 반도체", -0.52),
]

US_CHIPS = [
    ("오라클 ORCL", 9.86),
    ("데이터독 DDOG", 6.27),
    ("에퀴닉스 EQIX", 4.27),
    ("AMD", 1.78),
    ("테슬라 TSLA", 1.00),
    ("마이크론 MU", 0.49),
    ("마이크로소프트 MSFT", -1.38),
    ("애플 AAPL", -1.50),
    ("TSMC ADR", -1.79),
    ("엔비디아 NVDA", -3.56),
    ("화이자 PFE", -4.90),
]

PRE_NUMBERS = [
    ("코스피200 야간선물", "748.15", "−1.59% · 06:00 마감", DOWN),
    ("원/달러", "1,340.05원", "+1.26% · 07:08", UP),
    ("미 10년물", "4.84%", "−2.0bp", DOWN),
    ("달러인덱스", "105.82", "−0.09%", DOWN),
    ("WTI", "76.16달러", "−1.75%", DOWN),
    ("금", "3,727.50달러", "+1.03%", UP),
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
    gap_px = 43.0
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
    gs = fig.add_gridspec(2, 2, width_ratios=[1.0, 1.12], height_ratios=[1.0, 1.0],
                          wspace=0.50, hspace=0.42,
                          left=0.115, right=0.978, top=0.792, bottom=0.118)

    fig.text(0.098, 0.945, "간밤 뉴욕 — 다우는 올해 상승분을 반납하고, 오라클만 9.86% 올랐다",
             fontsize=18.6, color=NAVY)
    fig.text(0.098, 0.905,
             "2026년 12월 15일(현지) 정규장 마감 · 다우 47,713.51 · S&P500 6,893.46 · 나스닥 23,106.43 · 필라델피아 반도체 8,840.19 · 엔비디아 119.22달러",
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
        if abs(v) >= 1.2:
            ax.text(v / 2.0, yi, "%+.2f%%" % v, va="center", ha="center",
                    fontsize=10.0, color="white", zorder=5)
        else:
            ax.text(v - 0.06, yi, "%+.2f%%" % v, va="center", ha="right",
                    fontsize=10.0, color=DOWN, zorder=5)
    ax.set_xlim(-2.15, 0.20)
    ax.set_xticks([-2.0, -1.0, 0.0])
    ax.set_xticklabels(["−2%", "−1%", "0%"])
    ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(axis="x", colors="#6b7280", labelsize=9.8, length=0)
    ax.tick_params(axis="y", length=0)
    ax.set_title("① 주요 지수 (등락률) — S&P500 11개 업종이 모두 내렸다", fontsize=12.6,
                 color=NAVY, loc="left", pad=10)

    # ② 개별
    ax = fig.add_subplot(gs[0, 1])
    names = [n for n, _ in US_CHIPS][::-1]
    vals = [v for _, v in US_CHIPS][::-1]
    colors = [UP if v >= 0 else DOWN for v in vals]
    y = list(range(len(vals)))
    ax.barh(y, vals, color=colors, height=0.62, zorder=3)
    ax.set_yticks(y)
    ax.set_yticklabels(names, fontsize=9.6, color=INK)
    ax.axvline(0, color="#9aa3ad", linewidth=1.0, zorder=4)
    for yi, v in zip(y, vals):
        off = 0.35 if v >= 0 else -0.35
        ax.text(v + off, yi, "%+.2f%%" % v, va="center",
                ha="left" if v >= 0 else "right",
                fontsize=9.8, color=UP if v >= 0 else DOWN, zorder=5)
    ax.set_xlim(-9.0, 13.2)
    ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(axis="x", colors="#6b7280", labelsize=9.8, length=0)
    ax.tick_params(axis="y", length=0)
    ax.set_title("② 개별 (엔비디아 52주 최저 119.11달러 · 사상 최고 대비 −50%)",
                 fontsize=12.6, color=NAVY, loc="left", pad=10)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: "%+.0f%%" % v))

    # ③ 개장 전 숫자
    ax = fig.add_subplot(gs[1, 0])
    ax.axis("off")
    ax.set_title("③ 개장 전 숫자 (12/16 07:08 기준)", fontsize=12.6, color=NAVY,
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
                fontsize=13.4, color=INK, zorder=2)
        ax.text(x0 + 0.022, y0 + 0.038, note, transform=ax.transAxes,
                fontsize=8.8, color=co, zorder=2)

    # ④ 야간선물
    ax = fig.add_subplot(gs[1, 1])
    ax.set_title("④ 코스피200 야간선물 — 766.65까지 갔다가 748.15로 마감",
                 fontsize=12.6, color=NAVY, loc="left", pad=10)
    ax.set_xlim(-1.55, 2.35)
    ax.set_ylim(744, 772)
    ax.plot([0.55, 0.55], [748.15, 766.65], color="#c9c2b4", linewidth=7.0,
            solid_capstyle="round", zorder=2)
    ax.plot([0.30, 2.1], [760.20, 760.20], color="#9aa3ad", linewidth=1.3,
            linestyle=(0, (4, 3)), zorder=3)
    ax.scatter([0.55], [761.00], s=64, color=INK, zorder=5)
    ax.scatter([0.55], [766.65], s=64, color=UP, zorder=5)
    ax.scatter([0.55], [748.15], s=80, marker="s", color=DOWN, zorder=5)
    ax.annotate("야간 시가 761.00", xy=(0.46, 761.00), xytext=(-1.45, 763.9),
                va="center", ha="left", fontsize=10.2, color=INK, zorder=6,
                arrowprops=dict(arrowstyle="-", color="#9aa3ad", lw=1.0,
                                connectionstyle="arc3,rad=0.18"))
    ax.text(0.72, 766.65, "야간 고가 766.65", va="center", ha="left",
            fontsize=10.2, color=UP, zorder=6)
    ax.text(0.72, 757.6, "주간 종가 760.20 (−2.43%)", va="center", ha="left",
            fontsize=10.2, color="#6b7280", zorder=6)
    ax.text(0.72, 748.15, "야간 마감 748.15 (−1.59%)", va="center", ha="left",
            fontsize=10.2, color=DOWN, zorder=6)
    ax.set_xticks([])
    ax.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    for side in ("top", "right", "left", "bottom"):
        ax.spines[side].set_visible(False)
    ax.tick_params(axis="y", colors="#6b7280", labelsize=9.8, length=0)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: "{:,.0f}".format(v)))

    fig.text(0.098, 0.068,
             "오늘 개장 전 · 코스피200 야간선물 748.15 (12/16 06:00 마감 · 시가 761.00·고 766.65·저 748.15) · 원/달러 1,340.05원 · 미 10년물 4.84% · 달러인덱스 105.82",
             fontsize=10.2, color=INK)
    fig.text(0.098, 0.040,
             "미 11월 PPI 전월 −0.1%·근원 +0.4%(예상 0.2%) · 1월 25bp 인상 확률 82.7% · VIX 25.40 (+3.21%) · 국내 개장 09:00",
             fontsize=10.2, color=INK)
    fig.text(0.098, 0.012,
             "자료: 야후 파이낸스·한국거래소 야간시장·네이버금융·연합뉴스 · 등락률은 12/14 종가 대비. 매수·매도 의견 없음.",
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
