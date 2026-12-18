#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""수급맥 — 2026-12-18 13:30 장중 시황용 차트 생성기

1) 코스피·코스닥 09:00~13:34 분봉
2) 업종 등락률 상위 8 / 하위 6 (79개 업종, 13:34)
3) 상승률 상위 주도주 8종목 등락률 + 거래대금
4) 반도체 / 정보보안 / 원전·조선·건설 09:00~13:34 분봉 (전일 종가 대비 %)
"""

import json
import os
from datetime import datetime

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
import matplotlib.dates as mdates
from matplotlib.ticker import FuncFormatter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "assets", "charts")
SRC = "/workspace/tmp/mk1218c"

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

TAG = "2026-12-18-intraday-1330"
TODAY = (2026, 12, 18)

KOSPI = dict(prev=5153.66, open=5145.57, low=5125.33, high=5236.44, cur=5160.25,
             ma5=5079.79, ma20=5104.33, ma60=5648.23)
KOSDAQ = dict(prev=743.46, open=747.56, low=742.03, high=756.89, cur=750.21,
              ma5=731.71, ma20=709.21, ma60=749.71)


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


def load_min(rows):
    return [(datetime.strptime(r["localDateTime"], "%Y%m%d%H%M%S"), float(r["currentPrice"])) for r in rows]


def clean(ax):
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.set_axisbelow(True)


D1 = json.load(open(os.path.join(SRC, "data1.json")))
D2 = json.load(open(os.path.join(SRC, "data2.json")))["quotes"]


def chart_index():
    kospi = load_min(D1["min_KOSPI"])
    kosdaq = load_min(D1["min_KOSDAQ"])
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13.4, 10.6), gridspec_kw={"height_ratios": [1.25, 1]})
    fig.patch.set_facecolor("white")
    xmax = datetime(*TODAY, 14, 6)

    for ax, series, cfg, label, color in (
            (ax1, kospi, KOSPI, "코스피", NAVY),
            (ax2, kosdaq, KOSDAQ, "코스닥", "#1f4e79")):
        x = [t for t, _ in series]
        y = [v for _, v in series]
        span = max(y) - min(y)
        pad = span * 0.30
        lo_y, hi_y = min(y) - pad * 1.5, max(y) + pad * 1.2
        ax.set_ylim(lo_y, hi_y)

        ax.plot(x, y, color=color, lw=1.9, zorder=4, label=label)
        ax.axhline(cfg["prev"], color="#9aa3ad", ls=(0, (2, 2)), lw=1.0, zorder=2)
        for ma_key, ma_color, ma_ls, ma_name in (("ma5", SUP, (0, (5, 3)), "5일선"),
                                                 ("ma20", "#2b8a5a", (0, (2, 1)), "20일선"),
                                                 ("ma60", "#8a6d3b", (0, (1, 2)), "60일선")):
            mv = cfg[ma_key]
            if lo_y < mv < hi_y:
                ax.axhline(mv, color=ma_color, ls=ma_ls, lw=1.0, zorder=2)
                ax.text(xmax, mv, f"{ma_name} {mv:,.2f} ", fontsize=8.8, color=ma_color,
                        va="bottom", ha="right", bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.92))

        ax.text(xmax, cfg["prev"], f"전일 종가 {cfg['prev']:,.2f} ", fontsize=9.0, color=GREY,
                va="bottom", ha="right", bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.92))

        ax.scatter([x[0]], [cfg["open"]], s=40, color="#5b7fa6", zorder=7)

        lo_i = min(range(len(y)), key=lambda i: y[i])
        hi_i = max(range(len(y)), key=lambda i: y[i])
        ax.scatter([x[lo_i]], [y[lo_i]], s=44, color=DOWN, zorder=7)
        ax.annotate(f"{x[lo_i]:%H:%M} 저점 {cfg['low']:,.2f} (1분봉 {y[lo_i]:,.2f})", xy=(x[lo_i], y[lo_i]), xytext=(12, -18),
                    textcoords="offset points", fontsize=9.0, color=DOWN, ha="left", va="top",
                    bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.92))
        ax.scatter([x[hi_i]], [y[hi_i]], s=52, color=UP, zorder=7)
        ax.annotate(f"{x[hi_i]:%H:%M} 고점 {cfg['high']:,.2f}", xy=(x[hi_i], y[hi_i]), xytext=(-10, 10),
                    textcoords="offset points", fontsize=9.0, color=UP, ha="right", va="bottom",
                    bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.92))

        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
        ax.grid(axis="y", color=GRID, lw=0.9)
        clean(ax)
        ax.set_ylabel(label, fontsize=10.5, labelpad=8)
        ax.set_xlim(datetime(*TODAY, 8, 58), xmax)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
        ax.xaxis.set_major_locator(mdates.MinuteLocator(byminute=[0, 15, 30, 45]))

    # 코스피: 오후 고점(12:23)과 오후 저점(13:04), 11:19 저점 마커
    aft = [(t, v) for t, v in kospi if t.hour >= 12]
    ahi_t, ahi_v = max(aft, key=lambda p: p[1])
    alo_t, alo_v = min(aft, key=lambda p: p[1])
    ax1.scatter([ahi_t], [ahi_v], s=40, color=UP, zorder=7)
    ax1.annotate(f"{ahi_t:%H:%M} {ahi_v:,.2f}", xy=(ahi_t, ahi_v), xytext=(-8, 12),
                 textcoords="offset points", fontsize=8.8, color=UP, ha="right", va="bottom",
                 bbox=dict(boxstyle="round,pad=0.16", fc="white", ec="none", alpha=0.92))
    ax1.scatter([alo_t], [alo_v], s=40, color=RES, zorder=7)
    ax1.annotate(f"{alo_t:%H:%M} {alo_v:,.2f}", xy=(alo_t, alo_v), xytext=(-6, -14),
                 textcoords="offset points", fontsize=8.8, color=RES, ha="right", va="top",
                 bbox=dict(boxstyle="round,pad=0.16", fc="white", ec="none", alpha=0.92))
    post = [(t, v) for t, v in kospi if t.hour == 11 and t.minute <= 25]
    plo_t, plo_v = min(post, key=lambda p: p[1])
    ax1.scatter([plo_t], [plo_v], s=40, color=RES, zorder=7)
    ax1.annotate(f"{plo_t:%H:%M} {plo_v:,.2f}", xy=(plo_t, plo_v), xytext=(6, -16),
                 textcoords="offset points", fontsize=8.8, color=RES, ha="left", va="top",
                 bbox=dict(boxstyle="round,pad=0.16", fc="white", ec="none", alpha=0.92))

    ax1.set_title("코스피 — 09:58 고점 5,236 뒤 11:19 5,135, 오후는 5,152~5,178의 좁은 상자에서 5,160",
                  fontsize=12.2, color=NAVY, fontweight="bold", pad=12, loc="left")
    ax1.text(0.985, 0.96,
             "시가 5,145.57(−0.16%) · 09:04 저점 5,125.33(−0.55%) · 09:58 고점 5,236.44(+1.61%)\n"
             "11:19 5,135.17(−0.36%) · 12:23 5,177.55 · 13:04 5,152.53 · 13:34 5,160.25(+0.13%)",
             transform=ax1.transAxes, fontsize=9.0, color="#4a5460", ha="right", va="top", linespacing=1.55,
             bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#e0dbd2", alpha=0.94))
    ax2.set_title("코스닥 — 742.03~756.89, 오후에도 749~752의 좁은 범위, 13:34 750.21(+0.91%)",
                  fontsize=11.8, color=NAVY, fontweight="bold", pad=10, loc="left")
    ax2.text(0.985, 0.95,
             "시가 747.56(+0.55%) · 09:04 저점 742.03(−0.19%) · 09:47 고점 756.89(+1.81%)\n"
             "11:44 749.20 · 12:44 752.36 · 13:34 750.21(+0.91%) · 60일선 749.71 위 0.50p",
             transform=ax2.transAxes, fontsize=8.8, color="#4a5460", ha="right", va="top", linespacing=1.5,
             bbox=dict(boxstyle="round,pad=0.26", fc="white", ec="#e0dbd2", alpha=0.94))
    save(fig, f"{TAG}-index.png")


def chart_sectors():
    groups = D1["industry"]["groups"]
    srt = sorted(groups, key=lambda g: float(g["changeRate"]), reverse=True)
    top = srt[:8]
    bottom = srt[-6:][::-1]
    rows = list(reversed(bottom)) + list(reversed(top))
    rows = list(reversed(rows))
    labels = [f"{g['name']} ({g['riseCount']}↑/{g['fallCount']}↓)" for g in rows]
    vals = [float(g["changeRate"]) for g in rows]

    fig, ax = plt.subplots(figsize=(12.6, 8.2))
    fig.patch.set_facecolor("white")
    ypos = list(range(len(rows)))
    colors = [UP if v > 0 else DOWN for v in vals]
    ax.barh(ypos, vals, color=colors, height=0.62, zorder=3)
    ax.set_yticks(ypos)
    ax.set_yticklabels(labels, fontsize=9.6)
    ax.axvline(0, color="#8a939c", lw=1.0, zorder=4)
    for y, v in zip(ypos, vals):
        if v >= 0:
            ax.text(v + 0.16, y, f"+{v:.2f}%", va="center", ha="left", fontsize=9.4, color=UP, fontweight="bold")
        else:
            ax.text(v - 0.16, y, f"{v:.2f}%", va="center", ha="right", fontsize=9.4, color=DOWN, fontweight="bold")
    ax.set_xlim(min(vals) - 1.5, max(vals) + 1.5)
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    ax.set_xlabel("업종 등락률 (%) · 13:34", fontsize=10.2)
    clean(ax)
    ax.axhline(5.5, color="#d8d2c6", lw=0.9, ls=(0, (3, 3)))
    ax.set_title("업종 79개 가운데 49개 상승 — 위는 가구·건강관리·소프트웨어·생물공학·조선·건설, 아래는 창업투자·전기유틸리티",
                 fontsize=11.6, color=NAVY, fontweight="bold", pad=12, loc="left")
    fig.text(0.01, 0.012, "괄호는 업종 내 상승/하락 종목 수. 가구(11종)·건강관리기술(13종)·전기유틸리티(4종)처럼 종목 수가 적은 업종은 한두 종목이 등락률을 만든다.",
             fontsize=8.6, color=GREY, ha="left", va="bottom")
    save(fig, f"{TAG}-sectors.png")


LEADERS = [
    ("다비오", 198.50, 11815, "상장 첫날"),
    ("엠비디", 30.00, 88, "상한가"),
    ("풍원정밀", 29.90, 37, "상한가"),
    ("대호특수강우", 29.88, 5, "상한가"),
    ("아이엠비디엑스", 29.86, 12, "상한가"),
    ("다우데이타", 29.85, 675, "양자보안·상한가"),
    ("오르비텍", 24.39, 128, "원전"),
    ("E8", 23.64, 75, "GPU 수주"),
]


def chart_leaders():
    rows = list(reversed(LEADERS))
    labels = [r[0] for r in rows]
    vals = [r[1] for r in rows]
    fig, ax = plt.subplots(figsize=(12.6, 7.4))
    fig.patch.set_facecolor("white")
    ypos = list(range(len(rows)))
    ax.barh(ypos, vals, color=UP, height=0.6, zorder=3)
    ax.set_yticks(ypos)
    ax.set_yticklabels(labels, fontsize=10.6)
    for y, (name, v, tv, note) in zip(ypos, rows):
        ax.text(v + 2.0, y, f"+{v:.2f}%", va="center", ha="left", fontsize=10.2, color=UP, fontweight="bold")
        ax.text(v + 26.0, y, f"대금 {tv:,}억 · {note}", va="center", ha="left", fontsize=8.8, color="#4a5460")
    ax.set_xlim(0, 262)
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    ax.set_xlabel("전일 종가 대비 등락률 (%) · 13:34 거래소 집계", fontsize=10.2)
    clean(ax)
    ax.set_title("13:34 상승률 상위 주도주 8종목 — 다비오 거래대금 1조 1,815억(코스닥의 20.8%), 상한가 5종",
                 fontsize=12.0, color=NAVY, fontweight="bold", pad=12, loc="left")
    save(fig, f"{TAG}-leaders.png")


def chart_movers():
    fig, axes = plt.subplots(1, 3, figsize=(18.6, 6.6))
    fig.patch.set_facecolor("white")
    xmax = datetime(*TODAY, 13, 46)

    panels = [
        (axes[0], [("SK하이닉스", "#7a3fa8", 10), ("삼성전자", "#1a5fa8", -10), ("삼성전기", "#d9741a", 24)],
         "반도체 — 고점 09:58 뒤 제자리, 삼성전자는 −0.9%"),
        (axes[1], [("다우데이타", "#c02b26", 0), ("안랩", "#7a3fa8", 6), ("윈스테크넷", "#d9741a", 8), ("엔키화이트햇", "#1a5fa8", -10)],
         "정보보안 — 다우데이타 상한 유지, 안랩·윈스테크넷 반등"),
        (axes[2], [("두산", "#c02b26", 6), ("HD현대중공업", "#d9741a", 6), ("삼성E&A", "#7a3fa8", 16), ("현대건설", "#1a5fa8", 6), ("두산에너빌리티", "#1f8a4c", -16)],
         "원전·조선·건설 — 오후에도 고점 부근 유지"),
    ]
    for ax, series_cfg, title in panels:
        ends = []
        for name, color, dy in series_cfg:
            q = D2[name]
            prev = q["prev"]
            series = [(t, (v / prev - 1) * 100) for t, v in load_min(q["min"])]
            xs = [t for t, _ in series]
            ys = [v for _, v in series]
            ax.plot(xs, ys, color=color, lw=1.7, label=name)
            ax.scatter([xs[-1]], [ys[-1]], s=30, color=color, zorder=6)
            ends.append([ys[-1], xs[-1], color, name])
        # 오른쪽 끝 라벨을 세로로 겹치지 않게 벌린다
        allv = [v for e in ends for v in (0.0,)]
        lo_all = min([e[0] for e in ends] + [0.0])
        hi_all = max([e[0] for e in ends] + [0.0])
        gap = (hi_all - lo_all + 6.0) * 0.055
        ends.sort(key=lambda e: e[0])
        placed = []
        for e in ends:
            y = e[0]
            if placed and y - placed[-1] < gap:
                y = placed[-1] + gap
            placed.append(y)
            e.append(y)
        # 너무 위로 밀리지 않게 전체를 아래로 평행 이동
        over = max(e[4] for e in ends) - (hi_all + (hi_all - lo_all + 6.0) * 0.06)
        if over > 0:
            for e in ends:
                e[4] -= over
        for e in ends:
            ax.annotate(f"{e[0]:+.1f}%", xy=(e[1], e[4]), xytext=(6, 0), textcoords="offset points",
                        fontsize=8.4, color=e[2], va="center")
        ax.axhline(0, color="#8a939c", lw=1.0)
        ax.set_title(title, fontsize=11.0, color=NAVY, fontweight="bold", pad=10, loc="left")
        ax.legend(fontsize=8.0, loc="upper center", bbox_to_anchor=(0.5, -0.10), frameon=False, ncol=3)
        ax.set_ylabel("전일 종가 대비 (%)", fontsize=9.2)
        ax.grid(color=GRID, lw=0.9)
        clean(ax)
        ax.set_xlim(datetime(*TODAY, 8, 58), xmax)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
        ax.xaxis.set_major_locator(mdates.MinuteLocator(byminute=[0, 30]))
        lo, hi = ax.get_ylim()
        ax.set_ylim(lo, hi + (hi - lo) * 0.16)

    save(fig, f"{TAG}-movers.png")


if __name__ == "__main__":
    setup_font()
    chart_index()
    chart_sectors()
    chart_leaders()
    chart_movers()
