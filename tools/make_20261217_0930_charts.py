#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — 2026-12-17 09:30 장중 시황용 차트 생성기

1) 코스피·코스닥 09:00~09:47 분봉 (시가 5,192.30 → 09:14 저점 5,114.63 → 09:47 5,137.76)
2) 업종 등락률 상위 8·하위 6 (상승/하락 종목 수 병기)
3) 09:47 상승률 상위 주도주 8종목 — 등락률 + 거래대금
4) 왼쪽: 반도체 소재·부품·장비 8종목 등락률 + 거래대금 / 오른쪽: 현대해상 09:00~09:46 분봉

  python3 tools/make_20261217_0930_charts.py
"""

import json
import os
from datetime import datetime

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.ticker import FuncFormatter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "assets", "charts")
SRC = "/workspace/tmp/mk1217/data"

FONT_CANDIDATES = [
    "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
]

INK = "#16202c"
NAVY = "#0e2a47"
GRID = "#e6e2d9"
UP = "#c02b26"
DOWN = "#1a5fa8"
RES = "#d9741a"
SUP = "#1f8a4c"
GREY = "#6b7480"

TAG = "2026-12-17-intraday-0930"
PREV_KOSPI = 5039.69
PREV_KOSDAQ = 732.52
MA20_KOSPI = 5103.54
MA5_KOSPI = 5119.28
MA5_KOSDAQ = 729.77
TODAY = (2026, 12, 17)


def setup_font():
    have = {f.name for f in fm.fontManager.ttflist}
    for fam in ("Noto Sans CJK KR", "NanumGothic", "Malgun Gothic", "WenQuanYi Zen Hei"):
        if fam in have:
            plt.rcParams["font.family"] = fam
            break
    else:
        for path in FONT_CANDIDATES:
            if os.path.exists(path):
                fm.fontManager.addfont(path)
                plt.rcParams["font.family"] = fm.FontProperties(fname=path).get_name()
                break
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["figure.dpi"] = 100
    plt.rcParams["savefig.dpi"] = 240


def save(fig, name):
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, name)
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("saved", path)


def load_min(name):
    rows = json.load(open(os.path.join(SRC, name + ".json")))
    if isinstance(rows, dict):
        rows = rows.get("priceInfo", [])
    return [(datetime.strptime(r["localDateTime"], "%Y%m%d%H%M%S"), float(r["currentPrice"])) for r in rows]


def load_min_full(name):
    rows = json.load(open(os.path.join(SRC, name + ".json")))
    if isinstance(rows, dict):
        rows = rows.get("priceInfo", [])
    return [(datetime.strptime(r["localDateTime"], "%Y%m%d%H%M%S"), float(r["currentPrice"]),
             float(r["lowPrice"]), float(r["highPrice"])) for r in rows]


_STOCKS = None


def stock_row(name):
    global _STOCKS
    if _STOCKS is None:
        s = json.load(open(os.path.join(SRC, "stocks_p2.json")))
        _STOCKS = []
        for mkt in s:
            for r in s[mkt]:
                _STOCKS.append({
                    "name": r["stockName"], "market": mkt, "code": r["itemCode"], "price": r["closePrice"],
                    "pct": float(str(r["fluctuationsRatio"]).replace("+", "").replace(",", "")),
                    "tv": (float(str(r["accumulatedTradingValue"]).replace(",", "")) / 100.0) if str(r["accumulatedTradingValue"]).replace(",", "").strip() not in ("-", "", "N/A") else 0.0,
                    "mcap": r.get("marketValue")})
    for r in _STOCKS:
        if r["name"] == name:
            return r
    raise KeyError(name)


# ── 그림 1. 코스피·코스닥 09:00~09:47 ─────────────────────────────────────
def chart_index():
    kospi = load_min("min_kospi_p2")
    kosdaq = load_min("min_kosdaq_p2")
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13.0, 9.8), gridspec_kw={"height_ratios": [1.25, 1]})
    fig.patch.set_facecolor("white")

    x1 = [t for t, _ in kospi]
    y1 = [v for _, v in kospi]
    ax1.plot(x1, y1, color=NAVY, lw=2.1, zorder=4)
    ax1.axhline(MA20_KOSPI, color=SUP, ls=(0, (5, 3)), lw=1.3, zorder=2)
    ax1.text(x1[-1], MA20_KOSPI - 4.0, "20일선 5,103.54", fontsize=9.4, color=SUP, va="top", ha="right",
             bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none"))
    ax1.axhline(MA5_KOSPI, color="#7fbf92", ls=(0, (3, 2)), lw=1.1, zorder=2)
    ax1.text(x1[0], MA5_KOSPI - 3.0, "5일선 5,119.28", fontsize=9.0, color="#3f8a57", va="top", ha="left",
             bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none"))
    ax1.axhline(PREV_KOSPI, color="#9aa3ad", ls=(0, (2, 2)), lw=1.1, zorder=2)
    ax1.text(x1[0], PREV_KOSPI + 5.0, "전일 종가 5,039.69", fontsize=9.2, color=GREY, va="bottom", ha="left")

    lo_i = max(range(len(y1)), key=lambda i: -y1[i])
    hi_i = max(range(len(y1)), key=lambda i: y1[i])
    ax1.scatter([x1[lo_i]], [y1[lo_i]], s=46, color=DOWN, zorder=7)
    ax1.annotate("09:14 저점 5,114.63 (+1.49%)", xy=(x1[lo_i], y1[lo_i]), xytext=(16, -26),
                 textcoords="offset points", fontsize=9.6, color=DOWN, ha="left", va="top",
                 bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.9))
    ax1.scatter([x1[hi_i]], [y1[hi_i]], s=44, color=RES, zorder=7)
    ax1.set_ylim(5015, 5225)
    ax1.text(0.015, 0.965,
             "09:00 시가 5,192.30 (+3.03%) · 09:14 저점 5,114.63\n"
             "09:47 5,137.76 (+1.95%) · 5일선 5,119.28 위 18.48p · 20일선 5,103.54 위 34.22p",
             transform=ax1.transAxes, fontsize=9.6, color="#4a5460", ha="left", va="top", linespacing=1.5,
             bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#e0dbd2", alpha=0.94))

    ax1.scatter([x1[-1]], [y1[-1]], s=58, color=UP, zorder=8)
    ax1.annotate("%s 1분봉 %s" % (x1[-1].strftime("%H:%M"), format(y1[-1], ",.2f")),
                 xy=(x1[-1], y1[-1]), xytext=(10, 14), textcoords="offset points",
                 fontsize=10.2, color=UP, fontweight="bold", ha="right", va="bottom")
    ax1.set_ylabel("코스피", fontsize=10.5, labelpad=8)
    ax1.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax1.grid(axis="y", color=GRID, lw=0.9)
    ax1.set_axisbelow(True)
    for spine in ("top", "right"):
        ax1.spines[spine].set_visible(False)
    ax1.set_title("코스피 — 5,192.30으로 갭업 출발, 09:14 5,114.63까지 되돌린 뒤 09:47 5,137.76 (+1.95%)",
                  fontsize=12.4, color=NAVY, fontweight="bold", pad=12, loc="left")

    x2 = [t for t, _ in kosdaq]
    y2 = [v for _, v in kosdaq]
    ax2.plot(x2, y2, color="#2b6f6a", lw=2.1, zorder=4)
    ax2.axhline(MA5_KOSDAQ, color=SUP, ls=(0, (5, 3)), lw=1.2, zorder=2)
    ax2.text(x2[0], MA5_KOSDAQ - 0.5, "5일선 729.77", fontsize=9.2, color=SUP, va="top", ha="left")
    ax2.axhline(PREV_KOSDAQ, color="#9aa3ad", ls=(0, (2, 2)), lw=1.1, zorder=2)
    ax2.text(x2[-1], PREV_KOSDAQ + 0.5, "전일 종가 732.52", fontsize=9.2, color=GREY, va="bottom", ha="right")

    hi2 = max(range(len(y2)), key=lambda i: y2[i])
    lo2 = min(range(len(y2)), key=lambda i: y2[i])
    ax2.set_ylim(726.5, 749.0)
    ax2.scatter([x2[hi2]], [y2[hi2]], s=44, color=RES, zorder=7)
    ax2.annotate("%s 고점 %.2f" % (x2[hi2].strftime("%H:%M"), y2[hi2]),
                 xy=(x2[hi2], y2[hi2]), xytext=(10, 8), textcoords="offset points",
                 fontsize=9.5, color=RES, ha="left", va="bottom")
    ax2.scatter([x2[lo2]], [y2[lo2]], s=40, color=DOWN, zorder=7)
    ax2.annotate("%s 저점 %.2f (틱 736.43)" % (x2[lo2].strftime("%H:%M"), y2[lo2]),
                 xy=(x2[lo2], y2[lo2]), xytext=(10, -14), textcoords="offset points",
                 fontsize=9.5, color=DOWN, ha="left", va="top")
    ax2.scatter([x2[-1]], [y2[-1]], s=54, color=UP, zorder=8)
    ax2.annotate("%s %.2f" % (x2[-1].strftime("%H:%M"), y2[-1]),
                 xy=(x2[-1], y2[-1]), xytext=(8, 12), textcoords="offset points",
                 fontsize=10.2, color=UP, fontweight="bold", ha="right", va="bottom")
    ax2.set_ylabel("코스닥", fontsize=10.5, labelpad=8)
    ax2.grid(axis="y", color=GRID, lw=0.9)
    ax2.set_axisbelow(True)
    for spine in ("top", "right"):
        ax2.spines[spine].set_visible(False)
    ax2.set_title("코스닥 — 741.91로 출발, 09:05 고점 745.21 → 09:37 저점 736.43 → 09:47 739.76 (+0.99%)",
                  fontsize=11.8, color="#1b4f4b", fontweight="bold", pad=10, loc="left")

    end = datetime(*TODAY, 9, 55)
    start = datetime(*TODAY, 8, 58)
    ax1.set_xlim(start, end)
    ax2.set_xlim(start, end)
    ticks = [datetime(*TODAY, 9, m) for m in range(0, 50, 5)]
    for a in (ax1, ax2):
        a.set_xticks(ticks)
        a.set_xticklabels([t.strftime("%H:%M") for t in ticks], fontsize=9.4)
    fig.text(0.01, -0.01,
             "1분봉 종가. 표의 실시간 값(5,137.76)과는 집계 시점이 달라 소수점·포인트가 다를 수 있습니다.",
             fontsize=8.8, color=GREY)
    save(fig, TAG + "-index.png")


# ── 그림 2. 업종 등락률 ────────────────────────────────────────────────────
def chart_sectors():
    ind = json.load(open(os.path.join(SRC, "industry_p2.json")))
    rows = ind["groups"]

    def rate(r):
        try:
            return float(str(r["changeRate"]).replace("+", "").replace(",", ""))
        except Exception:
            return 0.0

    up = sorted(rows, key=rate, reverse=True)[:8]
    down = sorted(rows, key=rate)[:6]
    sel = list(reversed(down)) + list(reversed(up))
    labels, vals, cols = [], [], []
    for r in sel:
        labels.append("%s  (%s↑/%s↓)" % (r["name"], r.get("riseCount", 0), r.get("fallCount", 0)))
        v = rate(r)
        vals.append(v)
        cols.append(UP if v > 0 else DOWN)

    fig, ax = plt.subplots(figsize=(11.8, 7.2))
    fig.patch.set_facecolor("white")
    ypos = list(range(len(sel)))
    ax.barh(ypos, vals, color=cols, height=0.6, zorder=3)
    ax.set_yticks(ypos)
    ax.set_yticklabels(labels, fontsize=9.8)
    ax.tick_params(axis="y", length=0)
    ax.axvline(0, color="#8b939c", lw=1.0, zorder=4)
    for i, v in enumerate(vals):
        off = 0.10 if v >= 0 else -0.10
        ha = "left" if v >= 0 else "right"
        ax.text(v + off, i, "%+.2f%%" % v, va="center", ha=ha, fontsize=9.8,
                color=cols[i], fontweight="bold")
    ax.set_xlim(-3.6, 6.9)
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.set_xlabel("업종 등락률 (12월 17일 09:47, 79개 업종 가운데 52개 상승·26개 하락)", fontsize=10, labelpad=8)
    ax.set_title("업종 1위는 소프트웨어 %+.2f%% — %s %+.2f%%가 최하위"
                 % (rate(up[0]), down[0]["name"], rate(down[0])),
                 fontsize=12.4, color=NAVY, fontweight="bold", pad=12, loc="left")
    fig.text(0.01, -0.02,
             "괄호는 업종 내 상승/하락 종목 수(네이버금융 업종 분류). 생명보험·판매업체는 3~9종목짜리 업종이라 등락률 해석에 주의가 필요합니다.",
             fontsize=8.7, color=GREY)
    save(fig, TAG + "-sectors.png")


# ── 그림 3. 주도주 등락률 + 거래대금 ──────────────────────────────────────
def chart_leaders():
    names = ["피엔티엠에스", "삼기", "대호특수강", "자화전자", "현대해상", "미코", "안랩", "엑시콘"]
    items = []
    for n in names:
        r = stock_row(n)
        items.append((n, r["pct"], r["tv"]))
    items.sort(key=lambda z: -z[1])
    fig, ax = plt.subplots(figsize=(12.8, 6.8))
    fig.patch.set_facecolor("white")
    ys = list(range(len(items)))[::-1]
    vals = [v for _, v, _ in items]
    ax.barh(ys, vals, color=UP, height=0.56, zorder=3)
    ax.set_yticks(ys)
    ax.set_yticklabels([n for n, _, _ in items], fontsize=10.8)
    ax.tick_params(axis="y", length=0)
    for y, (n, v, tv) in zip(ys, items):
        if v >= 8:
            ax.text(v - 0.7, y, "+%.2f%%" % v, va="center", ha="right", fontsize=10.2,
                    color="white", fontweight="bold")
        else:
            ax.text(v + 0.5, y, "+%.2f%%" % v, va="center", ha="left", fontsize=10.2,
                    color=UP, fontweight="bold")
        ax.text(34.0, y, "%s억" % format(int(tv), ","), va="center", ha="right", fontsize=10.0, color=NAVY)
    ax.text(34.0, len(items) - 0.32, "거래대금", va="center", ha="right", fontsize=9.4, color=GREY)
    ax.set_xlim(0, 34.8)
    ax.set_xticks([0, 10, 20, 30])
    ax.set_xticklabels(["0%", "+10%", "+20%", "+30%"], fontsize=9.4)
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.set_title("09:47 주도주 — 상한가 5종 가운데 삼기 77억, 대금 1위는 안랩 1,252억",
                 fontsize=12.2, color=NAVY, fontweight="bold", pad=12, loc="left")
    fig.text(0.01, -0.02,
             "등락률은 전일 종가 대비, 거래대금은 정규장 누적(한국거래소 집계·네이버금융). 매수·매도 의견이 아닙니다.",
             fontsize=8.7, color=GREY)
    save(fig, TAG + "-leaders.png")


# ── 그림 4. 반도체 소재·부품·장비 + 현대해상 분봉 ─────────────────────────
def chart_semis_and_hyundai():
    names = ["예스티", "미코", "프로텍", "엑시콘", "제우스", "케이씨텍", "테스", "원익IPS"]
    rows = [(n, stock_row(n)) for n in names]
    rows.sort(key=lambda z: -z[1]["pct"])

    fig, (ax2, ax) = plt.subplots(1, 2, figsize=(14.4, 7.0), gridspec_kw={"width_ratios": [1.0, 1.0]})
    fig.patch.set_facecolor("white")

    ys2 = list(range(len(rows)))[::-1]
    vals = [r["pct"] for _, r in rows]
    ax2.barh(ys2, vals, color=UP, height=0.6, zorder=3)
    ax2.set_yticks(ys2)
    ax2.set_yticklabels(["%s" % n for n, _ in rows], fontsize=9.8)
    ax2.tick_params(axis="y", length=0)
    ax2.axvline(0, color="#8b939c", lw=1.0, zorder=4)
    for y, (n, r) in zip(ys2, rows):
        if r["pct"] >= 20:
            ax2.text(r["pct"] - 0.6, y, "%+.2f%%" % r["pct"], va="center", ha="right", fontsize=9.2,
                     color="white", fontweight="bold")
        else:
            ax2.text(r["pct"] + 0.4, y, "%+.2f%%" % r["pct"], va="center", ha="left", fontsize=9.2,
                     color=UP, fontweight="bold")
        ax2.text(24.0, y, "%s억" % format(int(r["tv"]), ","), va="center", ha="right", fontsize=8.8, color=NAVY)
    ax2.text(24.0, len(rows) - 0.3, "거래대금", va="center", ha="right", fontsize=8.8, color=GREY)
    ax2.set_xlim(0, 24.5)
    ax2.set_xticks([0, 5, 10, 15])
    ax2.set_xticklabels(["0%", "+5%", "+10%", "+15%"], fontsize=9.0)
    ax2.grid(axis="x", color=GRID, lw=0.9)
    ax2.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax2.spines[spine].set_visible(False)
    ax2.set_title("간밤 SOX +5.99% — 반도체 소재·부품·장비 8종목", fontsize=11.8,
                  color=NAVY, fontweight="bold", pad=10, loc="left")

    mins = load_min_full("m_hyundai_p2")
    xs = [datetime(*TODAY, 9, 0)] + [t for t, _, _, _ in mins]
    ys3 = [38550.0] + [v for _, v, _, _ in mins]
    ax.plot(xs, ys3, color="#8e2f2a", lw=2.0, zorder=5)
    ax.axhline(38650, color="#9aa3ad", ls=(0, (2, 2)), lw=1.1, zorder=2)
    ax.text(xs[0], 38650 + 200, "전일 종가 38,650원", fontsize=9.2, color=GREY, va="bottom", ha="left")
    ax.text(0.34, 0.30, "09:47 44,900원 (+16.17%)\n시가·저가 38,550원\n고가 45,400원(09:43)\n거래대금 166억",
            transform=ax.transAxes, fontsize=9.6, color="#7d2b27", va="top", ha="left", linespacing=1.6,
            bbox=dict(boxstyle="round,pad=0.34", fc="white", ec="#e3c9c6", alpha=0.96))
    ax.set_ylim(37600, 47000)
    ax.set_yticks([38000, 40000, 42000, 44000, 46000])
    ax.set_ylabel("현대해상(원)", fontsize=10.2, labelpad=8)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax.grid(axis="y", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.set_title("현대해상 — 38,550원에 열어 09:43 45,400원까지, 해약환급금준비금 완화 기대", fontsize=11.8,
                 color=NAVY, fontweight="bold", pad=10, loc="left")
    ticks = [datetime(*TODAY, 9, m) for m in range(0, 50, 10)]
    ax.set_xticks(ticks)
    ax.set_xticklabels([t.strftime("%H:%M") for t in ticks], fontsize=9.4)
    ax.set_xlim(datetime(*TODAY, 8, 58), datetime(*TODAY, 9, 50))

    fig.text(0.01, -0.02,
             "왼쪽은 09:47 등락률(전일 종가 대비)과 정규장 누적 거래대금. 오른쪽은 현대해상 1분봉 종가(시가 38,550원은 실시간 값). 매수·매도 의견이 아닙니다.",
             fontsize=8.6, color=GREY)
    save(fig, TAG + "-semis.png")


if __name__ == "__main__":
    setup_font()
    chart_index()
    chart_sectors()
    chart_leaders()
    chart_semis_and_hyundai()
