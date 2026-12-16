#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — 2026-12-16 11:30 장중 시황용 차트 생성기

1) 코스피·코스닥 09:00~11:37 분봉 (4,862.12 저점 → 4,999.00)
2) 업종 등락률 상위 8·하위 7 (상승/하락 종목 수 병기)
3) 11:37 상승률 상위 주도주 9종목 — 등락률 + 거래대금
4) 왼쪽: 삼성전자·SK하이닉스·삼성전기 1분봉(전일 종가 대비 %) / 오른쪽: 엔키화이트햇 분봉

  python3 tools/make_20261216_1130_charts.py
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
SRC = "/workspace/tmp/mk1216b/data"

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

TAG = "2026-12-16-intraday-1130"
PREV_KOSPI = 5010.04
PREV_KOSDAQ = 740.52
MA20_KOSPI = 5104.93
MA5_KOSPI = 5163.51
MA5_KOSDAQ = 728.20
MA20_KOSDAQ = 702.79
TODAY = (2026, 12, 16)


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


def rows_of(name):
    d = json.load(open(os.path.join(SRC, name + ".json")))
    if isinstance(d, dict):
        d = d.get("priceInfo", [])
    return d


def load_min(name):
    return [(datetime.strptime(r["localDateTime"], "%Y%m%d%H%M%S"), float(r["currentPrice"])) for r in rows_of(name)]


def stock_row(name):
    s = json.load(open(os.path.join(SRC, "stocks_p3.json")))
    for mkt in s:
        for r in s[mkt]:
            if r["stockName"] == name:
                return {"name": name, "market": mkt, "code": r["itemCode"], "price": r["closePrice"],
                        "pct": float(str(r["fluctuationsRatio"]).replace("+", "").replace(",", "")),
                        "tv": float(str(r["accumulatedTradingValue"]).replace(",", "")) / 100.0,
                        "mcap": r.get("marketValue")}
    raise KeyError(name)


# ── 그림 1. 코스피·코스닥 09:00~11:37 ─────────────────────────────────────
def chart_index():
    kospi = load_min("min_kospi_p3b")
    kosdaq = load_min("min_kosdaq_p3b")
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13.0, 10.0), gridspec_kw={"height_ratios": [1.3, 1]})
    fig.patch.set_facecolor("white")

    x1 = [t for t, _ in kospi]
    y1 = [v for _, v in kospi]
    ax1.plot(x1, y1, color=NAVY, lw=2.1, zorder=4)
    ax1.axhline(MA20_KOSPI, color=SUP, ls=(0, (5, 3)), lw=1.3, zorder=2)
    ax1.text(x1[-1], MA20_KOSPI + 4.0, "20일선 5,104.93", fontsize=9.4, color=SUP, va="bottom", ha="right",
             bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none"))
    ax1.axhline(PREV_KOSPI, color="#9aa3ad", ls=(0, (2, 2)), lw=1.1, zorder=2)
    ax1.text(x1[0], PREV_KOSPI + 4.0, "전일 종가 5,010.04", fontsize=9.2, color=GREY, va="bottom", ha="left")
    ax1.axhline(5000, color="#5b6570", ls=(0, (1, 2)), lw=1.0, zorder=2)
    ax1.text(x1[0], 5004.0, "5,000", fontsize=9.0, color="#5b6570", va="bottom", ha="left")

    lo_i = min(range(len(y1)), key=lambda i: y1[i])
    ax1.scatter([x1[lo_i]], [y1[lo_i]], s=46, color=DOWN, zorder=7)
    ax1.annotate("09:11 저점 4,862.12 (−2.95%)", xy=(x1[lo_i], y1[lo_i]), xytext=(14, 12),
                 textcoords="offset points", fontsize=9.4, color=DOWN, ha="left", va="bottom",
                 bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.9))
    ax1.set_ylim(4838, 5190)
    ax1.text(0.015, 0.965,
             "09:00 시가 4,883.31 (−2.53%) · 09:11 저점 4,862.12 (−2.95%)\n"
             "11:37 4,999.00 (−0.22%) · 저점에서 +136.88p · 20일선 아래 105.93p",
             transform=ax1.transAxes, fontsize=9.6, color="#4a5460", ha="left", va="top", linespacing=1.5,
             bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#e0dbd2", alpha=0.94))

    ax1.scatter([x1[-1]], [y1[-1]], s=58, color=UP, zorder=8)
    ax1.annotate("%s 1분봉 %s\n(%+.2f%%)" % (x1[-1].strftime("%H:%M"), format(y1[-1], ",.2f"),
                                      (y1[-1] / PREV_KOSPI - 1) * 100),
                 xy=(x1[-1], y1[-1]), xytext=(12, 2), textcoords="offset points",
                 fontsize=10.2, color=UP, fontweight="bold", ha="left", va="bottom")
    ax1.set_ylabel("코스피", fontsize=10.5, labelpad=8)
    ax1.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax1.grid(axis="y", color=GRID, lw=0.9)
    ax1.set_axisbelow(True)
    for spine in ("top", "right"):
        ax1.spines[spine].set_visible(False)
    ax1.set_title("코스피 — 4,862.12로 열었다가 2시간 반 만에 4,999.00, 5,000까지 1.00p",
                  fontsize=12.4, color=NAVY, fontweight="bold", pad=12, loc="left")

    x2 = [t for t, _ in kosdaq]
    y2 = [v for _, v in kosdaq]
    ax2.plot(x2, y2, color="#2b6f6a", lw=2.1, zorder=4)
    ax2.axhline(MA5_KOSDAQ, color=SUP, ls=(0, (5, 3)), lw=1.2, zorder=2)
    ax2.text(x2[-1], MA5_KOSDAQ + 0.45, "5일선 728.20", fontsize=9.2, color=SUP, va="bottom", ha="right",
             bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none"))
    ax2.axhline(PREV_KOSDAQ, color="#9aa3ad", ls=(0, (2, 2)), lw=1.1, zorder=2)
    ax2.text(x2[0], PREV_KOSDAQ + 0.45, "전일 종가 740.52", fontsize=9.2, color=GREY, va="bottom", ha="left")

    hi2 = max(range(len(y2)), key=lambda i: y2[i])
    lo2 = min(range(len(y2)), key=lambda i: y2[i])
    ax2.set_ylim(719.5, 744.5)
    ax2.scatter([x2[hi2]], [y2[hi2]], s=44, color=RES, zorder=7)
    ax2.annotate("%s 고점 %.2f" % (x2[hi2].strftime("%H:%M"), y2[hi2]),
                 xy=(x2[hi2], y2[hi2]), xytext=(10, 6), textcoords="offset points",
                 fontsize=9.5, color=RES, ha="left", va="bottom")
    ax2.scatter([x2[lo2]], [y2[lo2]], s=40, color=DOWN, zorder=7)
    ax2.annotate("%s 저점 %.2f" % (x2[lo2].strftime("%H:%M"), y2[lo2]),
                 xy=(x2[lo2], y2[lo2]), xytext=(10, -12), textcoords="offset points",
                 fontsize=9.5, color=DOWN, ha="left", va="top")
    ax2.scatter([x2[-1]], [y2[-1]], s=54, color=UP, zorder=8)
    ax2.annotate("%s %.2f (%+.2f%%)" % (x2[-1].strftime("%H:%M"), y2[-1], (y2[-1] / PREV_KOSDAQ - 1) * 100),
                 xy=(x2[-1], y2[-1]), xytext=(12, 2), textcoords="offset points",
                 fontsize=10.2, color=UP, fontweight="bold", ha="left", va="bottom")
    ax2.set_ylabel("코스닥", fontsize=10.5, labelpad=8)
    ax2.grid(axis="y", color=GRID, lw=0.9)
    ax2.set_axisbelow(True)
    for spine in ("top", "right"):
        ax2.spines[spine].set_visible(False)
    ax2.set_title("코스닥 — 723.66까지 밀린 뒤 5일선(728.20) 위로 돌아와 11:37 731.32",fontsize=11.8, color="#1b4f4b", fontweight="bold", pad=10, loc="left")

    end = datetime(*TODAY, 11, 40)
    start = datetime(*TODAY, 8, 58)
    ax1.set_xlim(start, end)
    ax2.set_xlim(start, end)
    ticks = [datetime(*TODAY, h, m) for h, m in
             [(9, 0), (9, 30), (10, 0), (10, 30), (11, 0), (11, 30)]]
    for a in (ax1, ax2):
        a.set_xticks(ticks)
        a.set_xticklabels([t.strftime("%H:%M") for t in ticks], fontsize=9.4)
    fig.text(0.01, -0.01,
             "1분봉 종가. 표의 실시간 값(코스피 4,999.00)과는 집계 시점이 달라 1분봉 마지막 값이 5,000.41로 다릅니다.",
             fontsize=8.8, color=GREY)
    save(fig, TAG + "-index.png")


# ── 그림 2. 업종 등락률 ────────────────────────────────────────────────────
def chart_sectors():
    ind = json.load(open(os.path.join(SRC, "industry_p3.json")))
    rows = ind["groups"]

    def rate(r):
        try:
            return float(str(r["changeRate"]).replace("+", "").replace(",", ""))
        except Exception:
            return 0.0

    up = sorted(rows, key=rate, reverse=True)[:8]
    down = sorted(rows, key=rate)[:7]
    sel = list(reversed(down)) + list(reversed(up))
    labels, vals, cols = [], [], []
    for r in sel:
        labels.append("%s  (%s↑/%s↓)" % (r["name"], r.get("riseCount", 0), r.get("fallCount", 0)))
        v = rate(r)
        vals.append(v)
        cols.append(UP if v > 0 else DOWN)

    fig, ax = plt.subplots(figsize=(11.8, 7.6))
    fig.patch.set_facecolor("white")
    ypos = list(range(len(sel)))
    ax.barh(ypos, vals, color=cols, height=0.6, zorder=3)
    ax.set_yticks(ypos)
    ax.set_yticklabels(labels, fontsize=9.8)
    ax.axvline(0, color="#8b939c", lw=1.0, zorder=4)
    for i, v in enumerate(vals):
        off = 0.08 if v >= 0 else -0.08
        ha = "left" if v >= 0 else "right"
        ax.text(v + off, i, "%+.2f%%" % v, va="center", ha=ha, fontsize=9.8,
                color=cols[i], fontweight="bold")
    ax.set_xlim(-7.2, 3.4)
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.set_xlabel("업종 등락률 (12월 16일 11:37, 79개 업종 가운데 16개 상승·62개 하락)", fontsize=10, labelpad=8)
    ax.set_title("업종 1위는 항공사 %+.2f%% — 최하위는 무역회사와판매업체 %+.2f%%"
                 % (rate(up[0]), rate(down[0])),
                 fontsize=12.4, color=NAVY, fontweight="bold", pad=12, loc="left")
    fig.text(0.01, -0.02,
             "괄호는 업종 내 상승/하락 종목 수(네이버금융 업종 분류). 종목이 1~8개뿐인 업종은 한두 종목으로 등락률이 만들어집니다.",
             fontsize=8.7, color=GREY)
    save(fig, TAG + "-sectors.png")


# ── 그림 3. 주도주 등락률 + 거래대금 ──────────────────────────────────────
def chart_leaders():
    names = ["넥스트칩", "코츠테크놀로지", "스마트레이더시스템", "퓨런티어", "루멘스바이오스",
             "유수홀딩스", "웹케시", "엔키화이트햇", "디티에스"]
    items = []
    for n in names:
        r = stock_row(n)
        items.append((n, r["pct"], r["tv"]))
    items.sort(key=lambda z: -z[1])
    fig, ax = plt.subplots(figsize=(12.8, 7.0))
    fig.patch.set_facecolor("white")
    ys = list(range(len(items)))[::-1]
    vals = [v for _, v, _ in items]
    ax.barh(ys, vals, color=UP, height=0.56, zorder=3)
    ax.set_yticks(ys)
    ax.set_yticklabels([n for n, _, _ in items], fontsize=10.8)
    for y, (n, v, tv) in zip(ys, items):
        if v >= 12:
            ax.text(v - 0.7, y, "+%.2f%%" % v, va="center", ha="right", fontsize=10.2,
                    color="white", fontweight="bold")
        else:
            ax.text(v + 0.5, y, "+%.2f%%" % v, va="center", ha="left", fontsize=10.2,
                    color=UP, fontweight="bold")
        ax.text(35.0, y, "%s억" % format(int(tv), ","), va="center", ha="right", fontsize=10.0, color=NAVY)
    ax.text(35.0, len(items) - 0.32, "거래대금", va="center", ha="right", fontsize=9.4, color=GREY)
    ax.set_xlim(0, 36)
    ax.set_xticks([0, 10, 20, 30])
    ax.set_xticklabels(["0%", "+10%", "+20%", "+30%"], fontsize=9.4)
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.set_title("11:37 주도주 — 상한가는 넥스트칩·코츠테크놀로지·스마트레이더시스템·퓨런티어, 대금 1위는 엔키화이트햇 6,090억",
                 fontsize=11.4, color=NAVY, fontweight="bold", pad=12, loc="left")
    fig.text(0.01, -0.02,
             "등락률은 전일 종가 대비, 거래대금은 정규장 누적(한국거래소 집계·네이버금융). 매수·매도 의견이 아닙니다.",
             fontsize=8.7, color=GREY)
    save(fig, TAG + "-leaders.png")


# ── 그림 4. 반도체 3종 % 분봉 + 엔키화이트햇 분봉 ─────────────────────────
def chart_semis_and_enki():
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(14.6, 7.2), gridspec_kw={"width_ratios": [1.0, 1.0]})
    fig.patch.set_facecolor("white")

    prev = {"m_samsung": 171700.0, "m_hynix": 1155000.0, "m_semco": 909000.0}
    names = {"m_samsung": ("삼성전자", "#c02b26", 0), "m_hynix": ("SK하이닉스", "#0e2a47", 9),
             "m_semco": ("삼성전기", "#1f8a4c", -9)}
    for key, (label, color, dy) in names.items():
        rows = load_min(key)
        xs = [t for t, _ in rows]
        ys = [(v / prev[key] - 1) * 100 for _, v in rows]
        ax.plot(xs, ys, color=color, lw=1.9, label=label, zorder=4)
        ax.annotate("%s %+.2f%%" % (label, ys[-1]), xy=(xs[-1], ys[-1]), xytext=(10, dy),
                    textcoords="offset points", fontsize=9.6, color=color, va="center", ha="left",
                    fontweight="bold")
    ax.axhline(0, color="#8b939c", lw=1.0, zorder=3)
    ax.set_ylim(-5.6, 4.6)
    ax.set_xlim(datetime(*TODAY, 8, 58), datetime(*TODAY, 12, 20))
    ticks = [datetime(*TODAY, h, m) for h, m in [(9, 0), (9, 30), (10, 0), (10, 30), (11, 0), (11, 30)]]
    ax.set_xticks(ticks)
    ax.set_xticklabels([t.strftime("%H:%M") for t in ticks], fontsize=9.2)
    ax.set_ylabel("전일 종가 대비 (%)", fontsize=10, labelpad=8)
    ax.grid(axis="y", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.legend(loc="lower right", fontsize=9.2, frameon=True, facecolor="white", edgecolor="#e3ded5",
              bbox_to_anchor=(1.0, 0.13))
    ax.text(0.015, 0.035,
            "09:11 저점에서 삼성전자 −2.91%·SK하이닉스 −4.68%·삼성전기 −4.51%\n"
            "11:37 1분봉 삼성전자 −0.17%·SK하이닉스 +0.52%·삼성전기 +2.97%",
            transform=ax.transAxes, fontsize=9.2, color="#4a5460", ha="left", va="bottom", linespacing=1.5,
            bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#e0dbd2", alpha=0.95))
    ax.set_title("코스피를 되돌린 쪽 — 반도체 3종의 오전", fontsize=11.8, color=NAVY,
                 fontweight="bold", pad=10, loc="left")

    rows = load_min("m_enki")
    xs = [t for t, _ in rows]
    ys = [v for _, v in rows]
    ax2.plot(xs, ys, color="#8e2f2a", lw=2.0, zorder=5)
    ax2.axhline(73800, color=GREY, ls=(0, (2, 2)), lw=1.1, zorder=2)
    ax2.text(xs[-1], 73400, "전일 종가 73,800", fontsize=9.2, color=GREY, va="top", ha="right",
             bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.85))
    ax2.axhline(88400, color=RES, ls=(0, (4, 2)), lw=1.3, zorder=3)
    ax2.text(xs[0], 88700, "당일 고가(틱) 88,400 = +19.8%", fontsize=9.2, color=RES, va="bottom", ha="left")
    ax2.set_ylim(68600, 90000)
    ax2.set_xlim(datetime(*TODAY, 8, 58), datetime(*TODAY, 11, 52))
    ax2.set_xticks(ticks)
    ax2.set_xticklabels([t.strftime("%H:%M") for t in ticks], fontsize=9.2)
    ax2.set_ylabel("엔키화이트햇(원)", fontsize=10, labelpad=8)
    ax2.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax2.grid(axis="y", color=GRID, lw=0.9)
    ax2.set_axisbelow(True)
    for spine in ("top", "right"):
        ax2.spines[spine].set_visible(False)
    ax2.text(0.52, 0.055,
             "거래대금 6,090억 = 코스닥 전체의 14.3%",
             transform=ax2.transAxes, fontsize=9.2, color="#7d2b27", ha="left", va="bottom",
             bbox=dict(boxstyle="round,pad=0.28", fc="white", ec="#e3c9c6", alpha=0.95))
    ax2.set_title("엔키화이트햇 — 09:39 70,400에서 11:12 87,700, 11:37 81,500", fontsize=11.8, color="#7d2b27",
                  fontweight="bold", pad=10, loc="left")

    fig.text(0.01, -0.02,
             "왼쪽은 1분봉 종가를 전일 종가(삼성전자 171,700·SK하이닉스 1,155,000·삼성전기 909,000원) 대비 %로 환산한 값. "
             "오른쪽은 엔키화이트햇 1분봉(원). 매수·매도 의견이 아닙니다.",
             fontsize=8.5, color=GREY)
    save(fig, TAG + "-semis.png")


if __name__ == "__main__":
    setup_font()
    chart_index()
    chart_sectors()
    chart_leaders()
    chart_semis_and_enki()
