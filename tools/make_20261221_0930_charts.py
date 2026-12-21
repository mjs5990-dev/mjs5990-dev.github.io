#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""수급맥 — 2026-12-21 09:30 장중 시황용 차트 생성기

1) 코스피·코스닥 09:00~09:44 분봉 (시가·09:15 저점·09:00 고점)
2) 업종 등락률 상위 8 / 하위 6 (79개 업종, 09:43)
3) 주도주 8종목 등락률 + 거래대금
4) 정보보안·양자 / 자동차·로봇 / 반도체 09:00~09:44 분봉 (전일 종가 대비 %)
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
SRC = "/workspace/tmp/mk1221a"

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

TAG = "2026-12-21-intraday-0930"
TODAY = (2026, 12, 21)

KOSPI = dict(prev=5150.48, open=5212.94, low=5182.19, high=5220.30, cur=5199.54, ma5=5097.02, ma20=5118.36)
KOSDAQ = dict(prev=746.92, open=756.89, low=756.89, high=765.96, cur=762.78, ma5=739.52, ma20=714.27, ma60=748.22)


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
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13.4, 10.8), gridspec_kw={"height_ratios": [1.25, 1]})
    fig.patch.set_facecolor("white")

    for ax, series, cfg, label, color, ma_lines in (
            (ax1, kospi, KOSPI, "코스피", NAVY, (("ma5", SUP, (0, (5, 3)), "5일선"),
                                                 ("ma20", "#2b8a5a", (0, (2, 2)), "20일선"))),
            (ax2, kosdaq, KOSDAQ, "코스닥", "#1f4e79", (("ma60", "#8a6d3b", (0, (1, 2)), "60일선"),
                                                         ("ma5", SUP, (0, (5, 3)), "5일선")))):
        x = [t for t, _ in series]
        y = [v for _, v in series]
        ref_vals = [cfg["prev"], cfg["open"], cfg["high"], cfg["low"]] + [cfg[k] for k, _, _, _ in ma_lines]
        lo_all, hi_all = min(min(y), min(ref_vals)), max(max(y), max(ref_vals))
        span = hi_all - lo_all
        lo_y, hi_y = lo_all - span * 0.20, hi_all + span * 0.26
        ax.set_ylim(lo_y, hi_y)

        ax.plot(x, y, color=color, lw=1.9, zorder=4, label=label)
        ax.axhline(cfg["prev"], color="#9aa3ad", ls=(0, (2, 2)), lw=1.0, zorder=2)
        for ma_key, ma_color, ma_ls, ma_name in ma_lines:
            mv = cfg[ma_key]
            if lo_y < mv < hi_y:
                ax.axhline(mv, color=ma_color, ls=ma_ls, lw=1.0, zorder=2)
                ax.text(x[-1], mv, f"{ma_name} {mv:,.2f} ", fontsize=8.8, color=ma_color,
                        va="bottom", ha="right", bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.92))

        ax.text(x[-1], cfg["prev"], f"전일 종가 {cfg['prev']:,.2f} ", fontsize=9.0, color=GREY,
                va=("bottom" if ax is ax1 else "top"), ha="right",
                bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.92))

        ax.scatter([x[0]], [cfg["open"]], s=40, color="#5b7fa6", zorder=7)
        ax.annotate(f"시가 {cfg['open']:,.2f}", xy=(x[0], cfg["open"]), xytext=(8, -14 if ax is ax1 else 12),
                    textcoords="offset points", fontsize=8.8, color="#5b7fa6", ha="left",
                    va=("top" if ax is ax1 else "bottom"),
                    bbox=dict(boxstyle="round,pad=0.16", fc="white", ec="none", alpha=0.92))

        hi_i = max(range(len(y)), key=lambda i: y[i])
        lo_i = min(range(len(y)), key=lambda i: y[i])
        if ax is ax1:
            ax.scatter([x[hi_i]], [y[hi_i]], s=52, color=UP, zorder=7)
            ax.annotate(f"09:00 고점 {cfg['high']:,.2f} (+1.36%)", xy=(x[hi_i], y[hi_i]), xytext=(12, 2),
                        textcoords="offset points", fontsize=9.0, color=UP, ha="left", va="center",
                        bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.92))
            ax.scatter([x[lo_i]], [y[lo_i]], s=44, color=DOWN, zorder=7)
            ax.annotate(f"09:15 저점 {cfg['low']:,.2f} (−0.62%)", xy=(x[lo_i], y[lo_i]), xytext=(8, -12),
                        textcoords="offset points", fontsize=9.0, color=DOWN, ha="left", va="top",
                        bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.92))
            ax.scatter([x[-1]], [y[-1]], s=40, color=NAVY, zorder=7)
            ax.annotate("09:43 5,199.54 (+0.95%)", xy=(x[-1], y[-1]), xytext=(6, 8),
                        textcoords="offset points", fontsize=9.2, color=NAVY, fontweight="bold", ha="left", va="bottom",
                        bbox=dict(boxstyle="round,pad=0.16", fc="white", ec="none", alpha=0.95))
        else:
            ax.scatter([x[hi_i]], [y[hi_i]], s=52, color=UP, zorder=7)
            ax.annotate("09:04 고점 765.96 (+2.55%)", xy=(x[hi_i], y[hi_i]), xytext=(12, 0),
                        textcoords="offset points", fontsize=9.0, color=UP, ha="left", va="center",
                        bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.92))
            ax.scatter([x[lo_i]], [y[lo_i]], s=44, color=DOWN, zorder=7)
            ax.annotate("09:22 1분봉 758.80 (저점)", xy=(x[lo_i], y[lo_i]), xytext=(8, -12),
                        textcoords="offset points", fontsize=9.0, color=DOWN, ha="left", va="top",
                        bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.92))
            ax.scatter([x[-1]], [y[-1]], s=40, color="#1f4e79", zorder=7)
            ax.annotate("09:43 762.78 (+2.12%)", xy=(x[-1], y[-1]), xytext=(6, 8),
                        textcoords="offset points", fontsize=9.2, color="#1f4e79", fontweight="bold", ha="left", va="bottom",
                        bbox=dict(boxstyle="round,pad=0.16", fc="white", ec="none", alpha=0.95))

        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
        ax.grid(axis="y", color=GRID, lw=0.9)
        clean(ax)
        ax.set_ylabel(label, fontsize=10.5, labelpad=8)
        ax.set_xlim(datetime(*TODAY, 8, 58), datetime(*TODAY, 9, 47))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
        ax.xaxis.set_major_locator(mdates.MinuteLocator(byminute=[0, 10, 20, 30, 40]))

    ax1.set_title("코스피 — 시가 5,212.94(+1.21%)로 열어 09:00 5,220.30 뒤 09:15 5,182.19(+0.62%), 09:43 5,199.54(+0.95%)",
                  fontsize=12.2, color=NAVY, fontweight="bold", pad=12, loc="left")
    ax1.text(0.988, 0.96,
             "시가 5,212.94(+1.21%) · 09:00 고점 5,220.30(+1.36%) · 09:15 저점 5,182.19(+0.62%) · 09:43 5,199.54(+0.95%)\n"
             "5일선 5,097.02 위 102.5p · 20일선 5,118.36 위 81.2p · 60일선 5,617.28 아래 417.7p",
             transform=ax1.transAxes, fontsize=8.8, color="#4a5460", ha="right", va="top", linespacing=1.5,
             bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#e0dbd2", alpha=0.94))

    ax2.set_title("코스닥 — 756.89로 열어 09:04 765.96(+2.55%), 09:22 758.80 뒤 09:43 762.78(+2.12%)",
                  fontsize=11.8, color=NAVY, fontweight="bold", pad=10, loc="left")
    ax2.text(0.988, 0.95,
             "시가 756.89(+1.33%) · 09:04 고점 765.96(+2.55%) · 09:22 1분봉 758.80 · 09:43 762.78(+2.12%)\n"
             "5일선 739.52 위 23.3p · 60일선 748.22 위 14.6p · 20일선 714.27 위 48.5p",
             transform=ax2.transAxes, fontsize=8.6, color="#4a5460", ha="right", va="top", linespacing=1.5,
             bbox=dict(boxstyle="round,pad=0.26", fc="white", ec="#e0dbd2", alpha=0.94))
    save(fig, f"{TAG}-index.png")


def chart_sectors():
    groups = D1["industry"]["groups"]
    srt = sorted(groups, key=lambda g: float(g["changeRate"]), reverse=True)
    top = srt[:8]
    bottom = srt[-6:][::-1]
    rows = list(reversed(bottom)) + list(reversed(top))
    rows = list(reversed(rows))
    labels = [f"{g['name']} ({g['riseCount']}↑/{g['fallCount']}↓/{g['totalCount']}종)" for g in rows]
    vals = [float(g["changeRate"]) for g in rows]

    fig, ax = plt.subplots(figsize=(12.8, 8.4))
    fig.patch.set_facecolor("white")
    ypos = list(range(len(rows)))
    colors = [UP if v > 0 else DOWN for v in vals]
    ax.barh(ypos, vals, color=colors, height=0.62, zorder=3)
    ax.set_yticks(ypos)
    ax.set_yticklabels(labels, fontsize=9.4)
    ax.axvline(0, color="#8a939c", lw=1.0, zorder=4)
    for y, v in zip(ypos, vals):
        if v >= 0:
            ax.text(v + 0.16, y, f"+{v:.2f}%", va="center", ha="left", fontsize=9.6, color=UP, fontweight="bold")
        else:
            ax.text(v - 0.16, y, f"{v:.2f}%", va="center", ha="right", fontsize=9.4, color=DOWN, fontweight="bold")
    ax.set_xlim(min(vals) - 1.5, max(vals) + 1.5)
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    ax.set_xlabel("업종 등락률 (%) · 09:43", fontsize=10.2)
    clean(ax)
    ax.axhline(5.5, color="#d8d2c6", lw=0.9, ls=(0, (3, 3)))
    ax.set_title("업종 79개 가운데 64개 상승 — 위는 소프트웨어·전자제품·자동차, 아래는 가구·문구류·화장품",
                 fontsize=11.4, color=NAVY, fontweight="bold", pad=12, loc="left")
    fig.text(0.01, 0.012, "괄호는 업종 내 상승/하락/전체 종목 수. 문구류·담배(1종)·가구(11종)·전자제품(16종)처럼 종목 수가 적은 업종은 한두 종목이 등락률을 만든다.",
             fontsize=8.4, color=GREY, ha="left", va="bottom")
    save(fig, f"{TAG}-sectors.png")


LEADERS = [
    ("인터엑스", 175.63, 3358, "코스닥 상장 첫날"),
    ("엠로", 29.99, 51, "상한가 · AI 에이전트"),
    ("마크로젠", 29.98, 158, "상한가 · 비대면진료"),
    ("아이엠비디엑스", 29.93, 33, "상한가 · 유전체"),
    ("지니너스", 29.86, 54, "상한가 · 유전체"),
    ("소마젠", 29.85, 26, "상한가 · 유전체"),
    ("엠비디", 29.82, 39, "상한가"),
    ("우리넷", 26.01, 465, "양자암호·QKD"),
]


def chart_leaders():
    rows = list(reversed(LEADERS))
    labels = [r[0] for r in rows]
    vals = [r[1] for r in rows]
    fig, ax = plt.subplots(figsize=(13.2, 7.4))
    fig.patch.set_facecolor("white")
    ypos = list(range(len(rows)))
    ax.barh(ypos, vals, color=UP, height=0.6, zorder=3)
    ax.set_yticks(ypos)
    ax.set_yticklabels(labels, fontsize=10.6)
    for y, (name, v, tv, note) in zip(ypos, rows):
        ax.text(v + 2.0, y, f"+{v:.2f}%", va="center", ha="left", fontsize=10.2, color=UP, fontweight="bold")
        ax.text(v + 24.0, y, f"대금 {tv:,}억 · {note}", va="center", ha="left", fontsize=8.8, color="#4a5460")
    ax.set_xlim(0, 275)
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    ax.set_xlabel("전일 종가 대비 등락률 (%) · 09:44 거래소 집계", fontsize=10.2)
    clean(ax)
    ax.set_title("09:44 상승률 상위 주도주 8종목 — 인터엑스 거래대금 3,358억, 코스닥 상한가 6종",
                 fontsize=12.0, color=NAVY, fontweight="bold", pad=12, loc="left")
    save(fig, f"{TAG}-leaders.png")


def chart_movers():
    fig, axes = plt.subplots(1, 3, figsize=(18.6, 6.6))
    fig.patch.set_facecolor("white")
    xmax = datetime(*TODAY, 9, 48)

    panels = [
        (axes[0], [("엔키화이트햇", "#c02b26", 6), ("안랩", "#1a5fa8", -2), ("드림시큐리티", "#d9741a", 10),
                   ("윈스테크넷", "#1f8a4c", 0), ("우리넷", "#7a3fa8", -8)],
         "정보보안·양자 — 엔키 +16.8%·드림시큐리티 +20.9%·우리넷 +26.0%"),
        (axes[1], [("현대차", "#c02b26", 5), ("현대모비스", "#d9741a", 2), ("현대오토에버", "#7a3fa8", 9),
                   ("기아", "#1a5fa8", -6), ("LG전자", "#1f8a4c", -12)],
         "자동차·로봇 — 기아 CES 2027 발표에 현대차 +7.5%·LG전자 +7.8%"),
        (axes[2], [("삼성전자", "#1a5fa8", 8), ("SK하이닉스", "#7a3fa8", 10), ("삼성전기", "#d9741a", -10)],
         "반도체 — 수출 역대 최대에도 삼성전자 +0.2%·SK하이닉스 −0.5%"),
    ]
    for ax, series_cfg, title in panels:
        ends = []
        for name, color, _ in series_cfg:
            q = D2[name]
            prev = q["prev"]
            series = [(t, (v / prev - 1) * 100) for t, v in load_min(q["min"])]
            xs = [t for t, _ in series]
            ys = [v for _, v in series]
            ax.plot(xs, ys, color=color, lw=1.7, label=name)
            ax.scatter([xs[-1]], [ys[-1]], s=30, color=color, zorder=6)
            ends.append([ys[-1], xs[-1], color, name])
        lo_all = min([e[0] for e in ends] + [0.0])
        hi_all = max([e[0] for e in ends] + [0.0])
        span = hi_all - lo_all + 6.0
        gap = span * 0.055
        ends.sort(key=lambda e: e[0])
        placed = []
        for e in ends:
            y = e[0]
            if placed and y - placed[-1] < gap:
                y = placed[-1] + gap
            placed.append(y)
            e.append(y)
        over = max(e[4] for e in ends) - (hi_all + span * 0.06)
        if over > 0:
            for e in ends:
                e[4] -= over
        for e in ends:
            ax.annotate(f"{e[0]:+.1f}%", xy=(e[1], e[4]), xytext=(6, 0), textcoords="offset points",
                        fontsize=8.4, color=e[2], va="center")
        ax.axhline(0, color="#8a939c", lw=1.0)
        ax.set_title(title, fontsize=10.4, color=NAVY, fontweight="bold", pad=10, loc="left")
        ax.legend(fontsize=8.0, loc="upper center", bbox_to_anchor=(0.5, -0.10), frameon=False, ncol=3)
        ax.set_ylabel("전일 종가 대비 (%)", fontsize=9.2)
        ax.grid(color=GRID, lw=0.9)
        clean(ax)
        ax.set_xlim(datetime(*TODAY, 8, 58), xmax)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
        ax.xaxis.set_major_locator(mdates.MinuteLocator(byminute=[0, 15, 30, 45]))
        lo, hi = ax.get_ylim()
        ax.set_ylim(lo, hi + (hi - lo) * 0.16)

    save(fig, f"{TAG}-movers.png")


if __name__ == "__main__":
    setup_font()
    chart_index()
    chart_sectors()
    chart_leaders()
    chart_movers()
