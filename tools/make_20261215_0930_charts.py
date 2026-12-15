#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — 2026-12-15 09:30 장중 시황용 차트 생성기

1) 코스피·코스닥 09:00~09:4x 분봉 (야간선물 −0.94% → 5,105 출발 → 5,052 저점)
2) 업종 등락률 상위 8·하위 6 (상승/하락 종목 수 병기)
3) 오늘 장중 주도주 등락률 + 거래대금
4) 엔키화이트햇 분봉(시가 84,400·고 89,000·저 72,000) + 어제 상한가 보안주 오늘 등락률

  python3 tools/make_20261215_0930_charts.py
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
SRC = "/workspace/tmp/mk1215/data"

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

TAG = "2026-12-15-intraday-0930"
PREV_KOSPI = 5131.24
PREV_KOSDAQ = 734.17
MA20_KOSPI = 5102.85
MA20_KOSDAQ = 698.26
TODAY = (2026, 12, 15)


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
    out = []
    for r in rows:
        out.append((datetime.strptime(r["localDateTime"], "%Y%m%d%H%M%S"), float(r["currentPrice"])))
    return out


def quotes():
    return json.load(open(os.path.join(SRC, "quotes.json")))


def pct(q):
    return float(str(q["fluctuationsRatio"]).replace("+", "").replace(",", ""))


def eok(q):
    v = str(q["accumulatedTradingValue"]).replace("억", "").replace(",", "").strip()
    return float(v)


# ── 그림 1. 코스피·코스닥 09:00~09:4x ─────────────────────────────────────
def chart_index():
    kospi = load_min("min_kospi3")
    kosdaq = load_min("min_kosdaq3")
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13.0, 9.8), gridspec_kw={"height_ratios": [1.25, 1]})
    fig.patch.set_facecolor("white")

    x1 = [t for t, _ in kospi]
    y1 = [v for _, v in kospi]
    ax1.plot(x1, y1, color=NAVY, lw=2.1, zorder=4)
    ax1.axhline(MA20_KOSPI, color=SUP, ls=(0, (5, 3)), lw=1.3, zorder=2)
    ax1.text(x1[0], MA20_KOSPI + 1.4, "20일선 5,102.85", fontsize=9.4, color=SUP, va="bottom", ha="left")
    ax1.axhline(PREV_KOSPI, color="#9aa3ad", ls=(0, (2, 2)), lw=1.1, zorder=2)
    ax1.text(x1[-1], PREV_KOSPI + 1.4, "전일 종가 5,131.24", fontsize=9.2, color=GREY, va="bottom", ha="right")

    lo_i = min(range(len(y1)), key=lambda i: y1[i])
    ax1.scatter([x1[lo_i]], [y1[lo_i]], s=46, color=DOWN, zorder=7)
    ax1.scatter([x1[0]], [y1[0]], s=42, color=GREY, zorder=7)
    ax1.text(0.015, 0.975,
             "09:00 시가 5,105.12 (−0.51%%) · 고가 5,105.40\n"
             "저가 5,041.20 (09:45) · 20일선 5,102.85 아래 61.65p",
             transform=ax1.transAxes, fontsize=9.6, color="#4a5460", ha="left", va="top", linespacing=1.5,
             bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#e0dbd2", alpha=0.94))

    ax1.scatter([x1[-1]], [y1[-1]], s=58, color=UP, zorder=8)
    ax1.annotate("%s %s\n(%+.2f%%)" % (x1[-1].strftime("%H:%M"), format(int(y1[-1]), ","),
                                      (y1[-1] / PREV_KOSPI - 1) * 100),
                 xy=(x1[-1], y1[-1]), xytext=(16, -8), textcoords="offset points",
                 fontsize=10.4, color=UP, fontweight="bold", ha="left", va="top")
    ax1.set_ylabel("코스피", fontsize=10.5, labelpad=8)
    ax1.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax1.grid(axis="y", color=GRID, lw=0.9)
    ax1.set_axisbelow(True)
    for spine in ("top", "right"):
        ax1.spines[spine].set_visible(False)
    ax1.set_title("코스피 — 20일선(5,102.85)을 깨고 5,105로 출발, 09:45 5,041.20까지 밀려 −1.75%",
                  fontsize=12.6, color=NAVY, fontweight="bold", pad=12, loc="left")

    x2 = [t for t, _ in kosdaq]
    y2 = [v for _, v in kosdaq]
    ax2.plot(x2, y2, color="#2b6f6a", lw=2.1, zorder=4)
    ax2.axhline(PREV_KOSDAQ, color="#9aa3ad", ls=(0, (2, 2)), lw=1.1, zorder=2)
    ax2.text(x2[0], PREV_KOSDAQ - 0.35, "전일 종가 734.17", fontsize=9.2, color=GREY, va="top", ha="left")

    hi2 = max(range(len(y2)), key=lambda i: y2[i])
    lo2 = min(range(len(y2)), key=lambda i: y2[i])
    ax2.scatter([x2[hi2]], [y2[hi2]], s=44, color=RES, zorder=7)
    ax2.annotate("%s 고점 %.2f (+%.2f%%)" % (x2[hi2].strftime("%H:%M"), y2[hi2], (y2[hi2] / PREV_KOSDAQ - 1) * 100),
                 xy=(x2[hi2], y2[hi2]), xytext=(10, -18), textcoords="offset points",
                 fontsize=9.5, color=RES, ha="left", va="top")
    ax2.scatter([x2[lo2]], [y2[lo2]], s=40, color=DOWN, zorder=7)
    ax2.annotate("%s 저점 %.2f" % (x2[lo2].strftime("%H:%M"), y2[lo2]),
                 xy=(x2[lo2], y2[lo2]), xytext=(20, 16), textcoords="offset points",
                 fontsize=9.5, color=DOWN, ha="left", va="bottom")
    ax2.scatter([x2[-1]], [y2[-1]], s=54, color=UP, zorder=8)
    ax2.annotate("%s %.2f (%+.2f%%)" % (x2[-1].strftime("%H:%M"), y2[-1], (y2[-1] / PREV_KOSDAQ - 1) * 100),
                 xy=(x2[-1], y2[-1]), xytext=(14, -6), textcoords="offset points",
                 fontsize=10.2, color=UP, fontweight="bold", ha="left", va="top")
    ax2.set_ylabel("코스닥", fontsize=10.5, labelpad=8)
    ax2.grid(axis="y", color=GRID, lw=0.9)
    ax2.set_axisbelow(True)
    for spine in ("top", "right"):
        ax2.spines[spine].set_visible(False)
    ax2.set_title("코스닥 — 735.38로 출발, 09:05 731.76 → 09:33 738.58 → 09:45 734.66 (코스피와 반대 방향)",
                  fontsize=12.0, color="#1b4f4b", fontweight="bold", pad=10, loc="left")

    end = datetime(*TODAY, 9, 52)
    start = datetime(*TODAY, 8, 58)
    ax1.set_xlim(start, end)
    ax2.set_xlim(start, end)
    ticks = [datetime(*TODAY, 9, m) for m in range(0, 50, 5)]
    for a in (ax1, ax2):
        a.set_xticks(ticks)
        a.set_xticklabels([t.strftime("%H:%M") for t in ticks], fontsize=9.4)
    fig.text(0.01, -0.01,
             "1분봉 종가. 표의 실시간 값과는 집계 시점이 달라 소수점·포인트가 다를 수 있습니다.",
             fontsize=8.8, color=GREY)
    save(fig, TAG + "-index.png")


# ── 그림 2. 업종 등락률 ────────────────────────────────────────────────────
def chart_sectors():
    ind = json.load(open(os.path.join(SRC, "industry3.json")))
    rows = ind["groups"]

    def rate(r):
        try:
            return float(r["changeRate"].replace("+", ""))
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
    ax.axvline(0, color="#8b939c", lw=1.0, zorder=4)
    for i, v in enumerate(vals):
        off = 0.16 if v >= 0 else -0.16
        ha = "left" if v >= 0 else "right"
        ax.text(v + off, i, "%+.2f%%" % v, va="center", ha=ha, fontsize=9.8,
                color=cols[i], fontweight="bold")
    ax.set_xlim(-6.6, 7.6)
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.set_xlabel("업종 등락률 (12월 15일 09:45, 79개 업종)", fontsize=10, labelpad=8)
    ax.set_title("업종 1위는 %s %+.2f%% — %s %+.2f%%가 최하위"
                 % (up[0]["name"], rate(up[0]), down[0]["name"], rate(down[0])),
                 fontsize=12.4, color=NAVY, fontweight="bold", pad=12, loc="left")
    fig.text(0.01, -0.02,
             "괄호는 업종 내 상승/하락 종목 수(네이버금융 업종 분류). 카드·생명보험은 1~3종목짜리 업종이라 등락률 해석에 주의가 필요합니다.",
             fontsize=8.7, color=GREY)
    save(fig, TAG + "-sectors.png")


# ── 그림 3. 주도주 등락률 + 거래대금 ──────────────────────────────────────
def chart_leaders():
    q = quotes()
    names = ["인텔리빅스", "쿠콘", "노타", "하나에어로", "루닛", "윈스테크넷", "엔키화이트햇", "안랩"]
    items = [(n, pct(q[n]), eok(q[n])) for n in names]
    fig, ax = plt.subplots(figsize=(12.6, 6.6))
    fig.patch.set_facecolor("white")
    ys = list(range(len(items)))[::-1]
    vals = [v for _, v, _ in items]
    ax.barh(ys, vals, color=UP, height=0.56, zorder=3)
    ax.set_yticks(ys)
    ax.set_yticklabels([n for n, _, _ in items], fontsize=10.8)
    for y, (n, v, tv) in zip(ys, items):
        if v >= 4:
            ax.text(v - 0.9, y, "+%.2f%%" % v, va="center", ha="right", fontsize=10.2,
                    color="white", fontweight="bold")
        else:
            ax.text(v + 0.6, y, "+%.2f%%" % v, va="center", ha="left", fontsize=10.2,
                    color=UP, fontweight="bold")
        ax.text(26.0, y, "%s억" % format(int(tv), ","), va="center", ha="right", fontsize=10.0, color=NAVY)
    ax.text(26.0, len(items) - 0.34, "거래대금", va="center", ha="right", fontsize=9.4, color=GREY)
    ax.set_xlim(0, 26.6)
    ax.set_xticks([0, 5, 10, 15, 20, 25])
    ax.set_xticklabels(["0%", "+5%", "+10%", "+15%", "+20%", "+25%"], fontsize=9.4)
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.set_title("09:45 주도주 — 인텔리빅스 +22.25%, 쿠콘 +15.99%, 노타 +11.25% / 대금 1위는 엔키화이트햇 3,863억",
                 fontsize=12.6, color=NAVY, fontweight="bold", pad=12, loc="left")
    fig.text(0.01, -0.02,
             "등락률은 전일 종가 대비, 거래대금은 정규장 누적(네이버금융 실시간). 매수·매도 의견이 아닙니다.",
             fontsize=8.7, color=GREY)
    save(fig, TAG + "-leaders.png")


# ── 그림 4. 엔키화이트햇 분봉 + 어제 상한가 보안주 오늘 ───────────────────
def chart_security():
    q = quotes()
    rows = load_min("m_enkey3")
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(14.2, 6.9), gridspec_kw={"width_ratios": [1.35, 1]})
    fig.patch.set_facecolor("white")

    xs = [t for t, _ in rows]
    ys = [v for _, v in rows]
    ax.plot(xs, ys, color="#8e2f2a", lw=2.1, zorder=5)
    ax.axhline(72800, color=GREY, ls=(0, (2, 2)), lw=1.2, zorder=3)
    ax.text(xs[0], 73100, "전일 종가 72,800원", fontsize=9.4, color=GREY, va="bottom", ha="left")
    ax.text(xs[-1], 71600, "당일 저가 72,000원 (09:12)", fontsize=9.4, color=DOWN, va="top", ha="right")
    ax.axhline(89000, color=RES, ls=(0, (1, 2)), lw=1.1, zorder=3)
    ax.text(xs[-1], 89200, "당일 고가 89,000원 (장 초)", fontsize=9.4, color=RES, va="bottom", ha="right")
    ax.axhline(72000, color=DOWN, ls=(0, (1, 2)), lw=1.1, zorder=3)
    hi = max(range(len(ys)), key=lambda i: ys[i])
    lo = min(range(len(ys)), key=lambda i: ys[i])
    ax.scatter([xs[hi]], [ys[hi]], s=46, color=RES, zorder=8)
    ax.annotate("1분봉 최고 %s" % format(int(ys[hi]), ","), xy=(xs[hi], ys[hi]),
                xytext=(14, 10), textcoords="offset points", fontsize=9.5, color=RES, ha="left", va="bottom")
    ax.scatter([xs[lo]], [ys[lo]], s=46, color=DOWN, zorder=8)
    ax.scatter([xs[-1]], [ys[-1]], s=52, color=UP, zorder=9)
    ax.text(0.03, 0.03, "시가 84,400원 · 고가 89,000원 · 저가 72,000원\n변동 폭 17,000원(23.4%%) · 거래대금 %s억"
            % format(int(eok(q["엔키화이트햇"])), ","),
            transform=ax.transAxes, fontsize=9.8, color="#7d2b27", va="bottom", ha="left", linespacing=1.5,
            bbox=dict(boxstyle="round,pad=0.34", fc="white", ec="#e3c9c6", alpha=0.96))
    ax.set_ylim(69800, 90600)
    ax.set_yticks([72000, 76000, 80000, 84000, 88000])
    ax.set_ylabel("엔키화이트햇(원)", fontsize=10.2, labelpad=8)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax.grid(axis="y", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.set_title("엔키화이트햇 — 상장 사흘째, 시가 +15.9%로 열고 89,000원까지 갔다가 72,000원까지",
                 fontsize=11.8, color=NAVY, fontweight="bold", pad=10, loc="left")
    ticks = [datetime(*TODAY, 9, m) for m in range(0, 50, 10)]
    ax.set_xticks(ticks)
    ax.set_xticklabels([t.strftime("%H:%M") for t in ticks], fontsize=9.4)
    ax.set_xlim(datetime(*TODAY, 8, 58), datetime(*TODAY, 9, 52))

    sec = ["엔키화이트햇", "윈스테크넷", "안랩", "지니언스", "파수AI", "휴네시온", "샌즈랩", "한국전자인증", "화신정공"]
    lab = ["엔키화이트햇(상장3일)", "윈스테크넷", "안랩", "지니언스", "파수AI", "휴네시온", "샌즈랩", "한국전자인증(단기과열)", "화신정공(과열예고)"]
    vals = [pct(q[s]) for s in sec]
    ys2 = list(range(len(sec)))[::-1]
    cols = [UP if v > 0 else DOWN for v in vals]
    ax2.barh(ys2, vals, color=cols, height=0.6, zorder=3)
    ax2.set_yticks(ys2)
    ax2.set_yticklabels(lab, fontsize=9.4)
    ax2.axvline(0, color="#8b939c", lw=1.0, zorder=4)
    for y, v in zip(ys2, vals):
        off = 0.4 if v >= 0 else -0.4
        ha = "left" if v >= 0 else "right"
        ax2.text(v + off, y, "%+.2f%%" % v, va="center", ha=ha, fontsize=9.4, color=(UP if v > 0 else DOWN),
                 fontweight="bold")
    ax2.set_xlim(-10.5, 10.5)
    ax2.set_xticks([-10, -5, 0, 5, 10])
    ax2.set_xticklabels(["-10%", "-5%", "0", "+5%", "+10%"], fontsize=9.2)
    ax2.grid(axis="x", color=GRID, lw=0.9)
    ax2.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax2.spines[spine].set_visible(False)
    ax2.set_title("어제 상한가 보안주는 오늘 갈렸다", fontsize=11.8, color=NAVY, fontweight="bold", pad=10, loc="left")

    fig.text(0.01, -0.02,
             "왼쪽은 엔키화이트햇 1분봉 종가, 오른쪽은 같은 시각(09:45) 등락률(전일 종가 대비). 한국전자인증·샌즈랩·휴네시온·파수AI는 12/14 상한가·급등 종목입니다. 매수·매도 의견이 아닙니다.",
             fontsize=8.6, color=GREY)
    save(fig, TAG + "-security.png")


if __name__ == "__main__":
    setup_font()
    chart_index()
    chart_sectors()
    chart_leaders()
    chart_security()
