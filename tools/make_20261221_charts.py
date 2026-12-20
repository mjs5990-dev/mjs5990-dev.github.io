#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — 2026-12-21(월) 장전 리포트용 차트 생성기

1) 주말~개장 전 요약 인포그래픽 1장
   — ① 12/18(현지) 뉴욕 지수 ② 12/18 국장 20% 이상 11종목(다비오 제외)
     ③ 개장 전 숫자(야간선물·환율·유가·달러인덱스·금리·SOX) ④ 코스피200 야간선물(784.35→781.50→799.80→791.60)
2) 12/18 정규장 20% 이상 종목 일봉 3장 (지지·저항·이동평균)
   — 다우데이타(032190)·우리넷(115440)·오르비텍(046120)

데이터: 네이버 금융 주식 차트 API 일봉 (data/chart-20261221.json 캐시)
  ※ 네이버 일별 종가는 시간외 단일가가 섞여 있어, 12/17·12/18 봉은 1분봉으로 확인한 정규장 값으로 덮어쓴다.
    - 032190: 12/17 고 19,160·종 19,060(시간외 19,270), 12/18 시 22,200·고 24,750·저 21,300·종 24,750
    - 115440: 12/17 종 11,360(시간외 11,530), 12/18 시 11,810·고 14,250·저 11,100·종 13,880(시간외 14,030)
    - 046120: 12/17 종 3,690(시간외 3,715), 12/18 시 3,705·고 4,795·저 3,680·종 4,740(시간외 4,670)

  python3 tools/make_20261221_charts.py            # 캐시가 있으면 재사용
  python3 tools/make_20261221_charts.py --refetch  # 새로 받아서 그림
"""

import argparse
import json
import os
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
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
]

DATE_TAG = "2026-12-21-pre"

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
        "code": "032190",
        "name": "다우데이타",
        "market": "코스닥",
        "start": "2026-09-01",
        "pad": 0.07,
        "chg": 29.85,
        "res": [
            (24750, 24750, "24,750", "12/18 상한가=종가"),
            (25100, 25300, "25,100~25,300", "4/27·5/6 고가"),
        ],
        "sup": [
            (21300, 21650, "21,300~21,650", "12/18 저점·시가"),
            (18820, 19060, "18,820~19,060", "12/17 저가·종가"),
            (18032, 18032, "18,032", "20일선"),
            (17530, 17530, "17,530", "60일선"),
        ],
        "fix": {
            "2026-12-17": {"h": 19160, "c": 19060},
            "2026-12-18": {"c": 24750},
        },
        "sub": "12/18 상한가 · 12/21 공매도 과열종목 지정(하루 공매도 금지) · 52주 고가 31,450원(2/23)은 범위 밖",
    },
    {
        "code": "115440",
        "name": "우리넷",
        "market": "코스닥",
        "start": "2026-09-01",
        "pad": 0.08,
        "chg": 22.18,
        "res": [
            (14250, 14250, "14,250", "12/18 고가"),
            (14350, 14840, "14,350~14,840", "4~5월 고점 매물대"),
        ],
        "sup": [
            (11100, 11810, "11,100~11,810", "12/18 저가·시가"),
            (12008, 12008, "12,008", "5일선"),
            (10010, 10010, "10,010", "20일선"),
        ],
        "fix": {
            "2026-12-17": {"c": 11360},
            "2026-12-18": {"c": 13880, "h": 14250, "v": 7177636},
        },
        "sub": "12/18 거래대금 954억원 · 12/23 금융위 양자보안 간담회 예정 · 52주 고가 21,350원(4/14)은 범위 밖",
    },
    {
        "code": "046120",
        "name": "오르비텍",
        "market": "코스닥",
        "start": "2026-10-01",
        "pad": 0.07,
        "chg": 28.46,
        "res": [
            (4795, 4795, "4,795", "12/18 고가=상한가 자리"),
            (4835, 4850, "4,835~4,850", "8월 고점 매물대"),
        ],
        "sup": [
            (4341, 4341, "4,341", "120일선"),
            (3786, 3848, "3,786~3,848", "5일선·60일선"),
            (3410, 3410, "3,410", "20일선"),
        ],
        "fix": {
            "2026-12-17": {"c": 3690},
            "2026-12-18": {"c": 4740},
        },
        "sub": "12/18 12:26 4,795원(상한가 자리) → 종가 4,740원 · 52주 고가 16,410원(3/23)은 범위 밖",
    },
]

# 12/18(현지) 뉴욕 정규장
US_INDICES = [
    ("다우존스", 1.23),
    ("S&P 500", 1.46),
    ("나스닥", 1.92),
    ("나스닥100", 1.53),
    ("러셀 2000", 0.72),
    ("필라델피아 반도체", 0.14),
]

# 12/18 국장 정규장 20% 이상 (다비오 +180.00%는 축을 위해 제외하고 제목에 병기)
KR_SURGERS = [
    ("엠비디", 30.00),
    ("페스카로", 29.93),
    ("풍원정밀", 29.90),
    ("대호특수강우", 29.88),
    ("아이엠비디엑스", 29.86),
    ("다우데이타", 29.85),
    ("오르비텍", 28.46),
    ("두산2우B", 23.01),
    ("우리넷", 22.18),
    ("한샘", 21.89),
    ("코위버", 20.97),
]

PRE_NUMBERS = [
    ("코스피200 야간선물", "791.60", "+1.16% · 12/19 06:00 마감", UP),
    ("원/달러", "1,344원대", "07시 1,344.36원 · 12/18 종가 1,338.1원", UP),
    ("WTI · 브렌트", "80.82 · 90.02달러", "07:03 WTI −0.25% · 브렌트 12/18 종가", DOWN),
    ("달러인덱스", "106.44", "+0.14% · 8주 연속 상승", UP),
    ("미 10년물 · 2년물", "4.98% · 4.81%", "주간 +10bp · 1월 인상 확률 80%대", UP),
    ("필라델피아 반도체", "10,194.41", "+0.14% · 주간 +11.20%", UP),
]


def setup_font():
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            fm.fontManager.addfont(path)
            name = fm.FontProperties(fname=path).get_name()
            plt.rcParams["font.family"] = name
            break
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["font.size"] = 10


def naver(code, refetch=False):
    path = os.path.join(DATA_DIR, "chart-20261221.json")
    cache = {}
    if os.path.exists(path):
        with open(path) as f:
            cache = json.load(f)
    if refetch or code not in cache:
        url = ("https://api.stock.naver.com/chart/domestic/item/%s/day"
               "?startDateTime=202512010000&endDateTime=202612182300" % code)
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0", "Referer": "https://m.stock.naver.com/"})
        d = json.loads(urllib.request.urlopen(req, timeout=30).read().decode("utf-8"))
        cache[code] = d
        with open(path, "w") as f:
            json.dump(cache, f)
    rows = []
    for r in cache[code]:
        if r["highPrice"] <= 0 or r["accumulatedTradingVolume"] <= 0:
            continue
        rows.append({
            "date": datetime.strptime(r["localDate"], "%Y%m%d").date(),
            "o": int(r["openPrice"]), "h": int(r["highPrice"]),
            "l": int(r["lowPrice"]), "c": int(r["closePrice"]),
            "v": int(r["accumulatedTradingVolume"]),
        })
    return rows


def moving_average(closes, n):
    out, run = [], 0.0
    for i, c in enumerate(closes):
        run += c
        if i >= n:
            run -= closes[i - n]
        out.append(run / n if i + 1 >= n else None)
    return out


def draw(stock):
    rows = naver(stock["code"])
    for r in rows:
        key = r["date"].isoformat()
        if key in stock.get("fix", {}):
            r.update(stock["fix"][key])
    closes = [r["c"] for r in rows]
    ma = {n: moving_average(closes, n) for n in (20, 60, 120)}
    print("%s(%s) MA20=%s MA60=%s MA120=%s" % (
        stock["name"], stock["code"],
        "%.0f" % ma[20][-1] if ma[20][-1] else "n/a",
        "%.0f" % ma[60][-1] if ma[60][-1] else "n/a",
        "%.0f" % ma[120][-1] if ma[120][-1] else "n/a",
    ))

    start = stock.get("start", "2026-09-01")
    first = next(i for i, r in enumerate(rows) if r["date"].isoformat() >= start)
    show = rows[first:]
    n = len(show)
    x = list(range(n))

    fig = plt.figure(figsize=(10.0, 6.8), dpi=130)
    gs = fig.add_gridspec(2, 1, height_ratios=[3.3, 1], hspace=0.07,
                          left=0.098, right=0.665, top=0.842, bottom=0.088)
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
        if r["h"] - r["l"] <= 0 and i > 0:
            pc = show[i - 1]["c"]
            ax.vlines(i, min(pc, r["c"]), max(pc, r["c"]), color=color,
                      linewidth=1.2, alpha=0.45, zorder=3)
        axv.bar(i, r["v"], width=0.62, color=color, alpha=0.72, edgecolor="none", zorder=3)

    x_end = n + 2.6
    hi = max([r["h"] for r in show] + [z[1] for z in stock["res"]])
    lo = min([r["l"] for r in show] + [z[0] for z in stock["sup"]])
    pad_top = (hi - lo) * stock.get("pad", 0.10)
    y_bottom = lo - (hi - lo) * 0.05
    y_top = hi + pad_top
    ax.set_ylim(y_bottom, y_top)
    ax.set_xlim(-1.0, x_end)

    ma_handles = []
    for days, color, label in ((20, MA20, "20일선"), (60, MA60, "60일선"), (120, MA120, "120일선")):
        series = ma[days]
        ys = [series[first + i] for i in x]
        pts = [(i, y) for i, y in zip(x, ys) if y is not None and y_bottom <= y <= y_top]
        if len(pts) < 2:
            continue
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color=color, linewidth=1.7,
                zorder=4, solid_capstyle="round")
        ma_handles.append(Line2D([0], [0], color=color, lw=1.5, label=label))

    def draw_zone(zlo, zhi, kind):
        co = RES if kind == "저항" else SUP
        if zhi > zlo:
            ax.fill_between([-1.0, x_end], zlo, zhi, color=co, alpha=0.075, linewidth=0, zorder=1)
        for price in ({zlo, zhi} if zhi > zlo else {zlo}):
            ax.plot([-1.0, x_end], [price, price], color=co, linewidth=1.45,
                    linestyle=(0, (5, 3)), zorder=2)

    zones = [(z[0], z[1], "저항", z[2], z[3]) for z in stock["res"]] + \
            [(z[0], z[1], "지지", z[2], z[3]) for z in stock["sup"]]
    for z in zones:
        draw_zone(z[0], z[1], z[2])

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
        y = min(max(y, y_bottom + (y_top - y_bottom) * 0.02), y_top - (y_top - y_bottom) * 0.02)
        kind, label, note = a["z"][2], a["z"][3], a["z"][4]
        co = RES if kind == "저항" else SUP
        ax.annotate("%s %s · %s" % (kind, label, note), xy=(1.0, y),
                    xycoords=("axes fraction", "data"), xytext=(7, 0),
                    textcoords="offset points", va="center", ha="left",
                    fontsize=10.4, color=co, zorder=6, linespacing=1.42,
                    annotation_clip=False,
                    bbox=dict(boxstyle="round,pad=0.30", fc="white", ec=co, lw=0.8, alpha=0.97))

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

    ticks, labels, seen = [], [], set()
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
    fig.text(0.098, 0.952, "%s (%s) · %s" % (stock["name"], stock["code"], stock["market"]),
             fontsize=18.4, color=NAVY)
    ma20_txt = "{:,.0f}".format(ma[20][-1]) if ma[20][-1] else "—"
    fig.text(0.098, 0.908,
             "일봉 %s~%s · %d거래일 · %s 정규장 종가 %s원 (%+.2f%%) · 거래량 %s만주 · 20일선 %s원" % (
                 show[0]["date"].strftime("%Y.%m.%d"), last["date"].strftime("%m.%d"), n,
                 last["date"].strftime("%m/%d"), "{:,.0f}".format(last["c"]), stock["chg"],
                 "{:,.0f}".format(last["v"] / 1e4), ma20_txt),
             fontsize=11.4, color="#6b7280")
    if stock.get("sub"):
        fig.text(0.098, 0.030, stock["sub"], fontsize=10.2, color="#8a939d")

    handles = ma_handles + [
        Line2D([0], [0], color=RES, lw=1.3, ls=(0, (5, 3)), label="저항 가격대"),
        Line2D([0], [0], color=SUP, lw=1.3, ls=(0, (5, 3)), label="지지 가격대"),
        Line2D([0], [0], color=UP, lw=5, label="상승"),
        Line2D([0], [0], color=DOWN, lw=5, label="하락"),
    ]
    fig.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.094, 0.856),
               ncol=len(handles), frameon=False, fontsize=11.4, handlelength=2.0,
               columnspacing=1.4, handletextpad=0.6)

    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, "%s-%s.png" % (DATE_TAG, stock["code"]))
    fig.savefig(out, facecolor="white", dpi=130)
    plt.close(fig)
    print("saved", os.path.relpath(out, ROOT))


def draw_summary():
    fig = plt.figure(figsize=(13.2, 7.8), dpi=130)
    gs = fig.add_gridspec(2, 2, width_ratios=[1.0, 1.12], height_ratios=[1.0, 1.0],
                          wspace=0.50, hspace=0.42,
                          left=0.115, right=0.978, top=0.792, bottom=0.118)

    fig.text(0.098, 0.945, "주말을 지나 월요일 개장 전 — 야간선물 791.60, 원/달러 1,344원대",
             fontsize=18.6, color=NAVY)
    fig.text(0.098, 0.905,
             "12월 18일(현지) 뉴욕 정규장 · 코스피200 야간선물 12월 19일 06:00 마감 · 환율·유가는 12월 21일 07시 무렵 · 12월 18일 국장 20% 이상 12종목",
             fontsize=11.2, color="#6b7280")

    # ① 뉴욕 지수
    ax = fig.add_subplot(gs[0, 0])
    names = [n for n, _ in US_INDICES][::-1]
    vals = [v for _, v in US_INDICES][::-1]
    y = list(range(len(vals)))
    ax.barh(y, vals, color=UP, height=0.62, zorder=3)
    ax.set_yticks(y)
    ax.set_yticklabels(names, fontsize=10.4, color=INK)
    ax.axvline(0, color="#9aa3ad", linewidth=1.0, zorder=4)
    for yi, v in zip(y, vals):
        ax.text(v + 0.05, yi, "%+.2f%%" % v, va="center", ha="left",
                fontsize=10.0, color=UP, zorder=5)
    ax.set_xlim(0, 2.6)
    ax.set_xticks([0, 0.5, 1.0, 1.5, 2.0, 2.5])
    ax.set_xticklabels(["0%", "+0.5%", "+1.0%", "+1.5%", "+2.0%", "+2.5%"])
    ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(axis="x", colors="#6b7280", labelsize=9.8, length=0)
    ax.tick_params(axis="y", length=0)
    ax.set_title("① 12/18 뉴욕 — 3대 지수 셋째날 상승, 반도체는 +0.14%", fontsize=12.6,
                 color=NAVY, loc="left", pad=10)

    # ② 12/18 국장 20% 이상 (다비오 제외)
    ax = fig.add_subplot(gs[0, 1])
    names = [n for n, _ in KR_SURGERS][::-1]
    vals = [v for _, v in KR_SURGERS][::-1]
    y = list(range(len(vals)))
    ax.barh(y, vals, color=UP, height=0.62, zorder=3)
    ax.set_yticks(y)
    ax.set_yticklabels(names, fontsize=9.6, color=INK)
    for yi, v in zip(y, vals):
        ax.text(v + 0.25, yi, "%+.2f%%" % v, va="center", ha="left",
                fontsize=9.2, color=UP, zorder=5)
    ax.set_xlim(0, 36)
    ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(axis="x", colors="#6b7280", labelsize=9.8, length=0)
    ax.tick_params(axis="y", length=0)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: "%+.0f%%" % v))
    ax.set_title("② 12/18 국장 20% 이상 11종목 (다비오 +180.00% 제외)", fontsize=12.6,
                 color=NAVY, loc="left", pad=10)

    # ③ 개장 전 숫자
    ax = fig.add_subplot(gs[1, 0])
    ax.axis("off")
    ax.set_title("③ 개장 전 숫자 (12/21 07시 무렵)", fontsize=12.6, color=NAVY, loc="left", pad=10)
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

    # ④ 코스피200 야간선물
    ax = fig.add_subplot(gs[1, 1])
    ax.set_title("④ 코스피200 야간선물 — 781.50에서 799.80, 791.60 마감",
                 fontsize=12.6, color=NAVY, loc="left", pad=10)
    ax.set_xlim(-2.05, 2.75)
    ax.set_ylim(778.3, 802.6)
    ax.plot([0.35, 0.35], [781.50, 799.80], color="#c9c2b4", linewidth=12.0,
            solid_capstyle="round", zorder=2)
    ax.plot([0.35, 2.5], [782.55, 782.55], color="#9aa3ad", linewidth=1.3,
            linestyle=(0, (4, 3)), zorder=3)
    ax.scatter([0.35], [784.35], s=70, color=INK, zorder=5)
    ax.scatter([0.35], [799.80], s=70, color=UP, zorder=5)
    ax.scatter([0.35], [791.60], s=110, marker="s", color=UP, zorder=6)
    ax.scatter([0.35], [781.50], s=70, color=DOWN, zorder=5)
    ax.text(-0.02, 781.50, "야간 저가 781.50", va="center", ha="right",
            fontsize=10.4, color=DOWN, zorder=6)
    ax.text(0.70, 798.6, "야간 고가 799.80", va="center", ha="left",
            fontsize=10.4, color=UP, zorder=6)
    ax.text(0.70, 792.7, "야간 마감 791.60 (+1.16%)", va="center", ha="left",
            fontsize=10.4, color=UP, zorder=6)
    ax.text(2.50, 783.9, "주간 종가 782.55 · 야간 시가 784.35", va="top", ha="right",
            fontsize=9.8, color="#6b7280", zorder=6)
    ax.set_xticks([])
    ax.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    for side in ("top", "right", "left", "bottom"):
        ax.spines[side].set_visible(False)
    ax.tick_params(axis="y", colors="#6b7280", labelsize=9.8, length=0)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: "{:,.0f}".format(v)))

    fig.text(0.098, 0.068,
             "개장 전 · 야간선물 791.60 (12/19 06:00 마감 · 시 784.35·저 781.50·고 799.80·21,559계약) · WTI 80.82달러·브렌트 90.02달러 · VIX 17.39 · 미 10년물 4.98%",
             fontsize=10.2, color=INK)
    fig.text(0.098, 0.040,
             "주말 재료: 한미 정상회담 후속(핵잠·조선 실무협의, 새 합의문 없음) · 호르무즈 유조선 4척 폭발 주장 · 금융위 12/23 양자보안 간담회 · 12/21 나스닥100·S&P500 리밸런싱 적용",
             fontsize=10.2, color=INK)
    fig.text(0.098, 0.012,
             "오늘: 09:00 12월 1~20일 수출 · 10:00 중국 LPR · 12/23 22:30 미국 PCE · 12/25 한·미 휴장 | 자료: 야후 파이낸스·네이버금융·한국거래소·연합뉴스 · 매수·매도 의견 없음",
             fontsize=9.4, color="#8a939d")

    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, "%s-summary.png" % DATE_TAG)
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
    draw_summary()


if __name__ == "__main__":
    main()
