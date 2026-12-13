#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — 2026-12-14(월) 장전 리포트용 차트 생성기

1) 종목 일봉 3장 (지지·저항·이동평균) — 브릴스·인텔리빅스·이스트에이드
   데이터: 네이버 금융 일별 시세 API (data/naver-<코드>.json 캐시)
   ※ 네이버 일별 API의 마지막 봉은 시간외 단일가가 섞이므로,
     브릴스(468670)의 마지막 봉은 12/11 정규장 값(종가 16,620원, 거래량 약 415만주)으로 덮어쓴다.
2) 간밤 미국 증시 요약 인포그래픽 1장 — 지수 / S&P500 업종 / 반도체·AI 인프라

  python3 tools/make_20261214_charts.py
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

DATE_TAG = "2026-12-14-pre"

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
        "code": "468670",
        "name": "브릴스",
        "market": "코스닥",
        "start": "2026-10-15",
        "pad": 0.10,
        "chg": 28.64,
        "res": [
            (16790, 16790, "16,790", "12/11 장중 고가·당일 상한가"),
            (19510, 22450, "19,510~22,450", "10/26~10/27 고가"),
        ],
        "sup": [
            (12500, 12910, "12,500~12,910", "12/11 시가·직전 종가"),
            (11575, 11575, "11,575", "20일선"),
            (10430, 10540, "10,430~10,540", "11/23·11/16 종가"),
        ],
        "last": {"o": 12500, "h": 16790, "l": 12500, "c": 16620, "v": 4150000},
        "note": "12/11 정규장 종가 16,620원",
    },
    {
        "code": "420610",
        "name": "인텔리빅스",
        "market": "코스닥",
        "start": "2026-11-05",
        "pad": 0.10,
        "chg": 29.96,
        "res": [
            (10630, 10630, "10,630", "11/16 장중 고가"),
            (12300, 12390, "12,300~12,390", "11/6·11/11 고가"),
        ],
        "sup": [
            (8100, 8130, "8,100~8,130", "12/7~12/8 종가"),
            (7600, 7715, "7,600~7,715", "20일선·12/10 저가"),
            (6970, 7250, "6,970~7,250", "11/23 종가·12/7 저가"),
        ],
        "last": {"o": 7700, "h": 10280, "l": 7360, "c": 10280, "v": 2429771},
        "note": "12/11 정규장 상한가 10,280원",
    },
    {
        "code": "239340",
        "name": "이스트에이드",
        "market": "코스닥",
        "start": "2026-09-21",
        "pad": 0.10,
        "chg": 30.00,
        "res": [
            (3695, 3695, "3,695", "7/23 장중 고점"),
        ],
        "sup": [
            (2750, 2750, "2,750", "12/11 저가"),
            (2500, 2500, "2,500", "12/10 종가(상한가)"),
            (1774, 1926, "1,774~1,926", "20일선·12/9 종가"),
        ],
        "last": {"o": 2860, "h": 3250, "l": 2750, "c": 3250, "v": 317062},
        "note": "12/11 정규장 상한가 3,250원",
    },
]

US_INDICES = [
    ("필라델피아 반도체", 4.24),
    ("나스닥100", 1.28),
    ("나스닥 종합", 1.09),
    ("S&P 500", 0.28),
    ("러셀 2000", -0.26),
    ("다우존스", -0.31),
]

US_SECTORS = [
    ("커뮤니케이션 XLC", 1.32),
    ("기술 XLK", 1.21),
    ("경기소비재 XLY", 0.80),
    ("산업재 XLI", 0.66),
    ("리츠 XLRE", 0.46),
    ("소재 XLB", 0.22),
    ("헬스케어 XLV", -0.10),
    ("금융 XLF", -0.66),
    ("필수소비재 XLP", -0.70),
    ("유틸리티 XLU", -2.50),
    ("에너지 XLE", -4.81),
]

US_CHIPS = [
    ("브로드컴 AVGO", 8.72),
    ("마이크론 MU", 6.62),
    ("SK하이닉스 ADR", 3.39),
    ("AMD", 3.15),
    ("엔비디아 NVDA", 1.45),
    ("네비우스 NBIS", -6.58),
    ("코어위브 CRWV", -7.24),
]


def naver(sym, start="20251201", end="20261214", refetch=False):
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
        rows.append({"date": d, "o": o, "h": h, "l": l, "c": c, "v": v})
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
            xytext=(7, 10), textcoords="offset points",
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

    def draw_zone(lo, hi, kind):
        co = RES if kind == "저항" else SUP
        if hi > lo:
            ax.fill_between([-1.0, x_end], lo, hi, color=co,
                            alpha=0.075, linewidth=0, zorder=1)
        for price in ({lo, hi} if hi > lo else {lo}):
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
    fig = plt.figure(figsize=(13.2, 7.4), dpi=130)
    gs = fig.add_gridspec(1, 3, width_ratios=[1.0, 1.18, 1.05], wspace=0.62,
                          left=0.098, right=0.985, top=0.80, bottom=0.13)

    fig.text(0.098, 0.945, "금요일 뉴욕 — 지수는 갈렸고, 칩은 4.24%를 되찾았다",
             fontsize=19, color=NAVY)
    fig.text(0.098, 0.905,
             "2026년 12월 11일(현지) 정규장 마감 · 다우 48,993.88 · S&P500 7,066.17 · 나스닥 23,587.96 · 필라델피아 반도체 9,167.84 · VIX 23.25",
             fontsize=11.2, color="#6b7280")

    for col, (title, items) in enumerate((
        ("지수", US_INDICES),
        ("S&P500 업종 ETF (11개)", US_SECTORS),
        ("반도체 ↑ · AI 인프라 ↓", US_CHIPS),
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
            if abs(v) >= 4.5:
                ax.text(v / 2.0, yi, "%+.2f%%" % v, va="center", ha="center",
                        fontsize=10.0, color="white", zorder=5)
            else:
                off = 0.28 if v >= 0 else -0.28
                ax.text(v + off, yi, "%+.2f%%" % v, va="center",
                        ha="left" if v >= 0 else "right",
                        fontsize=10.0, color=UP if v >= 0 else DOWN, zorder=5)
        lo, hi = min(vals), max(vals)
        ax.set_xlim(min(lo * 1.30, -2.6), max(hi * 1.24, 2.0))
        ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
        ax.tick_params(axis="x", colors="#6b7280", labelsize=9.8, length=0)
        ax.tick_params(axis="y", length=0)
        ax.set_title(title, fontsize=12.6, color="#0e2a47", loc="left", pad=10)
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: "%+.0f%%" % v))

    fig.text(0.098, 0.062,
             "월요일 개장 전 · 코스피200 야간선물 789.00 (+1.99%, 12/12 06:00 마감 · 고 793.50·저 768.60) · 원/달러 1,327.7원 (+6.5원) · WTI 77.20달러 (−5.75%)",
             fontsize=10.2, color=INK)
    fig.text(0.098, 0.030,
             "미 10년물 4.88% · 달러인덱스 105.51 · VIX 23.25 (−11.36%) · 브렌트 84.77달러 (−6.00%) · 국내 거래 09:00, 미국 지수 선물은 08:00 재개",
             fontsize=10.2, color=INK)
    fig.text(0.098, 0.006,
             "자료: 야후 파이낸스 일봉·한국거래소 야간시장·네이버금융 · 등락률은 12/10 종가 대비. 매수·매도 의견 없음.",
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
