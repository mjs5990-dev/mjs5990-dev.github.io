#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — 2026-12-11 장후 평가용 차트 생성기 (4장)

1) 시장 인포그래픽 — 수급(코스피·코스닥) · 업종 상하위 · 거래대금 구성 · 시장 폭
2) 엔키화이트햇(0091L0) 상장 첫날 분봉 — 공모가·시가·저점·마감 동시호가
3) 브릴스(468670) 일봉 — 지지·저항과 5·20일선
4) 인텔리빅스(420610) 일봉 — 상한가로 뚫은 저항과 아래 지지

  python3 tools/make_20261211_after_charts.py
"""

import json
import os
from datetime import datetime, timedelta

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.ticker import FuncFormatter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "assets", "charts")
SRC = "/workspace/tmp/mk1111"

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
GREY = "#5c6672"


def setup_font():
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            fm.fontManager.addfont(path)
            name = fm.FontProperties(fname=path).get_name()
            plt.rcParams["font.family"] = name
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


def load_min(code):
    """정규장 분봉 (09:00~15:30)"""
    rows = json.load(open(os.path.join(SRC, "cands.json")))[code]["minute"]
    return [(datetime.strptime(r["localDateTime"], "%Y%m%d%H%M%S"), r["currentPrice"]) for r in rows]


def load_day(code, last_close=None):
    rows = json.load(open(os.path.join(SRC, "day_%s.json" % code)))
    out = []
    for i, r in enumerate(rows):
        d = datetime.strptime(r["localDate"], "%Y%m%d")
        c = float(r["closePrice"])
        if last_close is not None and i == len(rows) - 1:
            c = last_close
        out.append({"t": d, "o": float(r["openPrice"]), "h": float(r["highPrice"]),
                    "l": float(r["lowPrice"]), "c": c})
    return out


def ma(series, n, idx):
    if idx + 1 < n:
        return None
    return sum(x["c"] for x in series[idx + 1 - n: idx + 1]) / n


# ── 그림 1. 시장 인포그래픽 ───────────────────────────────────────────────
def chart_market():
    fig = plt.figure(figsize=(13.6, 10.6))
    fig.patch.set_facecolor("white")
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.0], left=0.075, right=0.985,
                          top=0.90, bottom=0.165, hspace=0.55, wspace=0.36)

    # (1) 수급
    ax = fig.add_subplot(gs[0, 0])
    rows = [("개인", 23565, "코스피"), ("외국인", -26927, "코스피"), ("기관", -5399, "코스피"),
            ("프로그램", -18529, "코스피"), ("개인", 3899, "코스닥"), ("외국인", -2417, "코스닥"),
            ("기관", -1309, "코스닥")]
    labels = ["%s (%s)" % (r[0], r[2]) for r in rows]
    vals = [r[1] / 10000 for r in rows]
    y = list(range(len(rows)))[::-1]
    ax.barh(y, vals, color=[UP if v > 0 else DOWN for v in vals], height=0.6, zorder=3)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=9.6, color=INK)
    ax.set_ylim(-0.7, len(rows) - 0.3)
    ax.axvline(0, color="#9aa3ad", lw=1.0, zorder=4)
    for yi, v in zip(y, vals):
        ax.text(v + (0.10 if v > 0 else -0.10), yi,
                ("+%s" % f"{v:,.2f}" if v > 0 else "−%s" % f"{abs(v):,.2f}") + "조",
                fontsize=9.2, va="center", ha="left" if v > 0 else "right",
                color=UP if v > 0 else DOWN, fontweight="bold")
    ax.set_xlim(-3.9, 3.9)
    ax.set_xlabel("순매수 금액 (조원)", fontsize=9.4, color=GREY)
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.set_title("① 수급 — 코스피에서 외국인 2조 6,927억·프로그램 1조 8,529억 매도",
                 fontsize=11.4, color=NAVY, fontweight="bold", loc="left", pad=10)

    # (2) 업종 상·하위
    ax = fig.add_subplot(gs[0, 1])
    up3 = [("소프트웨어", 13.05, 14, 56), ("가정용품", 0.57, 5, 4), ("기타금융", 0.10, 3, 2)]
    down6 = [("반도체·반도체장비", -6.92, 10, 161), ("전자장비·기기", -6.88, 17, 81),
             ("생명보험", -6.81, 0, 3), ("은행", -6.48, 0, 11), ("전기장비", -6.05, 2, 30),
             ("전자제품", -5.78, 7, 8)]
    data = up3 + down6
    names = ["%s (%d↑/%d↓)" % (d[0], d[2], d[3]) for d in data][::-1]
    vals = [d[1] for d in data][::-1]
    y = list(range(len(vals)))
    ax.barh(y, vals, color=[UP if v > 0 else DOWN for v in vals], height=0.58, zorder=3)
    ax.set_yticks(y)
    ax.set_yticklabels(names, fontsize=9.2, color=INK)
    ax.set_ylim(-0.7, len(vals) - 0.25)
    ax.axvline(0, color="#9aa3ad", lw=1.0, zorder=4)
    for yi, v in zip(y, vals):
        ax.text(v + (0.45 if v > 0 else -0.45), yi,
                ("+%.2f" % v if v > 0 else "−%.2f" % abs(v)) + "%",
                fontsize=9.0, va="center", ha="left" if v > 0 else "right",
                color=UP if v > 0 else DOWN, fontweight="bold")
    ax.set_xlim(-13.5, 21.0)
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.set_title("② 업종 79개 중 플러스 3개 — 소프트웨어 +13.05%는 엔키화이트햇 착시",
                 fontsize=11.4, color=NAVY, fontweight="bold", loc="left", pad=10)

    # (3) 거래대금 구성
    ax = fig.add_subplot(gs[1, 0])
    total = 21.71
    parts = [("반도체 두 종목 (삼성전자·SK하이닉스)", 5.95, NAVY),
             ("20% 이상 급등 5종목", 1.30, "#d9741a"),
             ("나머지 전체", total - 5.95 - 1.30, "#c9cfd6")]
    bottom = 0
    for name, v, color in parts:
        ax.bar([0], [v], bottom=bottom, color=color, width=0.46, zorder=3)
        ax.text(0.30, bottom + v / 2, "%s\n%.2f조원 (%.1f%%)" % (name, v, v / total * 100),
                fontsize=9.8, va="center", ha="left", color=INK, linespacing=1.4)
        bottom += v
    ax.set_xlim(-0.55, 2.9)
    ax.set_ylim(0, total + 1.2)
    ax.set_xticks([])
    ax.set_ylabel("코스피+코스닥 거래대금 (조원)", fontsize=9.4, color=GREY)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax.grid(axis="y", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.set_title("③ 거래대금 21조 7,098억 — 두 반도체가 27.4%, 급등 5종목이 6.0%",
                 fontsize=11.4, color=NAVY, fontweight="bold", loc="left", pad=10)

    # (4) 시장 폭
    ax = fig.add_subplot(gs[1, 1])
    mk = [("코스피", 118, 25, 765, 0), ("코스닥", 326, 69, 1351, 2)]
    for i, (name, rise, flat, fall, upper) in enumerate(mk):
        tot = rise + flat + fall
        left = 0
        for v, color, lab in [(rise, UP, "상승"), (flat, "#cfd4da", "보합"), (fall, DOWN, "하락")]:
            ax.barh([1 - i], [v / tot * 100], left=left, color=color, height=0.40, zorder=3)
            if v / tot > 0.20:
                ax.text(left + v / tot * 50, 1 - i - 0.02, "%s %d (%.0f%%)" % (lab, v, v / tot * 100),
                        fontsize=9.4, va="center", ha="center",
                        color="white" if color != "#cfd4da" else INK, fontweight="bold")
            elif v > 0:
                ax.text(left + v / tot * 50, 1 - i + 0.26, "%s %d (%.0f%%)" % (lab, v, v / tot * 100),
                        fontsize=8.8, va="bottom", ha="center",
                        color=UP if color == UP else GREY, fontweight="bold")
            left += v / tot * 100
        ax.text(0, 1 - i + 0.30, "%s · 상한가 %d" % (name, upper), fontsize=10.0, va="bottom", ha="left",
                color=INK, fontweight="bold")
    ax.set_xlim(-2, 102)
    ax.set_ylim(-0.35, 1.55)
    ax.set_yticks([])
    ax.set_xlabel("상승·보합·하락 비중 (%)", fontsize=9.4, color=GREY)
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.set_title("④ 시장 폭 — 코스피는 7.7개 중 1개만 올랐다(118/765)",
                 fontsize=11.4, color=NAVY, fontweight="bold", loc="left", pad=10)

    fig.text(0.012, 0.055,
             "자료: 한국거래소 마감 집계(수급·시장 폭은 15:40 무렵 확정 집계), 네이버금융 정규장 시세. 수급은 코스피·코스닥 각각의 순매수 금액이며 프로그램은 코스피 값입니다.\n"
             "업종 등락은 한국거래소 79개 업종 분류, 괄호는 상승·하락 종목 수입니다. 거래대금 21조 7,098억원 = 코스피 14조 3,116억원 + 코스닥 7조 3,982억원.\n"
             "20% 이상 5종목 합계 1조 2,999억원은 마감 집계(시간외 소량 포함) 기준입니다.",
             fontsize=8.5, color=GREY, linespacing=1.55)
    path = os.path.join(OUT_DIR, "2026-12-11-after-market.png")
    os.makedirs(OUT_DIR, exist_ok=True)
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    print("saved", path)


# ── 그림 2. 엔키화이트햇 분봉 ─────────────────────────────────────────────
def chart_enkey():
    pts = load_min("0091L0")
    x = [t for t, _ in pts]
    y = [v for _, v in pts]
    fig, ax = plt.subplots(figsize=(13.2, 6.4))
    fig.patch.set_facecolor("white")
    ax.plot(x, y, color=NAVY, lw=2.1, zorder=4)

    ax.axhline(40150, color=SUP, ls=(0, (4, 3)), lw=1.25, zorder=2)
    ax.text(datetime(2026, 12, 11, 9, 4), 40600, "시가 40,150원", fontsize=9.4, color=SUP, va="bottom", ha="left",
            bbox=dict(boxstyle="round,pad=0.16", fc="white", ec="none", alpha=0.92))

    t_hi = datetime(2026, 12, 11, 10, 16)
    ax.scatter([t_hi], [53400], s=44, color=RES, zorder=7)
    ax.annotate("10:16 53,400원 — 오전 고점", xy=(t_hi, 53400), xytext=(-14, 20),
                textcoords="offset points", fontsize=9.5, color=RES, ha="right", va="bottom",
                arrowprops=dict(arrowstyle="-", color=RES, lw=0.9))

    t_lo = datetime(2026, 12, 11, 12, 22)
    ax.scatter([t_lo], [43500], s=44, color=DOWN, zorder=7)
    ax.annotate("12:22 43,500원 — 오후 저점", xy=(t_lo, 43500), xytext=(16, -18),
                textcoords="offset points", fontsize=9.5, color=DOWN, ha="left", va="top",
                arrowprops=dict(arrowstyle="-", color=DOWN, lw=0.9))

    t_pk = datetime(2026, 12, 11, 13, 29)
    ax.scatter([t_pk], [55000], s=44, color=RES, zorder=7)
    ax.annotate("13:29 55,000원 — 장중 최고", xy=(t_pk, 55000), xytext=(-14, 12),
                textcoords="offset points", fontsize=9.5, color=RES, ha="right", va="bottom",
                arrowprops=dict(arrowstyle="-", color=RES, lw=0.9))

    ax.axvline(datetime(2026, 12, 11, 15, 20), color="#cfc7b8", ls=(0, (1, 3)), lw=1.1, zorder=1)
    ax.text(datetime(2026, 12, 11, 15, 19), 39700, "마감 동시호가 15:20~15:30", rotation=90,
            fontsize=8.7, color=GREY, ha="right", va="bottom")

    ax.scatter([x[-1]], [y[-1]], s=74, color=UP, zorder=8)
    ax.annotate("종가 56,000원\n(+239.39%, 공모가 대비)", xy=(x[-1], y[-1]), xytext=(10, 0),
                textcoords="offset points", fontsize=10.4, color=UP, fontweight="bold",
                ha="left", va="center", linespacing=1.45)

    ax.set_ylim(38300, 58000)
    ax.set_xlim(x[0], x[-1] + timedelta(minutes=26))
    ax.set_ylabel("주가 (원)", fontsize=10.5, labelpad=8)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax.grid(axis="y", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ticks = x[::20]
    ax.set_xticks(ticks)
    ax.set_xticklabels([t.strftime("%H:%M") for t in ticks], fontsize=9.0)
    ax.set_title("엔키화이트햇 — 09:00 39,800원에서 15:30 56,000원, 마감 동시호가가 고가를 다시 썼다",
                 fontsize=12.4, color=NAVY, fontweight="bold", pad=14, loc="left")
    fig.text(0.012, -0.02,
             "자료: 네이버금융 1분봉(한국거래소 정규장, 2026-12-11 09:00~15:30). 12월 11일 코스닥 상장 첫날이라 일봉이 하루뿐이어서 장중 분봉으로 그렸습니다. "
             "표시한 가격은 분봉 종가 기준이고, 공식 시가 40,150원·저가 38,000원·고가 56,000원은 한국거래소 집계 값입니다(09:00 분봉 종가 39,800원은 장 개시 직후 체결 흐름). "
             "공모가 16,500원은 이 축(38,300~58,000원) 아래에 있어 선으로 그리지 않았습니다.",
             fontsize=8.6, color=GREY)
    save(fig, "2026-12-11-after-0091L0.png")


# ── 그림 3. 브릴스 일봉 ──────────────────────────────────────────────────
def chart_brils():
    s = load_day("468670", last_close=16620.0)
    fig, ax = plt.subplots(figsize=(13.2, 6.4))
    fig.patch.set_facecolor("white")

    ax.plot([r["t"] for r in s], [r["c"] for r in s], color=NAVY, lw=1.9, zorder=4, label="종가")
    ma5 = [ma(s, 5, i) for i in range(len(s))]
    ma20 = [ma(s, 20, i) for i in range(len(s))]
    ax.plot([r["t"] for r in s], ma5, color="#d9a441", lw=1.2, zorder=3, label="5일선")
    ax.plot([r["t"] for r in s], ma20, color="#6c8ea4", lw=1.3, zorder=3, label="20일선")

    x_right = s[-1]["t"] + timedelta(days=13)
    ax.axhline(16790, color=RES, ls=(0, (5, 3)), lw=1.25, zorder=2)
    ax.text(x_right, 17000, "저항 16,790원\n(12/11 상한가·고가)", fontsize=9.0, color=RES, va="bottom", ha="left",
            linespacing=1.35)
    ax.axhspan(19510, 22450, color="#f7e6d2", alpha=0.55, zorder=1)
    ax.text(s[0]["t"], 21700, "저항 구간 19,510~22,450원 (10/26~10/28 종가·고가)", fontsize=9.2,
            color=RES, va="bottom", ha="left")
    for price, lab in [(12910, "지지 12,910원\n(12/10 종가)"), (11573, "지지 11,573원\n(20일선)")]:
        ax.axhline(price, color=SUP, ls=(0, (5, 3)), lw=1.2, zorder=2)
        ax.text(x_right, price - 330, lab, fontsize=9.0, color=SUP, va="top", ha="left", linespacing=1.35)

    i_last = len(s) - 1
    ax.scatter([s[i_last]["t"]], [s[i_last]["c"]], s=70, color=UP, zorder=8)
    ax.annotate("12/11\n16,620원\n(+28.64%)", xy=(s[i_last]["t"], s[i_last]["c"]), xytext=(-6, 26),
                textcoords="offset points", fontsize=10.0, color=UP, fontweight="bold",
                ha="right", va="bottom", linespacing=1.35)

    ax.set_ylim(8300, 23200)
    ax.set_xlim(s[0]["t"] - timedelta(days=2), s[-1]["t"] + timedelta(days=34))
    ax.set_ylabel("주가 (원)", fontsize=10.5, labelpad=8)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax.grid(axis="y", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.legend(loc="upper right", fontsize=9.2, frameon=False, ncol=3)
    ax.set_title("브릴스 — 11/23 9,250원에서 16,620원, 20일선 11,573원과 당일 상한가 16,790원 사이",
                 fontsize=12.4, color=NAVY, fontweight="bold", pad=14, loc="left")
    fig.text(0.012, -0.02,
             "자료: 네이버금융 일별 시세(2026-10-01~12-11), 12월 11일 봉은 정규장 종가 16,620원으로 덮어썼습니다(일별 API 마지막 값은 시간외 단일가 16,580원). "
             "5일선 13,258원·20일선 11,573원은 종가 기준입니다. 9월 17일 공모주 청약(공모가 19,500원) 뒤 상장한 종목이라 60일선은 아직 없고, "
             "상장일(10/1) 장중 고가 62,100원은 이 축 위에 있어 그리지 않았습니다.",
             fontsize=8.6, color=GREY)
    save(fig, "2026-12-11-after-468670.png")


# ── 그림 4. 인텔리빅스 일봉 ───────────────────────────────────────────────
def chart_intellivix():
    s = load_day("420610", last_close=10280.0)
    fig, ax = plt.subplots(figsize=(13.2, 6.4))
    fig.patch.set_facecolor("white")

    ax.plot([r["t"] for r in s], [r["c"] for r in s], color=NAVY, lw=1.9, zorder=4, label="종가")
    ma5 = [ma(s, 5, i) for i in range(len(s))]
    ma20 = [ma(s, 20, i) for i in range(len(s))]
    ax.plot([r["t"] for r in s], ma5, color="#d9a441", lw=1.2, zorder=3, label="5일선")
    ax.plot([r["t"] for r in s], ma20, color="#6c8ea4", lw=1.3, zorder=3, label="20일선")

    x_right = s[-1]["t"] + timedelta(days=2)
    ax.axhline(12300, color=RES, ls=(0, (5, 3)), lw=1.2, zorder=2)
    ax.text(x_right, 12450, "저항 12,300~12,390원 (11/6·11/11 고가)", fontsize=9.0, color=RES,
            va="bottom", ha="left")
    ax.axhline(10630, color=RES, ls=(0, (5, 3)), lw=1.2, zorder=2)
    ax.text(x_right, 10780, "저항 10,630원 (11/16 고가)", fontsize=9.0, color=RES, va="bottom", ha="left")
    ax.axhline(8130, color=SUP, ls=(0, (5, 3)), lw=1.2, zorder=2)
    ax.text(x_right, 8260, "지지 8,100~8,130원 (12/7~12/8 종가)", fontsize=9.0, color=SUP, va="bottom", ha="left")
    ax.axhline(7715, color=SUP, ls=(0, (5, 3)), lw=1.2, zorder=2)
    ax.text(x_right, 7560, "지지 7,600~7,715원 (20일선·12/10 저가)", fontsize=9.0, color=SUP, va="top", ha="left")

    i_last = len(s) - 1
    ax.scatter([s[i_last]["t"]], [s[i_last]["c"]], s=70, color=UP, zorder=8)
    ax.annotate("12/11 상한가\n10,280원 (+29.96%)", xy=(s[i_last]["t"], s[i_last]["c"]), xytext=(-10, 30),
                textcoords="offset points", fontsize=10.0, color=UP, fontweight="bold",
                ha="right", va="bottom", linespacing=1.35)
    ax.annotate("11/23 저가 6,260원", xy=(s[16]["t"], 6260), xytext=(10, 12),
                textcoords="offset points", fontsize=9.2, color=GREY, ha="left", va="bottom")

    ax.set_ylim(5900, 15000)
    ax.set_xlim(s[0]["t"] - timedelta(days=1), s[-1]["t"] + timedelta(days=22))
    ax.set_ylabel("주가 (원)", fontsize=10.5, labelpad=8)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax.grid(axis="y", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.legend(loc="upper right", fontsize=9.2, frameon=False, ncol=3)
    ax.set_title("인텔리빅스 — 11/23 6,260원 바닥에서 상한가 10,280원, 위로 11/16 고가 10,630원",
                 fontsize=12.4, color=NAVY, fontweight="bold", pad=14, loc="left")
    fig.text(0.012, -0.02,
             "자료: 네이버금융 일별 시세(2026-10-30~12-11). 10월 30일 코스닥에 상장한 종목으로 거래일이 31일뿐이라 60·120일선이 없습니다. "
             "5일선 8,412원·20일선 7,715원은 종가 기준이고, 12월 11일 봉은 정규장 종가 10,280원입니다. 상장일(10/30) 장중 고가 35,350원은 이 축 위에 있어 그리지 않았습니다.",
             fontsize=8.6, color=GREY)
    save(fig, "2026-12-11-after-420610.png")


if __name__ == "__main__":
    setup_font()
    chart_market()
    chart_enkey()
    chart_brils()
    chart_intellivix()
