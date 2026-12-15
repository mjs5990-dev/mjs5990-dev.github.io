#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""수급맥 — 2026-12-15 15:00 장중 시황(정규장 마감 기준) 차트 생성기"""

import json
import os
import re
import datetime

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.ticker import FuncFormatter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "assets", "charts")
SRC = "/workspace/tmp/mk1500d/data"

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

TAG = "2026-12-15-intraday-1500"
PREV_KOSPI = 5131.24
PREV_KOSDAQ = 734.17
MA20_KOSPI = 5102.85
MA5_KOSPI = 5227.19
MA5_KOSDAQ = 726.00
TODAY = (2026, 12, 15)


def load(n):
    return json.load(open(os.path.join(SRC, n + ".json")))


def money_to_eok(s):
    if s is None:
        return None
    s = str(s).replace(",", "")
    jo = re.search(r"([\d.]+)조", s)
    eok = re.search(r"([\d.]+)억", s)
    v = 0.0
    if jo:
        v += float(jo.group(1)) * 10000
    if eok:
        v += float(eok.group(1))
    return v


def num(s):
    if s is None:
        return None
    return float(str(s).replace(",", "").replace("+", "").replace("%", ""))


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
    rows = load(name)
    if isinstance(rows, dict):
        rows = rows.get("priceInfo", [])
    return [(datetime.datetime.strptime(r["localDateTime"], "%Y%m%d%H%M%S"), float(r["currentPrice"])) for r in rows]


IDX = load("idx_b")
QS = load("q_b")
INTEG = load("integ_b")


def close_of(key):
    return num(QS[key]["price"]), num(QS[key]["rate"])


# ── 그림 1. 코스피·코스닥 09:00~15:30 ────────────────────────────────────
def chart_index():
    kospi = load_min("min_kospi_b")
    kosdaq = load_min("min_kosdaq_b")
    kc, kr = 5010.04, -2.36
    qc, qr = 740.52, 0.86
    kospi = kospi + [(datetime.datetime(*TODAY, 15, 30), kc)]
    kosdaq = kosdaq + [(datetime.datetime(*TODAY, 15, 30), qc)]

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13.0, 10.2), gridspec_kw={"height_ratios": [1.25, 1]})
    fig.patch.set_facecolor("white")

    x1 = [t for t, _ in kospi]
    y1 = [v for _, v in kospi]
    ax1.plot(x1, y1, color=NAVY, lw=2.1, zorder=4)
    ax1.axhline(5000, color=RES, ls=(0, (1, 1.6)), lw=1.5, zorder=3)
    ax1.text(datetime.datetime(*TODAY, 9, 3), 5004.0, "5,000선", fontsize=9.8, color=RES, va="bottom", ha="left")
    ax1.axhline(MA20_KOSPI, color=SUP, ls=(0, (5, 3)), lw=1.3, zorder=2)
    ax1.text(datetime.datetime(*TODAY, 9, 3), MA20_KOSPI + 3.0, "20일선 5,102.85", fontsize=9.4, color=SUP, va="bottom", ha="left")
    ax1.axhline(PREV_KOSPI, color="#9aa3ad", ls=(0, (2, 2)), lw=1.0, zorder=2)

    ax1.scatter([x1[0]], [y1[0]], s=40, color=GREY, zorder=7)
    ax1.text(0.012, 0.95, "09:00 시가 5,101.39 (시가 5,105.12, −0.51%)", transform=ax1.transAxes,
             fontsize=9.4, color=GREY, ha="left", va="top")

    brk = next(((t, v) for t, v in kospi if v < 5000), None)
    if brk:
        ax1.scatter([brk[0]], [brk[1]], s=46, color=RES, zorder=7)
        ax1.text(0.135, 0.20, "10:11 5,000선 이탈 %.2f" % brk[1], transform=ax1.transAxes, fontsize=9.6,
                 color=RES, ha="left", va="bottom")

    lo_i = min(range(len(y1)), key=lambda i: y1[i])
    ax1.scatter([x1[lo_i]], [y1[lo_i]], s=52, color=UP, zorder=8)
    ax1.text(0.335, 0.055, "13:30 저점 %.2f (−4.51%%)" % y1[lo_i], transform=ax1.transAxes, fontsize=9.8,
             color=UP, ha="left", va="bottom")

    ax1.scatter([x1[-1]], [y1[-1]], s=58, color=NAVY, zorder=9)
    ax1.text(0.615, 0.90, "종가 %s  %+.2f%%" % (format(kc, ",.2f"), kr), transform=ax1.transAxes,
             fontsize=10.8, color=NAVY, fontweight="bold", ha="left", va="center")

    ax1.set_ylabel("코스피", fontsize=10.5, labelpad=8)
    ax1.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax1.grid(axis="y", color=GRID, lw=0.9)
    ax1.set_axisbelow(True)
    for spine in ("top", "right"):
        ax1.spines[spine].set_visible(False)
    ax1.set_title("코스피 — 13:30 4,899.99까지 밀린 뒤 5,010.04로 마감, 저점에서 110p 회복",
                  fontsize=12.8, color=NAVY, fontweight="bold", pad=12, loc="left")

    x2 = [t for t, _ in kosdaq]
    y2 = [v for _, v in kosdaq]
    ax2.plot(x2, y2, color="#2b6f6a", lw=2.1, zorder=4)
    ax2.axhline(PREV_KOSDAQ, color="#9aa3ad", ls=(0, (2, 2)), lw=1.0, zorder=2)
    ax2.text(x2[-1], PREV_KOSDAQ + 0.14, "전일 종가 734.17", fontsize=9.2, color=GREY, va="bottom", ha="right")
    ax2.axhline(MA5_KOSDAQ, color=SUP, ls=(0, (5, 3)), lw=1.1, zorder=2)
    ax2.text(datetime.datetime(*TODAY, 9, 3), MA5_KOSDAQ + 0.32, "5일선 726.00", fontsize=9.2, color=SUP, va="bottom", ha="left")

    hi2 = max(range(len(y2)), key=lambda i: y2[i])
    lo2 = min(range(len(y2)), key=lambda i: y2[i])
    ax2.scatter([x2[hi2]], [y2[hi2]], s=40, color=RES, zorder=7)
    ax2.text(0.60, 0.86, "15:20 고점 %.2f" % y2[hi2], transform=ax2.transAxes, fontsize=9.4, color=RES,
             ha="left", va="top")
    ax2.scatter([x2[lo2]], [y2[lo2]], s=46, color=DOWN, zorder=7)
    ax2.text(0.30, 0.10, "13:29 저점 %.2f (−2.48%%)" % y2[lo2], transform=ax2.transAxes, fontsize=9.6,
             color=DOWN, ha="left", va="bottom")
    ax2.scatter([x2[-1]], [y2[-1]], s=54, color="#1b4f4b", zorder=8)
    ax2.text(0.60, 0.965, "종가 %.2f  %+.2f%%" % (qc, qr), transform=ax2.transAxes, fontsize=10.6,
             color="#1b4f4b", fontweight="bold", ha="left", va="center")
    ax2.set_ylabel("코스닥", fontsize=10.5, labelpad=8)
    ax2.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.2f}"))
    ax2.grid(axis="y", color=GRID, lw=0.9)
    ax2.set_axisbelow(True)
    for spine in ("top", "right"):
        ax2.spines[spine].set_visible(False)
    ax2.set_title("코스닥 — 13:29 715.98에서 되돌아 740.52, 장 마감에 당일 고점", fontsize=11.8,
                  color="#1b4f4b", fontweight="bold", pad=10, loc="left")

    start = datetime.datetime(*TODAY, 8, 57)
    end = datetime.datetime(*TODAY, 15, 40)
    ticks = [datetime.datetime(*TODAY, h, m) for h, m in ((9, 0), (10, 0), (11, 0), (12, 0), (13, 0), (14, 0), (15, 0))]
    for a in (ax1, ax2):
        a.set_xlim(start, end)
        a.set_xticks(ticks)
        a.set_xticklabels([t.strftime("%H:%M") for t in ticks], fontsize=9.2)
    fig.text(0.01, -0.01,
             "1분봉 종가(09:00~15:29)에 정규장 종가(15:30)를 이어 붙였습니다. 코스피 15:30 값은 마감 동시호가 체결가입니다.",
             fontsize=8.8, color=GREY)
    save(fig, TAG + "-index.png")


# ── 그림 2. 업종 등락률 ────────────────────────────────────────────────────
def chart_sectors():
    ind = load("industry_b")["groups"]

    def rate(r):
        try:
            return float(r["changeRate"].replace("+", ""))
        except Exception:
            return 0.0

    up_all = [r for r in sorted(ind, key=rate, reverse=True) if rate(r) > 0]
    up = up_all[:12]
    down = sorted(ind, key=rate)[:10]
    sel = list(reversed(down)) + list(reversed(up))
    labels, vals, cols = [], [], []
    for r in sel:
        labels.append("%s (%s↑/%s↓)" % (r["name"], r.get("riseCount", 0), r.get("fallCount", 0)))
        v = rate(r)
        vals.append(v)
        cols.append(UP if v > 0 else DOWN)

    fig, ax = plt.subplots(figsize=(11.8, 8.8))
    fig.patch.set_facecolor("white")
    ypos = list(range(len(labels)))
    ax.barh(ypos, vals, color=cols, height=0.68, zorder=3)
    ax.axvline(0, color="#8d97a3", lw=1.1, zorder=4)
    for y, v in zip(ypos, vals):
        off = 0.11 if v > 0 else -0.11
        ax.text(v + off, y, "%+.2f%%" % v, va="center", ha="left" if v > 0 else "right",
                fontsize=9.6, color=(UP if v > 0 else DOWN), fontweight="bold", zorder=5)
    ax.set_yticks(ypos)
    ax.set_yticklabels(labels, fontsize=9.6)
    ax.set_xlim(-9.0, 9.0)
    ax.set_ylim(-0.7, len(labels) - 0.3)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:+.0f}%"))
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.set_title("업종 79개 가운데 오른 곳은 20개 — 은행은 11종목이 모두 내렸다", fontsize=12.6, color=NAVY,
                 fontweight="bold", pad=14, loc="left")
    fig.text(0.012, 0.012,
             "2026-12-15 정규장 마감 네이버금융 업종 분류. 위쪽은 오른 업종 20개 중 상위 12개, 괄호는 업종 내 상승/하락 종목 수.",
             fontsize=8.7, color=GREY)
    save(fig, TAG + "-sectors.png")


# ── 그림 3. 주도주 등락률 + 거래대금 ──────────────────────────────────────
def chart_leaders(items):
    data = []
    for key, label, theme in items:
        price, rate = close_of(key)
        val = money_to_eok(INTEG.get(key, {}).get("value"))
        data.append((label, rate, val or 0, theme))
    colors = {"지역화폐·핀테크": "#1f6f5c", "AI 소프트웨어": "#8c3b2e", "로봇·자동화": GOLD}
    data = sorted(data, key=lambda r: r[1])

    fig, ax = plt.subplots(figsize=(11.8, 8.2))
    fig.patch.set_facecolor("white")
    ypos = list(range(len(data)))
    ax.barh(ypos, [d[1] for d in data], color=[colors[d[3]] for d in data], height=0.66, zorder=3)
    for y, d in zip(ypos, data):
        lbl = "%+.2f%%   대금 %s" % (d[1], ("%s억" % format(int(round(d[2])), ",")) if d[2] < 10000 else
                                    ("%d조 %s억" % (int(d[2] // 10000), format(int(round(d[2] % 10000)), ","))))
        ax.text(d[1] + 0.5, y, lbl, va="center", ha="left", fontsize=9.6, color=INK, zorder=5)
    ax.set_yticks(ypos)
    ax.set_yticklabels([d[0] for d in data], fontsize=10.2)
    ax.set_xlim(0, 46)
    ax.set_ylim(-0.7, len(data) - 0.3)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, p: f"+{v:.0f}%"))
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.set_title("코스피 −2.4%인 날 두 자릿수로 오른 쪽 — 지역화폐·결제, AI 소프트웨어, 로봇",
                 fontsize=12.6, color=NAVY, fontweight="bold", pad=14, loc="left")
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in colors.values()]
    ax.legend(handles, list(colors.keys()), loc="lower right", frameon=False, fontsize=9.4)
    fig.text(0.012, 0.012, "2026-12-15 정규장 종가·누적 거래대금(넥스트레이드 포함). 등락률은 전일 종가 대비.",
             fontsize=8.7, color=GREY)
    save(fig, TAG + "-leaders.png")


# ── 그림 4. 보안·인증의 반전 ──────────────────────────────────────────────
def chart_security():
    enkey = load_min("m_b_enkey")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.2, 6.8), gridspec_kw={"width_ratios": [1.15, 1]})
    fig.patch.set_facecolor("white")

    x = [t for t, _ in enkey]
    y = [v for _, v in enkey]
    ax1.plot(x, y, color="#7b2d26", lw=2.0, zorder=4)
    ax1.axhline(72800, color="#9aa3ad", ls=(0, (2, 2)), lw=1.0, zorder=2)
    ax1.text(x[0], 72800 + 900, "전일 종가 72,800", fontsize=9.0, color=GREY, va="bottom", ha="left")
    hi = max(range(len(y)), key=lambda i: y[i])
    lo = min(range(len(y)), key=lambda i: y[i])
    ax1.scatter([x[hi]], [y[hi]], s=44, color=RES, zorder=7)
    ax1.text(0.10, 0.96, "장 초 고점 89,000", transform=ax1.transAxes, fontsize=9.4, color=RES, ha="left", va="top")
    ax1.scatter([x[lo]], [y[lo]], s=48, color=DOWN, zorder=7)
    ax1.text(0.36, 0.12, "13:35 저점 68,400 (틱 67,800)", transform=ax1.transAxes, fontsize=9.4, color=DOWN,
             ha="left", va="bottom")
    price, rate = close_of("enkey")
    ax1.text(0.60, 0.60, "종가 %s원\n%+.2f%%" % (format(int(price), ","), rate), transform=ax1.transAxes,
             fontsize=10.2, color="#7b2d26", fontweight="bold", ha="left", va="center")
    ax1.set_ylabel("엔키화이트햇 (원)", fontsize=10.0, labelpad=8)
    ax1.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax1.grid(axis="y", color=GRID, lw=0.9)
    ax1.set_axisbelow(True)
    for spine in ("top", "right"):
        ax1.spines[spine].set_visible(False)
    ticks = [datetime.datetime(*TODAY, h, m) for h, m in ((9, 0), (10, 0), (11, 0), (12, 0), (13, 0), (14, 0), (15, 0))]
    ax1.set_xticks(ticks)
    ax1.set_xticklabels([t.strftime("%H:%M") for t in ticks], fontsize=9.0)
    ax1.set_xlim(datetime.datetime(*TODAY, 8, 57), datetime.datetime(*TODAY, 15, 40))
    ax1.set_title("엔키화이트햇 — 저가 −6.87%에서 종가 +1.37%로", fontsize=11.6, color="#7b2d26",
                  fontweight="bold", pad=10, loc="left")

    names = [("엔키화이트햇", "enkey"), ("안랩", "ahnlab"), ("지니언스", "genians"), ("윈스테크넷", "wins"),
             ("한국전자인증", "hncert"), ("파수AI", "fasoo"), ("엑스게이트", "xgate"), ("휴네시온", "hunesion"),
             ("샌즈랩", "sandsz"), ("아이씨티케이", "ictk")]
    t0945 = [4.26, 0.75, -2.43, 3.54, -6.18, -5.01, -2.85, -4.95, -5.77, None]
    t1138 = [2.61, -1.69, -5.53, -1.01, -7.32, -7.55, -7.44, -8.42, -8.55, None]
    t1337 = [-3.71, -3.94, -8.22, -1.52, -8.29, -10.89, -9.81, -10.26, -9.94, None]
    tclose = [close_of(k)[1] for _, k in names]

    idx = range(len(names))
    h = 0.2
    ax2.barh([i + 1.5 * h for i in idx], [v if v is not None else 0 for v in t0945], height=h, color="#b9cddd", label="09:45", zorder=3)
    ax2.barh([i + 0.5 * h for i in idx], [v if v is not None else 0 for v in t1138], height=h, color="#7ba1c0", label="11:38", zorder=3)
    ax2.barh([i - 0.5 * h for i in idx], [v if v is not None else 0 for v in t1337], height=h, color="#3f6c93", label="13:45", zorder=3)
    ax2.barh([i - 1.5 * h for i in idx], tclose, height=h, color="#7b2d26", label="종가", zorder=3)
    ax2.axvline(0, color="#8d97a3", lw=1.0, zorder=4)
    for i, v in enumerate(tclose):
        ax2.text(v + (0.4 if v >= 0 else -0.4), i - 1.5 * h, "%+.2f%%" % v, va="center",
                 ha="left" if v >= 0 else "right", fontsize=8.4, color="#7b2d26", zorder=5)
    ax2.set_yticks(list(idx))
    ax2.set_yticklabels([n for n, _ in names], fontsize=9.4)
    ax2.set_xlim(-16.5, 11.0)
    ax2.set_ylim(-2.0, len(names) - 0.3)
    ax2.xaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:+.0f}%"))
    ax2.grid(axis="x", color=GRID, lw=0.9)
    ax2.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax2.spines[spine].set_visible(False)
    ax2.tick_params(axis="y", length=0)
    ax2.legend(loc="lower center", frameon=False, fontsize=9.2, ncol=4)
    ax2.set_title("보안·인증 10종 — 13:45에 전부 마이너스였던 종목의 종가", fontsize=11.6, color=NAVY,
                  fontweight="bold", pad=10, loc="left")
    fig.text(0.012, 0.01,
             "왼쪽 1분봉은 09:00~15:30, 오른쪽 막대는 09:45·11:38·13:45 장중 값과 정규장 종가. 아이씨티케이는 09:45·11:38·13:45 값을 확인하지 못해 종가만 표시했습니다.",
             fontsize=8.7, color=GREY)
    save(fig, TAG + "-security.png")


if __name__ == "__main__":
    setup_font()
    chart_index()
    chart_sectors()
    chart_leaders([
        ("coocon", "쿠콘", "지역화폐·핀테크"),
        ("webcash", "웹케시", "지역화폐·핀테크"),
        ("thezone", "더즌", "지역화폐·핀테크"),
        ("kona", "코나아이", "지역화폐·핀테크"),
        ("galaxia", "갤럭시아머니트리", "지역화폐·핀테크"),
        ("madup", "매드업", "AI 소프트웨어"),
        ("intelli", "인텔리빅스", "AI 소프트웨어"),
        ("lablup", "래블업", "AI 소프트웨어"),
        ("neosap", "네오사피엔스", "AI 소프트웨어"),
        ("higen", "하이젠알앤엠", "로봇·자동화"),
        ("rainbow", "레인보우로보틱스", "로봇·자동화"),
        ("spg", "에스피지", "로봇·자동화"),
    ])
    chart_security()
