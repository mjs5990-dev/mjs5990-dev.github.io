#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — 2026-12-11 장전 리포트용 차트 생성기

1) 종목 일봉 3장 (지지·저항·이동평균) — 삼현·코오롱티슈진·한국피아이엠
   데이터: 네이버 금융 일별 시세 API (data/naver-<코드>.json 캐시)
   ※ 네이버 일별 API의 당일 봉은 시간외 단일가가 고가·종가에 섞이므로,
     마지막 봉(2026-12-10)은 코스콤 정규장 시가·고가·저가·종가·거래량으로 덮어쓴다.
2) 간밤 미국 증시 요약 인포그래픽 1장 — 지수·변동성 / 반도체 / AI 인프라·빅테크

  python3 tools/make_20261211_charts.py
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
    "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
]

DATE_TAG = "2026-12-11-pre"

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
        "code": "437730",
        "name": "삼현",
        "market": "코스닥",
        "start": "2026-08-03",
        "pad": 0.09,
        "chg": 24.70,
        "res": [
            (84800, 84800, "84,800", "12/10 장중·52주 최고"),
        ],
        "sup": [
            (69100, 69300, "69,100~69,300", "12/10 시가·저가"),
            (65400, 65400, "65,400", "11/30 장중 저가"),
            (60200, 61400, "60,200~61,400", "12/7~8 종가·20일선"),
        ],
        "last": {"o": 69300, "h": 84800, "l": 69100, "c": 83300, "v": 4702078},
        "note": "12/10 정규장 종가 83,300원",
    },
    {
        "code": "950160",
        "name": "코오롱티슈진",
        "market": "코스닥",
        "start": "2026-09-01",
        "pad": 0.10,
        "chg": 30.00,
        "res": [
            (15560, 15600, "15,560~15,600", "12/3 종가·12/4 고가"),
            (14340, 14340, "14,340", "60일선"),
        ],
        "sup": [
            (13122, 13122, "13,122", "20일선"),
            (10200, 10400, "10,200~10,400", "12/9 종가·시가"),
            (8050, 8730, "8,050~8,730", "12/8 하한가·52주 최저"),
        ],
        "last": {"o": 10400, "h": 13260, "l": 10340, "c": 13260, "v": 11926455},
        "note": "12/10 정규장 상한가 13,260원",
    },
    {
        "code": "448900",
        "name": "한국피아이엠",
        "market": "코스닥",
        "start": "2026-08-03",
        "pad": 0.10,
        "chg": 20.82,
        "res": [
            (86100, 86100, "86,100", "6/17 고점"),
            (76100, 76100, "76,100", "12/10 장중 고가"),
        ],
        "sup": [
            (65200, 65500, "65,200~65,500", "12/10 시가·저가"),
            (57600, 59100, "57,600~59,100", "11/27~12/9 지지"),
            (52700, 52758, "52,700~52,758", "20일선·12/4 저가"),
        ],
        "last": {"o": 65500, "h": 76100, "l": 65200, "c": 70800, "v": 1311327},
        "note": "12/10 정규장 종가 70,800원",
    },
]

US_INDICES = [
    ("필라델피아 반도체", -4.69),
    ("나스닥100", -3.25),
    ("다우존스", -3.13),
    ("나스닥 종합", -3.03),
    ("S&P 500", -2.91),
]

US_SEMIS = [
    ("브로드컴 AVGO", 1.99),
    ("마이크론 MU", -3.97),
    ("TSMC ADR", -4.73),
    ("ASML ADR", -4.75),
    ("엔비디아 NVDA", -5.46),
    ("SK하이닉스 ADR", -6.85),
    ("AMD", -6.94),
    ("인텔 INTC", -7.42),
    ("샌디스크 SNDK", -8.54),
]

US_INFRA = [
    ("애플 AAPL", -3.08),
    ("아마존 AMZN", -2.97),
    ("마이크로소프트 MSFT", -3.56),
    ("알파벳 GOOGL", -3.74),
    ("코어위브", -6.00),
    ("캐터필러 CAT", -7.80),
    ("네비우스 NBIS", -9.90),
]


def naver(sym, start="20251201", end="20261211", refetch=False):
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

    for days, color in ((20, MA20), (60, MA60), (120, MA120)):
        series = ma[days]
        ys = [series[first + i] for i in x]
        pts = [(i, y) for i, y in zip(x, ys) if y is not None]
        ax.plot([p[0] for p in pts], [p[1] for p in pts],
                color=color, linewidth=1.7, zorder=4, solid_capstyle="round")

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

    def draw_zone(lo, hi, kind, label, note):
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
        draw_zone(z[0], z[1], z[2], z[3], z[4])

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
    fig = plt.figure(figsize=(13.2, 7.4), dpi=130)
    gs = fig.add_gridspec(1, 3, width_ratios=[1.0, 1.12, 1.12], wspace=0.60,
                          left=0.098, right=0.985, top=0.80, bottom=0.13)

    fig.text(0.098, 0.945, "간밤 뉴욕 — 금리가 아니라 '공사'가 멈췄다",
             fontsize=19, color=NAVY)
    fig.text(0.098, 0.905,
             "2026년 12월 10일(현지) 정규장 마감 · 다우 49,148.59 · S&P500 7,046.57 · 나스닥 23,334.34 · 필라델피아 반도체 8,794.95",
             fontsize=11.2, color="#6b7280")

    for col, (title, items) in enumerate((
        ("지수", US_INDICES),
        ("반도체 — 전일 상승분 반납", US_SEMIS),
        ("AI 인프라·빅테크", US_INFRA),
    )):
        ax = fig.add_subplot(gs[0, col])
        names = [n for n, _ in items][::-1]
        vals = [v for _, v in items][::-1]
        colors = [UP if v >= 0 else DOWN for v in vals]
        y = list(range(len(vals)))
        ax.barh(y, vals, color=colors, height=0.62, zorder=3)
        ax.set_yticks(y)
        ax.set_yticklabels(names, fontsize=10.6, color=INK)
        ax.axvline(0, color="#9aa3ad", linewidth=1.0, zorder=4)
        for yi, v in zip(y, vals):
            if abs(v) >= 1.4:
                ax.text(v / 2.0, yi, "%+.2f%%" % v, va="center", ha="center",
                        fontsize=10.2, color="white", zorder=5)
            else:
                off = 0.35 if v >= 0 else -0.35
                ax.text(v + off, yi, "%+.2f%%" % v, va="center",
                        ha="left" if v >= 0 else "right",
                        fontsize=10.2, color=UP if v >= 0 else DOWN, zorder=5)
        lo, hi = min(vals), max(vals)
        ax.set_xlim(min(lo * 1.18, -1.0), max(hi * 1.18, 1.2))
        ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
        ax.tick_params(axis="x", colors="#6b7280", labelsize=9.8, length=0)
        ax.tick_params(axis="y", length=0)
        ax.set_title(title, fontsize=12.6, color="#0e2a47", loc="left", pad=10)
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: "%+.0f%%" % v))

    fig.text(0.098, 0.052,
             "미 11월 CPI 3.7%(전월 −0.1%)·근원 2.9% · 1월 인상 확률 78.1% · 미 10년물 4.929% · 달러인덱스 105.75 · VIX 25.68",
             fontsize=10.4, color=INK)
    fig.text(0.098, 0.022,
             "자료: 서울신문·뉴스핌·이투데이·CNBC·인베스팅닷컴 정규장 종가 · 등락률은 12/9 종가 대비. 매수·매도 의견 없음.",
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
    for s in STOCKS:
        naver(s["code"], refetch=args.refetch)
    for s in STOCKS:
        draw(s)
    draw_us_summary()


if __name__ == "__main__":
    main()
