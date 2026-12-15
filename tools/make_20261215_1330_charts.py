#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — 2026-12-15 13:30 장중 시황용 차트 생성기

1) 코스피·코스닥 09:00~13:37 분봉 (5,000선 이탈 10:11, 4,900선 이탈 13:30, 저점 4,899.99)
2) 업종 등락률 — 오른 업종 6개 전체 + 내린 업종 하위 10
3) 13:38 주도주 등락률 + 거래대금 (지역화폐·핀테크 / AI 소프트웨어 / 기타)
4) 엔키화이트햇 분봉 + 보안·인증 9종의 09:45 → 11:38 → 13:37 등락률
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
SRC = "/workspace/tmp/mk1330d/data"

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
GOLD = "#8a6d1f"

TAG = "2026-12-15-intraday-1330"
PREV_KOSPI = 5131.24
PREV_KOSDAQ = 734.17
MA20_KOSPI = 5102.85
MA5_KOSPI = 5227.19
MA5_KOSDAQ = 726.00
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


# ── 그림 1. 코스피·코스닥 09:00~13:37 ──────────────────────────────────────
def chart_index():
    kospi = load_min("min_kospi4")
    kosdaq = load_min("min_kosdaq4")
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13.0, 9.8), gridspec_kw={"height_ratios": [1.3, 1]})
    fig.patch.set_facecolor("white")

    x1 = [t for t, _ in kospi]
    y1 = [v for _, v in kospi]
    ax1.plot(x1, y1, color=NAVY, lw=2.1, zorder=4)
    ax1.axhline(5000, color=RES, ls=(0, (1, 1.6)), lw=1.5, zorder=3)
    ax1.text(datetime(*TODAY, 9, 2), 5003.0, "5,000선", fontsize=9.8, color=RES, va="bottom", ha="left")
    ax1.axhline(4900, color=UP, ls=(0, (1, 1.6)), lw=1.5, zorder=3)
    ax1.text(datetime(*TODAY, 9, 2), 4904.0, "4,900선", fontsize=9.8, color=UP, va="bottom", ha="left")
    ax1.axhline(MA20_KOSPI, color=SUP, ls=(0, (5, 3)), lw=1.3, zorder=2)
    ax1.text(datetime(*TODAY, 12, 40), MA20_KOSPI + 3.0, "20일선 5,102.85", fontsize=9.4, color=SUP, va="bottom", ha="right")
    ax1.axhline(PREV_KOSPI, color="#9aa3ad", ls=(0, (2, 2)), lw=1.0, zorder=2)
    ax1.text(x1[0], PREV_KOSPI + 3.0, "전일 종가 5,131.24", fontsize=9.2, color=GREY, va="bottom", ha="left")

    ax1.scatter([x1[0]], [y1[0]], s=40, color=GREY, zorder=7)
    ax1.text(0.012, 0.93, "09:00 시가 5,101.39 (5,105.12 출발)", transform=ax1.transAxes,
             fontsize=9.4, color=GREY, ha="left", va="top")

    # 5,000 이탈 (10:11) — 축 안 고정 좌표로 라벨
    brk = next((t, v) for t, v in kospi if v < 5000)
    ax1.scatter([brk[0]], [brk[1]], s=46, color=RES, zorder=7)
    ax1.text(0.225, 0.235, "10:11 5,000선 이탈 %.2f" % brk[1], transform=ax1.transAxes,
             fontsize=9.6, color=RES, ha="left", va="bottom")

    lo_i = min(range(len(y1)), key=lambda i: y1[i])
    ax1.scatter([x1[lo_i]], [y1[lo_i]], s=52, color=UP, zorder=8)
    ax1.text(0.245, 0.09, "13:30 저점 %.2f (4,900선 이탈)" % y1[lo_i],
             transform=ax1.transAxes, fontsize=9.8, color=UP, ha="left", va="bottom")

    pm_hi = max([(t, v) for t, v in kospi if t.hour >= 11 and t.minute >= 20] or kospi, key=lambda r: r[1])
    ax1.scatter([pm_hi[0]], [pm_hi[1]], s=40, color="#7a6a3a", zorder=7)
    ax1.text(0.405, 0.60, "11:35 반등 고점 %.2f" % pm_hi[1], transform=ax1.transAxes,
             fontsize=9.4, color="#7a6a3a", ha="left", va="bottom")

    ax1.scatter([x1[-1]], [y1[-1]], s=58, color=NAVY, zorder=9)
    ax1.text(0.845, 0.62, "13:43 %s (1분봉)\n%+.2f%%" % (format(int(y1[-1]), ","), (y1[-1] / PREV_KOSPI - 1) * 100),
             transform=ax1.transAxes, fontsize=9.9, color=NAVY, fontweight="bold", ha="left", va="center")

    ax1.set_ylabel("코스피", fontsize=10.5, labelpad=8)
    ax1.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax1.grid(axis="y", color=GRID, lw=0.9)
    ax1.set_axisbelow(True)
    for spine in ("top", "right"):
        ax1.spines[spine].set_visible(False)
    ax1.set_title("코스피 — 오전 10:11 5,000선, 오후 13:30 4,900선까지. 저점 4,899.99",
                  fontsize=12.8, color=NAVY, fontweight="bold", pad=12, loc="left")

    x2 = [t for t, _ in kosdaq]
    y2 = [v for _, v in kosdaq]
    ax2.plot(x2, y2, color="#2b6f6a", lw=2.1, zorder=4)
    ax2.axhline(PREV_KOSDAQ, color="#9aa3ad", ls=(0, (2, 2)), lw=1.0, zorder=2)
    ax2.text(x2[-1], PREV_KOSDAQ + 0.10, "전일 종가 734.17", fontsize=9.2, color=GREY, va="bottom", ha="right")
    ax2.axhline(MA5_KOSDAQ, color=SUP, ls=(0, (5, 3)), lw=1.1, zorder=2)
    ax2.text(datetime(*TODAY, 9, 2), MA5_KOSDAQ - 0.55, "5일선 726.00", fontsize=9.2, color=SUP, va="top", ha="left")

    hi2 = max(range(len(y2)), key=lambda i: y2[i])
    lo2 = min(range(len(y2)), key=lambda i: y2[i])
    ax2.scatter([x2[hi2]], [y2[hi2]], s=40, color=RES, zorder=7)
    ax2.text(0.245, 0.88, "09:33 고점 %.2f (+%.2f%%)" % (y2[hi2], (y2[hi2] / PREV_KOSDAQ - 1) * 100),
             transform=ax2.transAxes, fontsize=9.4, color=RES, ha="left", va="top")
    ax2.scatter([x2[lo2]], [y2[lo2]], s=46, color=DOWN, zorder=7)
    ax2.text(0.62, 0.10, "13:29 저점 %.2f (틱 715.98)" % y2[lo2], transform=ax2.transAxes,
             fontsize=9.6, color=DOWN, ha="left", va="bottom")
    ax2.scatter([x2[-1]], [y2[-1]], s=54, color="#1b4f4b", zorder=8)
    ax2.text(0.905, 0.62, "13:44 %.2f (1분봉) %+.2f%%" % (y2[-1], (y2[-1] / PREV_KOSDAQ - 1) * 100),
             transform=ax2.transAxes, fontsize=9.9, color="#1b4f4b", fontweight="bold", ha="left", va="center")
    ax2.set_ylabel("코스닥", fontsize=10.5, labelpad=8)
    ax2.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.2f}"))
    ax2.grid(axis="y", color=GRID, lw=0.9)
    ax2.set_axisbelow(True)
    for spine in ("top", "right"):
        ax2.spines[spine].set_visible(False)
    ax2.set_title("코스닥 — 장 초 738.41에서 13:29 716.13까지. 5일선 726.00을 계속 밑돈다",
                  fontsize=11.8, color="#1b4f4b", fontweight="bold", pad=10, loc="left")

    start = datetime(*TODAY, 8, 57)
    end = datetime(*TODAY, 13, 50)
    ax1.set_xlim(start, end)
    ax2.set_xlim(start, end)
    ticks = [datetime(*TODAY, h, m) for h, m in ((9, 0), (9, 30), (10, 0), (10, 30), (11, 0), (11, 30), (12, 0), (12, 30), (13, 0), (13, 30))]
    for a in (ax1, ax2):
        a.set_xticks(ticks)
        a.set_xticklabels([t.strftime("%H:%M") for t in ticks], fontsize=9.2)
    fig.text(0.01, -0.01,
             "1분봉 종가. 표의 실시간 값과는 집계 시점이 달라 소수점·포인트가 다를 수 있습니다(코스피 장중 저점 4,899.99는 13:30 1분봉이자 실시간 틱 값).",
             fontsize=8.8, color=GREY)
    save(fig, TAG + "-index.png")


# ── 그림 2. 업종 등락률 ────────────────────────────────────────────────────
def chart_sectors():
    ind = json.load(open(os.path.join(SRC, "industry4.json")))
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

    fig, ax = plt.subplots(figsize=(11.6, 8.4))
    fig.patch.set_facecolor("white")
    ypos = list(range(len(labels)))
    ax.barh(ypos, vals, color=cols, height=0.68, zorder=3)
    ax.axvline(0, color="#8d97a3", lw=1.1, zorder=4)
    for y, v in zip(ypos, vals):
        off = 0.16 if v > 0 else -0.16
        ax.text(v + off, y, "%+.2f%%" % v, va="center", ha="left" if v > 0 else "right",
                fontsize=9.6, color=(UP if v > 0 else DOWN), fontweight="bold", zorder=5)
    ax.set_yticks(ypos)
    ax.set_yticklabels(labels, fontsize=9.6)
    ax.set_xlim(-9.6, 5.4)
    ax.set_ylim(-0.7, len(labels) - 0.3)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:+.0f}%"))
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.set_title("업종 79개 가운데 오른 곳은 6개 — 은행 −8.95%, 남은 73개가 모두 내렸다",
                 fontsize=12.6, color=NAVY, fontweight="bold", pad=14, loc="left")
    fig.text(0.012, 0.012,
             "2026-12-15 13:43 네이버금융 업종 분류. 괄호는 업종 내 상승/하락 종목 수. 반도체와반도체장비 −4.21%(20↑/156↓/180)는 하위 10위 밖.",
             fontsize=8.7, color=GREY)
    save(fig, TAG + "-sectors.png")


# ── 그림 3. 주도주 등락률 + 거래대금 ──────────────────────────────────────
def chart_leaders():
    # (이름, 등락률, 거래대금 억원, 테마)
    data = [
        ("웹케시", 29.95, 191, "지역화폐·핀테크"),
        ("쿠콘", 24.45, 1017, "지역화폐·핀테크"),
        ("더즌", 29.24, 339, "지역화폐·핀테크"),
        ("갤럭시아머니트리", 19.44, 352, "지역화폐·핀테크"),
        ("코나아이", 6.32, 887, "지역화폐·핀테크"),
        ("네오사피엔스", 29.90, 29, "AI 소프트웨어·에이전트"),
        ("인텔리빅스", 21.22, 872, "AI 소프트웨어·에이전트"),
        ("매드업", 20.83, 1512, "AI 소프트웨어·에이전트"),
        ("래블업", 14.31, 206, "AI 소프트웨어·에이전트"),
        ("폴라리스AI", 12.63, 291, "AI 소프트웨어·에이전트"),
        ("하이젠알앤엠", 7.13, 269, "로봇·기타"),
    ]
    colors = {"지역화폐·핀테크": "#1f6f5c", "AI 소프트웨어·에이전트": "#8c3b2e", "로봇·기타": GOLD}
    # 등락률 오름차순으로 그려야 위에서부터 큰 값이 보인다
    data = sorted(data, key=lambda r: r[1])

    fig, ax = plt.subplots(figsize=(11.8, 8.0))
    fig.patch.set_facecolor("white")
    ypos = range(len(data))
    ax.barh(list(ypos), [d[1] for d in data], color=[colors[d[3]] for d in data], height=0.66, zorder=3)
    for y, d in zip(ypos, data):
        ax.text(d[1] + 0.45, y, "%+.2f%%   대금 %s억" % (d[1], format(d[2], ",")),
                va="center", ha="left", fontsize=9.6, color=INK, zorder=5)
    ax.set_yticks(list(ypos))
    ax.set_yticklabels([d[0] for d in data], fontsize=10.2)
    ax.set_xlim(0, 43)
    ax.set_ylim(-0.7, len(data) - 0.3)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, p: f"+{v:.0f}%"))
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.set_title("지수 −4%대에서도 두 자릿수로 오른 종목 — 지역화폐·결제와 AI 소프트웨어",
                 fontsize=12.6, color=NAVY, fontweight="bold", pad=14, loc="left")
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in colors.values()]
    ax.legend(handles, list(colors.keys()), loc="lower right", frameon=False, fontsize=9.4)
    fig.text(0.012, 0.012,
             "2026-12-15 13:45~13:46 네이버금융 실시간 시세. 등락률은 전일 종가 대비, 거래대금은 정규장 누적(넥스트레이드 포함).",
             fontsize=8.7, color=GREY)
    save(fig, TAG + "-leaders.png")


# ── 그림 4. 보안·인증의 하루 ──────────────────────────────────────────────
def chart_security():
    enkey = load_min("m4_enkey")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.2, 6.6), gridspec_kw={"width_ratios": [1.15, 1]})
    fig.patch.set_facecolor("white")

    x = [t for t, _ in enkey]
    y = [v for _, v in enkey]
    ax1.plot(x, y, color="#7b2d26", lw=2.0, zorder=4)
    ax1.axhline(72800, color="#9aa3ad", ls=(0, (2, 2)), lw=1.0, zorder=2)
    ax1.text(x[0], 72800 + 600, "전일 종가 72,800", fontsize=9.0, color=GREY, va="bottom", ha="left")
    hi = max(range(len(y)), key=lambda i: y[i])
    lo = min(range(len(y)), key=lambda i: y[i])
    ax1.scatter([x[hi]], [y[hi]], s=44, color=RES, zorder=7)
    ax1.text(0.10, 0.97, "장 초 고점 89,000 (09:0x)", transform=ax1.transAxes, fontsize=9.4, color=RES, ha="left", va="top")
    ax1.scatter([x[lo]], [y[lo]], s=48, color=DOWN, zorder=7)
    ax1.text(0.045, 0.16, "13:3x 저점 67,800 (−6.87%)", transform=ax1.transAxes, fontsize=9.4, color=DOWN, ha="left", va="bottom")
    ax1.text(0.60, 0.55, "시가 84,400\n(전일 대비 +15.9% 출발)", transform=ax1.transAxes,
             fontsize=9.4, color=INK, ha="left", va="center")
    ax1.set_ylabel("엔키화이트햇 (원)", fontsize=10.0, labelpad=8)
    ax1.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax1.grid(axis="y", color=GRID, lw=0.9)
    ax1.set_axisbelow(True)
    for spine in ("top", "right"):
        ax1.spines[spine].set_visible(False)
    ticks = [datetime(*TODAY, h, m) for h, m in ((9, 0), (10, 0), (11, 0), (12, 0), (13, 0), (13, 30))]
    ax1.set_xticks(ticks)
    ax1.set_xticklabels([t.strftime("%H:%M") for t in ticks], fontsize=9.0)
    ax1.set_xlim(datetime(*TODAY, 8, 57), datetime(*TODAY, 13, 50))
    ax1.set_title("엔키화이트햇 — 상한가 다음 날, 시가 +15.9%에서 저가 −6.9%까지", fontsize=11.6,
                  color="#7b2d26", fontweight="bold", pad=10, loc="left")

    names = ["엔키화이트햇", "안랩", "윈스테크넷", "지니언스", "한국전자인증", "엑스게이트", "휴네시온", "샌즈랩", "파수AI"]
    t0945 = [4.26, 0.75, 3.54, -2.43, -6.18, -2.85, -4.95, -5.77, -5.01]
    t1138 = [2.61, -1.69, -1.01, -5.53, -7.32, -7.44, -8.42, -8.55, -7.55]
    t1337 = [-3.71, -3.94, -1.52, -8.22, -8.29, -9.81, -10.26, -9.94, -10.89]

    idx = range(len(names))
    h = 0.26
    ax2.barh([i + h for i in idx], t0945, height=h, color="#9db8cf", label="09:45", zorder=3)
    ax2.barh(list(idx), t1138, height=h, color="#4a7ba7", label="11:38", zorder=3)
    ax2.barh([i - h for i in idx], t1337, height=h, color="#7b2d26", label="13:45", zorder=3)
    ax2.axvline(0, color="#8d97a3", lw=1.0, zorder=4)
    for i, v in enumerate(t1337):
        ax2.text(-14.2, i - h, "%+.2f%%" % v, va="center", ha="left", fontsize=8.6, color="#7b2d26", zorder=5)
    ax2.set_yticks(list(idx))
    ax2.set_yticklabels(names, fontsize=9.4)
    ax2.set_xlim(-15.6, 7.5)
    ax2.xaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:+.0f}%"))
    ax2.grid(axis="x", color=GRID, lw=0.9)
    ax2.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax2.spines[spine].set_visible(False)
    ax2.tick_params(axis="y", length=0)
    ax2.legend(loc="upper right", frameon=False, fontsize=9.2)
    ax2.set_title("보안·인증 9종 — 오전에 플러스였던 종목이 오후에는 하나도 없다", fontsize=11.6,
                  color=NAVY, fontweight="bold", pad=10, loc="left")
    fig.text(0.012, 0.01,
             "왼쪽 1분봉은 09:00~13:44, 오른쪽 막대의 13:45는 네이버금융 실시간 등락률(09:45·11:38·13:45). 당일 고가 89,000원은 장 초 1분봉에 잡히지 않아 텍스트로 표시.",
             fontsize=8.7, color=GREY)
    save(fig, TAG + "-security.png")


if __name__ == "__main__":
    setup_font()
    chart_index()
    chart_sectors()
    chart_leaders()
    chart_security()
