#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — 2026-12-11 15:00(마감) 장중 시황용 차트 생성기

1) 코스피·코스닥 09:00~15:30 분봉 (09:57 고점 → 13:31 → 마감 저점)
2) 업종 등락률 (플러스 2개 vs 하위 6개, 상승·하락 종목 수 포함)
3) 13:31 → 15:30 등락률 변화 (로봇·자동차부품 / 은행·반도체)
4) 엔키화이트햇 상장 첫날 분봉 (마감 동시호가 56,000원)

  python3 tools/make_20261211_1500_charts.py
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
SRC = "/workspace/tmp/mk1500/final"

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

TAG = "2026-12-11-intraday-1500"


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


def load_min(name):
    rows = json.load(open(os.path.join(SRC, name + ".json")))
    return [(datetime.strptime(r["localDateTime"], "%Y%m%d%H%M%S"), r["currentPrice"]) for r in rows]


# ── 그림 1. 코스피·코스닥 09:00~15:30 ─────────────────────────────────────
def chart_index():
    kospi = load_min("min_kospi")
    kosdaq = load_min("min_kosdaq")
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13.2, 10.0), sharex=True,
                                   gridspec_kw={"height_ratios": [1.34, 1]})
    fig.patch.set_facecolor("white")

    x1 = [t for t, _ in kospi]
    y1 = [v for _, v in kospi]
    ax1.plot(x1, y1, color=NAVY, lw=2.1, zorder=4)

    ax1.axhline(5112.63, color=SUP, ls=(0, (5, 3)), lw=1.35, zorder=2)
    ax1.text(datetime(2026, 12, 11, 14, 55), 5115.6, "20일선 5,112.63", fontsize=9.4, color=SUP, va="bottom", ha="left",
             bbox=dict(boxstyle="round,pad=0.16", fc="white", ec="none", alpha=0.92))

    t_prev = datetime(2026, 12, 11, 13, 31)
    ax1.axvline(t_prev, color="#9aa3ad", ls=(0, (2, 2)), lw=1.1, zorder=2)
    ax1.annotate("13:31 앞 글\n5,116.60", xy=(t_prev, 5198), xytext=(0, 0),
                 textcoords="offset points", fontsize=8.6, color="#6b7280",
                 va="top", ha="center", linespacing=1.3)

    hi_i = max(range(len(y1)), key=lambda i: y1[i])
    ax1.scatter([x1[hi_i]], [y1[hi_i]], s=46, color=RES, zorder=7)
    ax1.annotate("09:57 고점 5,192.66 (−2.96%)", xy=(x1[hi_i], y1[hi_i]), xytext=(10, 7),
                 textcoords="offset points", fontsize=9.5, color=RES, ha="left", va="bottom",
                 arrowprops=dict(arrowstyle="-", color=RES, lw=0.9))

    t_below = datetime(2026, 12, 11, 10, 47)
    ax1.annotate("10:47 5,111.67\n20일선을 처음 내려섰다", xy=(t_below, 5111.67), xytext=(14, -20),
                 textcoords="offset points", fontsize=8.9, color="#5c6672", ha="left", va="top",
                 linespacing=1.35)

    t_15 = datetime(2026, 12, 11, 15, 20)
    ax1.axvline(t_15, color="#cfc7b8", ls=(0, (1, 3)), lw=1.0, zorder=1)

    ax1.scatter([x1[-1]], [y1[-1]], s=70, color=DOWN, zorder=8)
    ax1.annotate("종가 5,064.31\n(−5.36%)", xy=(x1[-1], y1[-1]), xytext=(8, 0),
                 textcoords="offset points", fontsize=10.4, color=DOWN, fontweight="bold",
                 ha="left", va="center", linespacing=1.45)
    ax1.set_ylim(5052, 5204)
    ax1.set_xlim(x1[0], x1[-1] + timedelta(minutes=22))
    ax1.set_ylabel("코스피", fontsize=10.5, labelpad=8)
    ax1.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax1.grid(axis="y", color=GRID, lw=0.9)
    ax1.set_axisbelow(True)
    for spine in ("top", "right"):
        ax1.spines[spine].set_visible(False)
    ax1.set_title("코스피 — 09:57 고점에서 종가까지 128포인트를 반납하고 저가로 마감, 20일선 아래 48포인트",
                  fontsize=12.4, color=NAVY, fontweight="bold", pad=14, loc="left")

    x2 = [t for t, _ in kosdaq]
    y2 = [v for _, v in kosdaq]
    ax2.plot(x2, y2, color="#2b6f6a", lw=2.1, zorder=4)
    ax2.axhline(694.43, color=SUP, ls=(0, (5, 3)), lw=1.2, zorder=2)
    ax2.text(datetime(2026, 12, 11, 13, 50), 692.0, "20일선 694.43", fontsize=9.2, color=SUP,
             va="top", ha="left",
             bbox=dict(boxstyle="round,pad=0.16", fc="white", ec="none", alpha=0.92))
    ax2.axhline(742.25, color="#b08968", ls=(0, (4, 3)), lw=1.1, zorder=2)
    ax2.text(datetime(2026, 12, 11, 10, 30), 744.0, "50일선 742.25", fontsize=9.2, color="#b08968",
             va="bottom", ha="left",
             bbox=dict(boxstyle="round,pad=0.16", fc="white", ec="none", alpha=0.92))
    ax2.axvline(t_prev, color="#9aa3ad", ls=(0, (2, 2)), lw=1.1, zorder=2)

    lo2 = min(range(len(y2)), key=lambda i: y2[i])
    ax2.scatter([x2[lo2]], [y2[lo2]], s=44, color=DOWN, zorder=7)
    ax2.annotate("09:06 저점 702.59 (−4.25%)", xy=(x2[lo2], y2[lo2]),
                 xytext=(18, -10), textcoords="offset points",
                 fontsize=9.4, color=DOWN, ha="left", va="top",
                 arrowprops=dict(arrowstyle="-", color=DOWN, lw=0.9))
    hi2 = max(range(len(y2)), key=lambda i: y2[i])
    ax2.scatter([x2[hi2]], [y2[hi2]], s=42, color=RES, zorder=7)
    ax2.annotate("09:55 고점 721.08", xy=(x2[hi2], y2[hi2]), xytext=(-6, 20),
                 textcoords="offset points", fontsize=9.4, color=RES, ha="right", va="bottom",
                 arrowprops=dict(arrowstyle="-", color=RES, lw=0.9))
    ax2.scatter([x2[-1]], [y2[-1]], s=58, color="#2b6f6a", zorder=8)
    ax2.annotate("종가 707.87\n(−3.53%)", xy=(x2[-1], y2[-1]), xytext=(8, 0),
                 textcoords="offset points", fontsize=10.2, color="#2b6f6a", fontweight="bold",
                 ha="left", va="center", linespacing=1.45)
    ax2.set_ylim(687.0, 752.5)
    ax2.set_xlim(x2[0], x2[-1] + timedelta(minutes=22))
    ax2.set_ylabel("코스닥", fontsize=10.5, labelpad=8)
    ax2.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.2f}"))
    ax2.grid(axis="y", color=GRID, lw=0.9)
    ax2.set_axisbelow(True)
    for spine in ("top", "right"):
        ax2.spines[spine].set_visible(False)
    ax2.set_title("코스닥 — 아침 저점 702.59를 지킨 채 20일선 위에서 마감, 그래도 50일선 아래",
                  fontsize=12.2, color=NAVY, fontweight="bold", pad=10, loc="left")

    ticks = x2[::15]
    ax2.set_xticks(ticks)
    ax2.set_xticklabels([t.strftime("%H:%M") for t in ticks], fontsize=9.0)
    fig.tight_layout()
    fig.text(0.012, -0.012,
             "자료: 네이버금융 1분봉(한국거래소 정규장 집계, 2026-12-11 09:00~15:30). 굵은 실선은 코스피 20일선 5,112.63·코스닥 20일선 694.43(12월 10일까지 20거래일 종가 평균). "
             "코스피 종가 5,064.31은 마감 동시호가 체결가이고, 장중 저가 5,064.08은 종가보다 0.23포인트 낮은 틱 값입니다.",
             fontsize=8.8, color="#5c6672")
    save(fig, f"{TAG}-index.png")


# ── 그림 2. 업종 등락률 ───────────────────────────────────────────────────
def chart_sectors():
    top = [
        ("소프트웨어", 13.05, 14, 56),
        ("가정용품", 0.57, 5, 4),
        ("기타금융", 0.10, 3, 2),
        ("부동산", -0.16, 6, 21),
        ("전문소매", -0.37, 1, 3),
    ]
    bottom = [
        ("반도체·반도체장비", -6.92, 10, 161),
        ("전자장비·기기", -6.88, 17, 81),
        ("생명보험", -6.81, 0, 3),
        ("은행", -6.48, 0, 11),
        ("전기장비", -6.05, 2, 30),
        ("전자제품", -5.78, 7, 8),
    ]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 6.2),
                                   gridspec_kw={"width_ratios": [1, 1]})
    fig.patch.set_facecolor("white")

    def draw(ax, data, title, positive):
        names = ["%s  (%d↑/%d↓)" % (d[0], d[2], d[3]) for d in data][::-1]
        vals = [d[1] for d in data][::-1]
        y = list(range(len(vals)))
        ax.barh(y, vals, color=[UP if v > 0 else DOWN for v in vals], height=0.56, zorder=3)
        ax.set_yticks(y)
        ax.set_yticklabels(names, fontsize=10.4, color=INK)
        ax.axvline(0, color="#9aa3ad", lw=1.0, zorder=4)
        for yi, v in zip(y, vals):
            if positive:
                ax.text(v + (0.4 if v >= 0 else -0.4), yi, "%+.2f%%" % v, va="center",
                        ha="left" if v >= 0 else "right", fontsize=10.6,
                        color=UP if v >= 0 else DOWN, zorder=5, fontweight="bold")
            else:
                ax.text(v - 0.4, yi, "%+.2f%%" % v, va="center", ha="right", fontsize=10.6,
                        color=DOWN, zorder=5, fontweight="bold")
        ax.set_xlim(-19.0, 19.0)
        ax.set_xticks([-15, -12, -9, -6, -3, 0, 3, 6, 9, 12, 15])
        ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
        ax.set_axisbelow(True)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
        ax.tick_params(axis="x", colors="#6b7280", labelsize=9.4, length=0)
        ax.tick_params(axis="y", length=0)
        ax.set_title(title, fontsize=12.4, color=NAVY, loc="left", pad=12, fontweight="bold")
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: "%+.0f%%" % v))
        ax.set_xlabel("막대 숫자는 업종 등락률, 업종명 옆 괄호는 상승·하락 종목 수",
                      fontsize=9.2, color="#7a838d", labelpad=8)

    draw(ax1, top, "오른 업종 — 79개 중 3개", True)
    draw(ax2, bottom, "내린 업종 — 은행·생명보험은 전 종목 하락", False)

    fig.suptitle("업종 등락률 — 마감 뒤 집계에서도 플러스는 소프트웨어(상장주 착시)·가정용품·기타금융 셋뿐",
                 fontsize=13.4, color=NAVY, fontweight="bold", x=0.012, ha="left", y=1.02)
    fig.tight_layout()
    fig.text(0.012, -0.035,
             "자료: 네이버금융 업종 랭킹(2026-12-11 마감 뒤 집계). 소프트웨어 +13.05%는 상장 첫날 엔키화이트햇(+239.39%)이 끌어올린 값으로, "
             "77종목 가운데 오른 종목은 14개·내린 종목은 56개·보합 7개입니다. 가정용품은 12종목 중 5개만 올랐고, 은행 11종목·생명보험 3종목은 모두 하락(보합 0)입니다.",
             fontsize=8.9, color="#5c6672")
    save(fig, f"{TAG}-sectors.png")


# ── 그림 3. 13:31 → 15:30 등락률 변화 ────────────────────────────────────
def chart_change():
    data = [
        ("인텔리빅스", 29.96, 29.96),
        ("브릴스", 25.85, 28.64),
        ("하이젠알앤엠", 21.54, 19.76),
        ("한국피아이엠", 21.05, 19.21),
        ("화신정공", 18.09, 19.57),
        ("서연이화", 12.98, 9.98),
        ("빅웨이브로보틱스", 7.12, 8.05),
        ("로보티즈", 5.14, 2.66),
        ("안랩", 4.22, 0.70),
        ("한국정보통신", 0.62, -0.09),
        ("삼현", -1.92, -2.28),
        ("지니언스", -1.94, -5.55),
        ("KB금융", -5.29, -6.40),
        ("하나금융지주", -7.97, -9.16),
        ("SK하이닉스", -6.94, -8.12),
        ("삼성전자", -4.98, -5.89),
    ]
    fig, ax = plt.subplots(figsize=(13.6, 8.2))
    fig.patch.set_facecolor("white")
    names = [d[0] for d in data][::-1]
    y = list(range(len(names)))
    X_OLD, X_NEW = -12.0, 33.4

    for yi, (nm, a, b) in zip(y, data[::-1]):
        color = UP if b >= a else DOWN
        ax.plot([a, b], [yi, yi], color=color, lw=1.7, alpha=0.5, zorder=3)
        ax.scatter([a], [yi], s=44, facecolor="white", edgecolor="#8b949e", lw=1.3, zorder=4)
        ax.scatter([b], [yi], s=56, color=color, zorder=5)
        ax.text(X_OLD, yi, "%+.2f%%" % a, va="center", ha="left", fontsize=10.0, color="#6b7280")
        ax.text(X_NEW, yi, "%+.2f%%" % b, va="center", ha="right", fontsize=10.6,
                color=color, fontweight="bold")

    ax.set_yticks(y)
    ax.set_yticklabels(names, fontsize=11.0, color=INK)
    ax.axvline(0, color="#9aa3ad", lw=1.0, zorder=2)
    for x, lab in ((X_OLD, "13:31"), (X_NEW, "15:30 종가")):
        ax.text(x, len(y) - 0.30, lab, fontsize=9.4, color="#8b949e", va="bottom",
                ha="left" if x < 0 else "right")
    ax.set_xlim(-13.2, 35.2)
    ax.set_ylim(-0.8, len(y) - 0.05)
    ax.set_xticks([-7, 0, 10, 20, 30])
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: "%+d%%" % v))
    ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(axis="x", colors="#6b7280", labelsize=9.6, length=0)
    ax.tick_params(axis="y", length=0)
    ax.set_title("마감까지 두 시간 — 왼쪽 숫자가 13:31(속 빈 점), 오른쪽 숫자가 15:30 종가(색 점)",
                 fontsize=12.8, color=NAVY, fontweight="bold", loc="left", pad=12)
    fig.text(0.012, -0.02,
             "자료: 네이버금융 종목 시세 13:31·15:30(한국거래소 정규장). 등락률은 전일 종가 대비이고, 점선 왼쪽이 13:31, 오른쪽이 종가입니다. "
             "인텔리빅스는 13:31과 종가 모두 상한가(+29.96%)입니다. 엔키화이트햇(+202.12%→+239.39%)은 축이 달라 그림 4에 따로 그렸습니다.",
             fontsize=8.9, color="#5c6672")
    fig.tight_layout()
    save(fig, f"{TAG}-change.png")


# ── 그림 4. 엔키화이트햇 분봉 ─────────────────────────────────────────────
def chart_enkey():
    rows = json.load(open(os.path.join(SRC, "min_enkey.json")))
    pts = [(datetime.strptime(r["localDateTime"], "%Y%m%d%H%M%S"), r["currentPrice"]) for r in rows]
    pts.append((datetime(2026, 12, 11, 15, 30), 56000))
    x = [t for t, _ in pts]
    y = [v for _, v in pts]

    fig, ax = plt.subplots(figsize=(12.6, 7.2))
    fig.patch.set_facecolor("white")
    ax.plot(x, y, color="#7b3fa0", lw=2.0, zorder=4)
    ax.fill_between(x, 16500, y, color="#7b3fa0", alpha=0.10, zorder=2)

    hi_i = max(range(len(y)), key=lambda i: y[i])
    ax.scatter([x[hi_i]], [y[hi_i]], s=66, color=RES, zorder=7)
    ax.annotate("15:30 종가 56,000원\n(공모가 대비 +239.4%)\n마감 동시호가에서 최고가",
                xy=(x[hi_i], y[hi_i]), xytext=(-16, 6),
                textcoords="offset points", fontsize=9.9, color=RES, ha="right", va="bottom",
                linespacing=1.4, arrowprops=dict(arrowstyle="-", color=RES, lw=0.9))

    lo_i = min(range(len(y) - 2), key=lambda i: y[i])
    ax.scatter([x[lo_i]], [y[lo_i]], s=50, color=DOWN, zorder=7)
    ax.annotate("분봉 최저 %s원 (공식 저가 38,000원)" % format(int(y[lo_i]), ","),
                xy=(x[lo_i], y[lo_i]), xytext=(18, -14),
                textcoords="offset points", fontsize=9.3, color=DOWN, ha="left", va="top",
                arrowprops=dict(arrowstyle="-", color=DOWN, lw=0.9))

    t_1330 = datetime(2026, 12, 11, 13, 31)
    ax.axvline(t_1330, color="#9aa3ad", ls=(0, (2, 2)), lw=1.1, zorder=1)
    ax.annotate("13:31 49,850원 (+202.12%)", xy=(t_1330, 49850),
                xytext=(datetime(2026, 12, 11, 13, 45), 46100), textcoords="data",
                fontsize=9.3, color="#6b7280", ha="left", va="center",
                arrowprops=dict(arrowstyle="-", color="#9aa3ad", lw=0.9))

    ax.set_ylim(36500, 59000)
    ax.set_xlim(x[0], x[-1])
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.grid(axis="y", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ticks = x[::15]
    ax.set_xticks(ticks)
    ax.set_xticklabels([t.strftime("%H:%M") for t in ticks], fontsize=9.2)
    ax.tick_params(axis="x", colors="#6b7280", length=0)
    ax.set_title("엔키화이트햇 (0091L0) — 상장 첫날 분봉. 38,000원에서 56,000원까지, 마감에 최고가",
                 fontsize=12.6, color=NAVY, fontweight="bold", loc="left", pad=14)
    fig.text(0.012, -0.02,
             "자료: 네이버금융 1분봉(2026-12-11 09:00~15:19 정규장)과 마감 동시호가 체결가. 공모가 16,500원, 시가 40,150원. "
             "거래대금 1조 1,895억원은 코스닥 1위이며, 코스피·코스닥 전체에서 SK하이닉스·삼성전자에 이어 3위입니다.",
             fontsize=8.9, color="#5c6672")
    fig.tight_layout()
    save(fig, f"{TAG}-0091L0.png")


if __name__ == "__main__":
    setup_font()
    chart_index()
    chart_sectors()
    chart_change()
    chart_enkey()
