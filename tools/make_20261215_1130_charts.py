#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — 2026-12-15 11:30 장중 시황용 차트 생성기

1) 코스피·코스닥 09:00~11:3x 분봉 (5,000선 이탈 10:11, 저점 4,947.49)
2) 업종 등락률 — 오른 업종 6개 전체 + 내린 업종 하위 10
3) 11:38 주도주 등락률 + 거래대금
4) 엔키화이트햇 분봉 + 보안·인증 10종 09:45 → 11:38 등락률 변화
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
SRC = "/workspace/tmp/mk1130/data"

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

TAG = "2026-12-15-intraday-1130"
PREV_KOSPI = 5131.24
PREV_KOSDAQ = 734.17
MA20_KOSPI = 5102.85
MA5_KOSPI = 5227.19
MA5_KOSDAQ = 726.00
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


# ── 그림 1. 코스피·코스닥 09:00~11:3x ─────────────────────────────────────
def chart_index():
    kospi = load_min("min_kospi")
    kosdaq = load_min("min_kosdaq")
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13.0, 9.6), gridspec_kw={"height_ratios": [1.3, 1]})
    fig.patch.set_facecolor("white")

    x1 = [t for t, _ in kospi]
    y1 = [v for _, v in kospi]
    ax1.plot(x1, y1, color=NAVY, lw=2.1, zorder=4)
    ax1.axhline(5000, color=RES, ls=(0, (1, 1.6)), lw=1.5, zorder=3)
    ax1.text(datetime(*TODAY, 9, 2), 5001.5, "5,000선", fontsize=9.8, color=RES, va="bottom", ha="left")
    ax1.axhline(MA20_KOSPI, color=SUP, ls=(0, (5, 3)), lw=1.3, zorder=2)
    ax1.text(datetime(*TODAY, 9, 2), MA20_KOSPI + 1.6, "20일선 5,102.85", fontsize=9.4, color=SUP, va="bottom", ha="left")
    ax1.axhline(PREV_KOSPI, color="#9aa3ad", ls=(0, (2, 2)), lw=1.0, zorder=2)
    ax1.text(x1[-1], PREV_KOSPI + 1.6, "전일 종가 5,131.24", fontsize=9.2, color=GREY, va="bottom", ha="right")

    # 5,000 이탈 지점
    brk = next((t for t, v in kospi if v < 5000), None)
    brkv = next((v for t, v in kospi if v < 5000), None)
    if brk:
        ax1.scatter([brk], [brkv], s=44, color=RES, zorder=7)
        ax1.annotate("%s 5,000선 이탈 %.2f" % (brk.strftime("%H:%M"), brkv),
                     xy=(brk, brkv), xytext=(-14, -30), textcoords="offset points",
                     fontsize=9.4, color=RES, ha="right", va="top",
                     arrowprops=dict(arrowstyle="-", color=RES, lw=0.9, shrinkA=0, shrinkB=3))

    lo_i = min(range(len(y1)), key=lambda i: y1[i])
    ax1.scatter([x1[lo_i]], [y1[lo_i]], s=46, color=DOWN, zorder=7)
    ax1.text(0.545, 0.075, "%s 저점 %s" % (x1[lo_i].strftime("%H:%M"), format(int(y1[lo_i]), ",")),
             transform=ax1.transAxes, fontsize=9.6, color=DOWN, ha="left", va="bottom")

    ax1.scatter([x1[-1]], [y1[-1]], s=58, color=NAVY, zorder=8)
    ax1.annotate("%s %s\n(%+.2f%%, 1분봉 종가)" % (x1[-1].strftime("%H:%M"), format(int(y1[-1]), ","),
                                                 (y1[-1] / PREV_KOSPI - 1) * 100),
                 xy=(x1[-1], y1[-1]), xytext=(12, 2), textcoords="offset points",
                 fontsize=9.8, color=NAVY, fontweight="bold", ha="left", va="center")
    ax1.set_ylabel("코스피", fontsize=10.5, labelpad=8)
    ax1.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax1.grid(axis="y", color=GRID, lw=0.9)
    ax1.set_axisbelow(True)
    for spine in ("top", "right"):
        ax1.spines[spine].set_visible(False)
    ax1.set_title("코스피 — 09:00 5,105로 출발, 10:11에 5,000선을 깨고 11:04 4,947.49까지 밀렸다",
                  fontsize=12.6, color=NAVY, fontweight="bold", pad=12, loc="left")

    x2 = [t for t, _ in kosdaq]
    y2 = [v for _, v in kosdaq]
    ax2.plot(x2, y2, color="#2b6f6a", lw=2.1, zorder=4)
    ax2.axhline(PREV_KOSDAQ, color="#9aa3ad", ls=(0, (2, 2)), lw=1.0, zorder=2)
    ax2.text(x2[-1], PREV_KOSDAQ + 0.12, "전일 종가 734.17", fontsize=9.2, color=GREY, va="bottom", ha="right")
    ax2.axhline(MA5_KOSDAQ, color=SUP, ls=(0, (5, 3)), lw=1.1, zorder=2)
    ax2.text(x2[0], MA5_KOSDAQ + 0.12, "5일선 726.00", fontsize=9.2, color=SUP, va="bottom", ha="left")

    hi2 = max(range(len(y2)), key=lambda i: y2[i])
    lo2 = min(range(len(y2)), key=lambda i: y2[i])
    ax2.scatter([x2[hi2]], [y2[hi2]], s=44, color=RES, zorder=7)
    ax2.text(0.245, 0.885, "%s 고점 %.2f (+%.2f%%)" % (x2[hi2].strftime("%H:%M"), y2[hi2], (y2[hi2] / PREV_KOSDAQ - 1) * 100),
             transform=ax2.transAxes, fontsize=9.5, color=RES, ha="left", va="bottom")
    ax2.scatter([x2[lo2]], [y2[lo2]], s=40, color=DOWN, zorder=7)
    ax2.text(0.535, 0.075, "%s 저점 %.2f (틱 721.71)" % (x2[lo2].strftime("%H:%M"), y2[lo2]),
             transform=ax2.transAxes, fontsize=9.5, color=DOWN, ha="left", va="bottom")
    ax2.scatter([x2[-1]], [y2[-1]], s=54, color="#1b4f4b", zorder=8)
    ax2.annotate("%s %.2f (%+.2f%%)" % (x2[-1].strftime("%H:%M"), y2[-1], (y2[-1] / PREV_KOSDAQ - 1) * 100),
                 xy=(x2[-1], y2[-1]), xytext=(10, -14), textcoords="offset points",
                 fontsize=9.8, color="#1b4f4b", fontweight="bold", ha="left", va="top")
    ax2.set_ylabel("코스닥", fontsize=10.5, labelpad=8)
    ax2.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.2f}"))
    ax2.grid(axis="y", color=GRID, lw=0.9)
    ax2.set_axisbelow(True)
    for spine in ("top", "right"):
        ax2.spines[spine].set_visible(False)
    ax2.set_title("코스닥 — 장 초 738.58(틱 고가)에서 11:00 721.71까지 내려와 5일선(726.00)을 밑돌았다",
                  fontsize=11.8, color="#1b4f4b", fontweight="bold", pad=10, loc="left")

    end = datetime(*TODAY, 11, 44)
    start = datetime(*TODAY, 8, 57)
    ax1.set_xlim(start, end)
    ax2.set_xlim(start, end)
    ticks = [datetime(*TODAY, h, m) for h, m in ((9, 0), (9, 30), (10, 0), (10, 30), (11, 0), (11, 30))]
    for a in (ax1, ax2):
        a.set_xticks(ticks)
        a.set_xticklabels([t.strftime("%H:%M") for t in ticks], fontsize=9.4)
    fig.text(0.01, -0.01,
             "1분봉 종가. 표의 실시간 값과는 집계 시점이 달라 소수점·포인트가 다를 수 있습니다.",
             fontsize=8.8, color=GREY)
    save(fig, TAG + "-index.png")


# ── 그림 2. 업종 등락률 ────────────────────────────────────────────────────
def chart_sectors():
    ind = json.load(open(os.path.join(SRC, "industry_final.json")))
    rows = ind["groups"]

    def rate(r):
        try:
            return float(r["changeRate"].replace("+", ""))
        except Exception:
            return 0.0

    up = [r for r in sorted(rows, key=rate, reverse=True) if rate(r) > 0]
    down = sorted(rows, key=rate)[:10]
    sel = list(reversed(down)) + list(reversed(up))
    labels, vals, cols = [], [], []
    for r in sel:
        labels.append("%s (%s↑/%s↓)" % (r["name"], r.get("riseCount", 0), r.get("fallCount", 0)))
        v = rate(r)
        vals.append(v)
        cols.append(UP if v > 0 else DOWN)

    fig, ax = plt.subplots(figsize=(11.6, 8.2))
    fig.patch.set_facecolor("white")
    ypos = list(range(len(labels)))
    ax.barh(ypos, vals, color=cols, height=0.68, zorder=3)
    ax.axvline(0, color="#8d97a3", lw=1.1, zorder=4)
    ax.set_yticks(ypos)
    ax.set_yticklabels(labels, fontsize=9.8, color=INK)
    for i, v in enumerate(vals):
        ax.text(v + (0.14 if v >= 0 else -0.14), i, "%+.2f%%" % v,
                va="center", ha="left" if v >= 0 else "right",
                fontsize=9.8, color=UP if v > 0 else DOWN, fontweight="bold")
    ax.set_xlim(-10.2, 5.6)
    ax.set_xlabel("업종 등락률(%) — 2026-12-15 11:38, 79개 업종 가운데 상승 6개", fontsize=10.2, labelpad=8)
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.set_title("오른 업종은 6개뿐 — 건강관리기술 +3.82% 하나 빼면 2%를 넘는 곳이 없고, 은행은 −8.44%",
                 fontsize=12.4, color=NAVY, fontweight="bold", pad=14, loc="left")
    fig.text(0.01, -0.02, "괄호는 업종 내 상승/하락 종목 수. 카드·문구류처럼 1~3종목짜리 업종은 등락률 해석에 주의가 필요합니다.",
             fontsize=8.8, color=GREY)
    save(fig, TAG + "-sectors.png")


STOCKS = None


def stock(name):
    global STOCKS
    if STOCKS is None:
        S = json.load(open(os.path.join(SRC, "stocks_final.json")))
        STOCKS = {}
        for mkt in ("KOSPI", "KOSDAQ"):
            for r in S[mkt]:
                STOCKS[r["stockName"]] = r
    return STOCKS[name]


def fl(x):
    try:
        return float(str(x).replace(",", ""))
    except Exception:
        return 0.0


# ── 그림 3. 주도주 등락률 + 거래대금 ──────────────────────────────────────
def chart_leaders():
    names = ["웹케시", "매드업", "쿠콘", "인텔리빅스", "엘리스", "하이젠알앤엠", "에스피지", "엔키화이트햇"]
    rows = []
    for n in names:
        r = stock(n)
        cur = fl(r["closePriceRaw"])
        prev = cur - fl(r["compareToPreviousClosePriceRaw"])
        rows.append((n, (cur / prev - 1) * 100, fl(r["accumulatedTradingValueRaw"]) / 1e8))
    rows.sort(key=lambda x: x[1])
    fig, ax = plt.subplots(figsize=(11.4, 6.6))
    fig.patch.set_facecolor("white")
    ypos = list(range(len(rows)))
    ax.barh(ypos, [x[1] for x in rows], color=UP, height=0.62, zorder=3)
    ax.set_yticks(ypos)
    ax.set_yticklabels([x[0] for x in rows], fontsize=10.4, color=INK)
    for i, (n, v, tv) in enumerate(rows):
        ax.text(v + 0.5, i, "%+.2f%%" % v, va="center", ha="left", fontsize=10.2, color=UP, fontweight="bold")
        ax.text(-1.2, i, "대금 %s억" % format(int(round(tv)), ","), va="center", ha="right",
                fontsize=9.2, color=GREY)
    ax.set_xlim(-30, 36)
    ax.axvline(0, color="#8d97a3", lw=1.1, zorder=4)
    ax.set_xlabel("전일 종가 대비 등락률(%) — 2026-12-15 11:38", fontsize=10.2, labelpad=8)
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.set_title("코스피가 −3%인 시간에 코스닥 주도주 8종목 중 6종목이 두 자릿수 — 대금 1,292억 매드업부터 5,588억 엔키화이트햇까지",
                 fontsize=12.0, color=NAVY, fontweight="bold", pad=14, loc="left")
    fig.text(0.01, -0.03, "오른쪽 '대금'은 정규장 누적 거래대금(네이버금융 실시간). 넥스트레이드 거래분이 포함돼 한국거래소 집계와 다를 수 있습니다.",
             fontsize=8.8, color=GREY)
    save(fig, TAG + "-leaders.png")


# ── 그림 4. 엔키화이트햇 분봉 + 보안주 09:45 → 11:38 ───────────────────────
def chart_security():
    sec = [
        # name, 09:45 등락률
        ("엔키화이트햇", 4.26), ("안랩", 0.75), ("윈스테크넷", 3.54), ("지니언스", -2.43),
        ("샌즈랩", -5.77), ("휴네시온", -4.95), ("파수AI", -5.01), ("엑스게이트", -2.85),
        ("한국전자인증", -6.18), ("한국정보통신", None),
    ]
    now = {}
    for n, _ in sec:
        r = stock(n)
        cur = fl(r["closePriceRaw"])
        prev = cur - fl(r["compareToPreviousClosePriceRaw"])
        now[n] = (cur / prev - 1) * 100

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.2, 6.8), gridspec_kw={"width_ratios": [1.05, 1]})
    fig.patch.set_facecolor("white")

    rows = json.load(open(os.path.join(SRC, "m_enkey.json")))
    pts = [(datetime.strptime(r["localDateTime"], "%Y%m%d%H%M%S"), float(r["currentPrice"])) for r in rows]
    x = [t for t, _ in pts]
    y = [v for _, v in pts]
    ax1.plot(x, y, color="#7a3c9c", lw=2.0, zorder=4)
    ax1.axhline(72800, color="#9aa3ad", ls=(0, (2, 2)), lw=1.0, zorder=2)
    ax1.text(datetime(*TODAY, 9, 3), 73050, "전일 종가 72,800", fontsize=9.2, color=GREY, va="bottom", ha="left")
    ax1.axhline(72000, color=DOWN, ls=(0, (4, 2)), lw=1.1, zorder=2)
    ax1.text(datetime(*TODAY, 9, 3), 71800, "당일 저가 72,000", fontsize=9.2, color=DOWN, va="top", ha="left")
    ax1.axhline(89000, color=RES, ls=(0, (4, 2)), lw=1.1, zorder=2)
    ax1.text(x[0], 89400, "당일 고가 89,000", fontsize=9.2, color=RES, va="bottom", ha="left")
    ax1.scatter([x[-1]], [y[-1]], s=54, color="#7a3c9c", zorder=8)
    ax1.annotate("%s %s (%+.2f%%)" % (x[-1].strftime("%H:%M"), format(int(y[-1]), ","), (y[-1] / 72800 - 1) * 100),
                 xy=(x[-1], y[-1]), xytext=(6, 26), textcoords="offset points",
                 fontsize=9.6, color="#7a3c9c", fontweight="bold", ha="right", va="bottom")
    ticks = [datetime(*TODAY, h, m) for h, m in ((9, 0), (9, 30), (10, 0), (10, 30), (11, 0), (11, 30))]
    ax1.set_xticks(ticks)
    ax1.set_xticklabels([t.strftime("%H:%M") for t in ticks], fontsize=9.2)
    ax1.set_xlim(datetime(*TODAY, 8, 57), datetime(*TODAY, 11, 50))
    ax1.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax1.grid(axis="y", color=GRID, lw=0.9)
    ax1.set_axisbelow(True)
    for spine in ("top", "right"):
        ax1.spines[spine].set_visible(False)
    ax1.set_title("엔키화이트햇 — 상장 3일째, 89,000과 72,000을 오가고 74,000원대", fontsize=11.6,
                  color="#4b2363", fontweight="bold", pad=10, loc="left")

    order = [n for n, _ in sec if n != "한국정보통신"]
    order.sort(key=lambda n: now[n])
    ypos = list(range(len(order)))
    h = 0.34
    old = [next(o for n2, o in sec if n2 == n) for n in order]
    new = [now[n] for n in order]
    ax2.barh([p + h / 2 for p in ypos], old, height=h, color="#c9b79b", label="09:45", zorder=3)
    ax2.barh([p - h / 2 for p in ypos], new, height=h, color="#7a3c9c", label="11:38", zorder=3)
    ax2.set_yticks(ypos)
    ax2.set_yticklabels(order, fontsize=9.8, color=INK)
    for i, (o, nv) in enumerate(zip(old, new)):
        ax2.text(nv + (0.4 if nv >= 0 else -0.4), i - h / 2, "%+.2f%%" % nv, va="center",
                 ha="left" if nv >= 0 else "right", fontsize=9.0, color="#4b2363", fontweight="bold")
        ax2.text(o + (0.4 if o >= 0 else -0.4), i + h / 2, "%+.2f%%" % o, va="center",
                 ha="left" if o >= 0 else "right", fontsize=8.6, color="#8a7a63")
    ax2.axvline(0, color="#8d97a3", lw=1.1, zorder=4)
    ax2.set_xlim(-14.5, 8.4)
    ax2.set_xlabel("전일 종가 대비 등락률(%)", fontsize=9.8, labelpad=8)
    ax2.grid(axis="x", color=GRID, lw=0.9)
    ax2.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax2.spines[spine].set_visible(False)
    ax2.tick_params(axis="y", length=0)
    ax2.legend(loc="upper left", fontsize=9.4, frameon=False)
    ax2.set_title("보안·인증 — 09:45의 초록이 11:38에는 사라졌다", fontsize=11.6, color=NAVY,
                  fontweight="bold", pad=10, loc="left")
    fig.text(0.01, -0.02, "왼쪽 1분봉은 09:02부터. 당일 고가 89,000원은 장 초에 나와 1분봉에 잡히지 않아 점선으로 표시했습니다.",
             fontsize=8.8, color=GREY)
    save(fig, TAG + "-security.png")


if __name__ == "__main__":
    setup_font()
    chart_index()
    chart_sectors()
    chart_leaders()
    chart_security()
