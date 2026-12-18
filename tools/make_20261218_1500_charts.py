#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""수급맥 — 2026-12-18 15:00 장중 시황용 차트 생성기

1) 코스피·코스닥 09:00~15:09 분봉
2) 업종 등락률 상위 8 / 하위 6 (79개 업종, 15:08)
3) 상승률 상위 주도주 8종목 등락률 + 거래대금
4) 반도체 / 정보보안 / 원전·조선·건설 09:00~15:09 분봉 (전일 종가 대비 %)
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
SRC = "/workspace/tmp/mk1218d"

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

TAG = "2026-12-18-intraday-1500"
TODAY = (2026, 12, 18)
CUT = datetime(*TODAY, 15, 9)

KOSPI = dict(prev=5153.66, open=5145.57, low=5116.37, high=5236.44, cur=5117.29,
             ma5=5079.79, ma20=5104.33, ma60=5648.23)
KOSDAQ = dict(prev=743.46, open=747.56, low=742.03, high=756.89, cur=743.98,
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
    out = []
    for r in rows:
        t = datetime.strptime(r["localDateTime"], "%Y%m%d%H%M%S")
        if t <= CUT:
            out.append((t, float(r["currentPrice"])))
    return out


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
    xmax = datetime(*TODAY, 15, 34)

    for ax, series, cfg, label, color in (
            (ax1, kospi, KOSPI, "코스피", NAVY),
            (ax2, kosdaq, KOSDAQ, "코스닥", "#1f4e79")):
        prev_va = "bottom" if ax is ax1 else "top"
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
                va=prev_va, ha="right", bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.92))

        ax.scatter([x[0]], [cfg["open"]], s=40, color="#5b7fa6", zorder=7)

        hi_i = max(range(len(y)), key=lambda i: y[i])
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

    def at(series, hhmm):
        for t, v in series:
            if f"{t:%H%M}" == hhmm:
                return t, v
        raise KeyError(hhmm)

    # 코스피 저점 라벨(15:08)과 현재값
    ax1.scatter([kospi[-1][0]], [kospi[-1][1]], s=44, color=DOWN, zorder=7)
    ax1.annotate("15:08 저점 5,115.15 (1분봉 종가)", xy=(kospi[-1][0], kospi[-1][1]), xytext=(-8, -16),
                 textcoords="offset points", fontsize=8.8, color=DOWN, ha="right", va="top",
                 bbox=dict(boxstyle="round,pad=0.16", fc="white", ec="none", alpha=0.92))
    ax1.annotate("15:08 5,117.29 (−0.71%)", xy=(kospi[-1][0], 5117.29), xytext=(10, 8),
                 textcoords="offset points", fontsize=9.4, color=NAVY, fontweight="bold", ha="left", va="bottom",
                 bbox=dict(boxstyle="round,pad=0.16", fc="white", ec="none", alpha=0.95))

    # 코스피 주요 지점: 09:04 오전 저점, 13:34(직전 시황), 14:19 오후 고점, 14:24 5,150 이탈(점만), 14:52 오전 저점 이탈
    for hhmm, txt, offset, col, ha in (
            ("0904", "09:04 5,125.33 (오전 저점 · 14:52 이탈)", (10, -18), RES, "left"),
            ("1334", "13:34 5,160.25 (직전 시황)", (0, 22), GREY, "center"),
            ("1419", "14:19 5,164.38 (오후 고점)", (4, 14), UP, "left"),
            ("1452", "14:52 5,124.45", (-8, -16), DOWN, "right")):
        t, v = at(kospi, hhmm)
        ax1.scatter([t], [v], s=34, color=col, zorder=7)
        ax1.annotate(txt, xy=(t, v), xytext=offset, textcoords="offset points", fontsize=8.4, color=col,
                     ha=ha, va=("top" if offset[1] < 0 else "bottom"),
                     bbox=dict(boxstyle="round,pad=0.14", fc="white", ec="none", alpha=0.90))
    t24, v24 = at(kospi, "1424")
    ax1.scatter([t24], [v24], s=40, color=RES, zorder=8)

    ax1.set_title("코스피 — 14:24 5,150 이탈, 14:52 오전 저점 5,125.33도 깬 뒤 15:08 5,115.15, 5,117.29(−0.71%)",
                  fontsize=12.0, color=NAVY, fontweight="bold", pad=12, loc="left")
    ax1.text(0.985, 0.96,
             "시가 5,145.57(−0.16%) · 09:04 저점 5,125.33(−0.55%) · 09:58 고점 5,236.44(+1.61%) · 11:19 5,135.17\n"
             "13:34 5,160.25(+0.13%) → 14:24 5,150 이탈 → 14:52 5,124.45 → 15:08 5,117.29(−0.71%)\n"
             "5일선 5,079.79 위 37.5p · 20일선 5,104.33 위 13.0p · 고점 대비 −119.15p(−2.28%)",
             transform=ax1.transAxes, fontsize=8.8, color="#4a5460", ha="right", va="top", linespacing=1.5,
             bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#e0dbd2", alpha=0.94))

    # 코스닥 09:04 저점·15:08 저점 라벨
    lo_idx = min(range(len(kosdaq)), key=lambda i: kosdaq[i][1])
    ax2.scatter([kosdaq[lo_idx][0]], [kosdaq[lo_idx][1]], s=44, color=DOWN, zorder=7)
    ax2.annotate("09:04 저점 742.03 (1분봉 742.10)", xy=(kosdaq[lo_idx][0], kosdaq[lo_idx][1]), xytext=(10, -14),
                 textcoords="offset points", fontsize=8.6, color=DOWN, ha="left", va="top",
                 bbox=dict(boxstyle="round,pad=0.16", fc="white", ec="none", alpha=0.92))
    ax2.scatter([kosdaq[-1][0]], [kosdaq[-1][1]], s=44, color=DOWN, zorder=7)
    ax2.annotate("15:08 저점 743.67 (1분봉)", xy=(kosdaq[-1][0], kosdaq[-1][1]), xytext=(-8, -14),
                 textcoords="offset points", fontsize=8.6, color=DOWN, ha="right", va="top",
                 bbox=dict(boxstyle="round,pad=0.16", fc="white", ec="none", alpha=0.92))
    ax2.annotate("15:08 743.98 (+0.07%)", xy=(kosdaq[-1][0], 743.98), xytext=(10, 6),
                 textcoords="offset points", fontsize=9.2, color="#1f4e79", fontweight="bold", ha="left", va="bottom",
                 bbox=dict(boxstyle="round,pad=0.16", fc="white", ec="none", alpha=0.95))

    # 코스닥 주요 지점: 13:34, 14:19 오후 고점, 14:48 60일선 아래
    for hhmm, txt, offset, col, ha in (
            ("1334", "13:34 750.07", (0, 20), GREY, "center"),
            ("1419", "14:19 751.44 (오후 고점)", (4, 12), UP, "left"),
            ("1448", "14:48 747.97 (60일선 아래로)", (-4, -20), DOWN, "right")):
        t, v = at(kosdaq, hhmm)
        ax2.scatter([t], [v], s=34, color=col, zorder=7)
        ax2.annotate(txt, xy=(t, v), xytext=offset, textcoords="offset points", fontsize=8.4, color=col,
                     ha=ha, va=("top" if offset[1] < 0 else "bottom"),
                     bbox=dict(boxstyle="round,pad=0.14", fc="white", ec="none", alpha=0.90))

    ax2.set_title("코스닥 — 60일선 749.71 아래로 내려와 743.67까지, 그래도 전일 종가 743.46 위 743.98(+0.07%)",
                  fontsize=11.6, color=NAVY, fontweight="bold", pad=10, loc="left")
    ax2.text(0.985, 0.95,
             "시가 747.56(+0.55%) · 09:04 저점 742.03(−0.19%) · 09:47 고점 756.89(+1.81%)\n"
             "13:34 750.07 → 14:19 751.44 → 15:08 743.67(1분봉) · 15:08 743.98(+0.07%) · 60일선 749.71 아래 5.73p",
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
            ax.text(v + 0.16, y, f"+{v:.2f}%", va="center", ha="left", fontsize=9.4, color=UP, fontweight="bold")
        else:
            ax.text(v - 0.16, y, f"{v:.2f}%", va="center", ha="right", fontsize=9.4, color=DOWN, fontweight="bold")
    ax.set_xlim(min(vals) - 1.5, max(vals) + 1.5)
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    ax.set_xlabel("업종 등락률 (%) · 15:08", fontsize=10.2)
    clean(ax)
    ax.axhline(5.5, color="#d8d2c6", lw=0.9, ls=(0, (3, 3)))
    ax.set_title("업종 79개 가운데 41개 상승 — 위는 가구·소프트웨어·건강관리기술·생물공학·조선, 아래는 창업투자·전기유틸리티·석유와가스",
                 fontsize=11.2, color=NAVY, fontweight="bold", pad=12, loc="left")
    fig.text(0.01, 0.012, "괄호는 업종 내 상승/하락/전체 종목 수. 문구류(1종)·전기유틸리티(4종)·가구(11종)·건강관리기술(13종)처럼 종목 수가 적은 업종은 한두 종목이 등락률을 만든다.",
             fontsize=8.4, color=GREY, ha="left", va="bottom")
    save(fig, f"{TAG}-sectors.png")


LEADERS = [
    ("다비오", 202.50, 15797, "상장 첫날 · 코스닥의 21.9%"),
    ("엠비디", 30.00, 89, "상한가"),
    ("풍원정밀", 29.90, 37, "상한가"),
    ("대호특수강우", 29.88, 5, "상한가"),
    ("아이엠비디엑스", 29.86, 12, "상한가"),
    ("다우데이타", 29.85, 730, "양자보안·상한가"),
    ("페스카로", 28.45, 430, "15:07 고 10,490"),
    ("오르비텍", 26.83, 191, "원전"),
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
        ax.text(v + 27.0, y, f"대금 {tv:,}억 · {note}", va="center", ha="left", fontsize=8.8, color="#4a5460")
    ax.set_xlim(0, 315)
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    ax.set_xlabel("전일 종가 대비 등락률 (%) · 15:08 거래소 집계", fontsize=10.2)
    clean(ax)
    ax.set_title("15:08 상승률 상위 주도주 8종목 — 다비오 거래대금 1조 5,797억(코스닥의 21.9%), 상한가 5종 유지",
                 fontsize=12.0, color=NAVY, fontweight="bold", pad=12, loc="left")
    save(fig, f"{TAG}-leaders.png")


def chart_movers():
    fig, axes = plt.subplots(1, 3, figsize=(18.6, 6.6))
    fig.patch.set_facecolor("white")
    xmax = datetime(*TODAY, 15, 22)

    panels = [
        (axes[0], [("SK하이닉스", "#7a3fa8", 10), ("삼성전자", "#1a5fa8", -10), ("삼성전기", "#d9741a", 24)],
         "반도체 — 삼성전자 −1.6%·SK하이닉스 −1.0%, 오전 고점을 넘지 못했다"),
        (axes[1], [("안랩", "#c02b26", 6), ("다우데이타", "#d9741a", 0), ("엔키화이트햇", "#7a3fa8", 8),
                   ("윈스테크넷", "#1f8a4c", -6), ("페스카로", "#1a5fa8", -14)],
         "정보보안 — 안랩 14:27 337,000원, 다우데이타 상한 유지"),
        (axes[2], [("두산", "#c02b26", 6), ("HD현대중공업", "#d9741a", 6), ("삼성E&A", "#7a3fa8", 16),
                   ("현대건설", "#1a5fa8", 6), ("두산에너빌리티", "#1f8a4c", -16)],
         "원전·조선·건설 — 오후 고점에서 물러났지만 +4~6% 유지"),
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
        over = max(e[4] for e in ends) - (hi_all + (hi_all - lo_all + 6.0) * 0.06)
        if over > 0:
            for e in ends:
                e[4] -= over
        for e in ends:
            ax.annotate(f"{e[0]:+.1f}%", xy=(e[1], e[4]), xytext=(6, 0), textcoords="offset points",
                        fontsize=8.4, color=e[2], va="center")
        ax.axhline(0, color="#8a939c", lw=1.0)
        ax.set_title(title, fontsize=10.6, color=NAVY, fontweight="bold", pad=10, loc="left")
        ax.legend(fontsize=8.0, loc="upper center", bbox_to_anchor=(0.5, -0.10), frameon=False, ncol=3)
        ax.set_ylabel("전일 종가 대비 (%)", fontsize=9.2)
        ax.grid(color=GRID, lw=0.9)
        clean(ax)
        ax.set_xlim(datetime(*TODAY, 8, 58), xmax)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
        ax.xaxis.set_major_locator(mdates.MinuteLocator(byminute=[0]))
        lo, hi = ax.get_ylim()
        ax.set_ylim(lo, hi + (hi - lo) * 0.16)

    save(fig, f"{TAG}-movers.png")


if __name__ == "__main__":
    setup_font()
    chart_index()
    chart_sectors()
    chart_leaders()
    chart_movers()
