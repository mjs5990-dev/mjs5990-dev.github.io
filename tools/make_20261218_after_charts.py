#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — 2026-12-18 장후 평가용 차트 생성기 (4장)

1) 시장 인포그래픽 — 수급(코스피·코스닥) · 업종 상하위 · 거래대금 구성 · 시장 폭
2) 다비오(0012G0) 상장 첫날 1분봉 — 시초가 15,130원 · 13:51 32,000원 · 종가 28,000원
3) 다우데이타(032190) 일봉 — 상한가 24,750원과 20일선 18,032원
4) 페스카로(0015S0) 일봉 — 15:18 상한가 10,550원과 지지 8,000~8,240원, 20일선 7,250원

  python3 tools/make_20261218_after_charts.py
"""

import json
import os
from datetime import datetime, timedelta

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.ticker import FuncFormatter
import matplotlib.dates as mdates

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "assets", "charts")
SRC = "/workspace/tmp/mk1218af"

FONT_CANDIDATES = [
    "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf",
    "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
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
    have = {f.name for f in fm.fontManager.ttflist}
    for fam in ("Noto Sans CJK KR", "NanumGothic", "Malgun Gothic"):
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


def load_day(code, prev_close=None, override=None):
    """일별 API는 마지막 봉 종가에 시간외 단일가가 섞인다.
    전일(12/17) 종가와 당일(12/18) 종가를 정규장 값으로 덮어쓴다."""
    rows = json.load(open(os.path.join(SRC, "day_%s.json" % code)))
    out = []
    for r in rows:
        d = datetime.strptime(r["localDate"], "%Y%m%d")
        out.append({"t": d, "o": float(r["openPrice"]), "h": float(r["highPrice"]),
                    "l": float(r["lowPrice"]), "c": float(r["closePrice"])})
    if prev_close is not None:
        out[-2]["c"] = prev_close
    if override:
        out[-1].update(override)
    return out


def plot_slice(s, start=datetime(2026, 9, 1)):
    return next(i for i, r in enumerate(s) if r["t"] >= start)


def ma(series, n, idx):
    if idx + 1 < n:
        return None
    return sum(x["c"] for x in series[idx + 1 - n: idx + 1]) / n


# ── 그림 1. 시장 인포그래픽 ───────────────────────────────────────────────
def chart_market():
    fig = plt.figure(figsize=(13.6, 10.6))
    fig.patch.set_facecolor("white")
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.0], left=0.085, right=0.985,
                          top=0.90, bottom=0.165, hspace=0.55, wspace=0.40)

    # (1) 수급
    ax = fig.add_subplot(gs[0, 0])
    rows = [("개인", -1993, "코스피"), ("외국인", -2945, "코스피"), ("기관", 4219, "코스피"),
            ("프로그램", 4226, "코스피"), ("개인", -1475, "코스닥"), ("외국인", 726, "코스닥"),
            ("기관", 1053, "코스닥")]
    labels = ["%s (%s)" % (r[0], r[2]) for r in rows]
    vals = [r[1] / 1000.0 for r in rows]   # 천억 단위
    y = list(range(len(rows)))[::-1]
    ax.barh(y, vals, color=[UP if v > 0 else DOWN for v in vals], height=0.6, zorder=3)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=9.6, color=INK)
    ax.set_ylim(-0.7, len(rows) - 0.3)
    ax.axvline(0, color="#9aa3ad", lw=1.0, zorder=4)
    for yi, v, raw in zip(y, vals, rows):
        amt = raw[1]
        txt = ("+%s억" % format(amt, ",")) if amt > 0 else ("−%s억" % format(abs(amt), ","))
        ax.text(v + (0.12 if v > 0 else -0.12), yi, txt, fontsize=9.0, va="center",
                ha="left" if v > 0 else "right", color=UP if v > 0 else DOWN, fontweight="bold")
    ax.set_xlim(-4.6, 7.6)
    ax.set_xticks([-4, -2, 0, 2, 4, 6])
    ax.set_xticklabels(["−4,000", "−2,000", "0", "+2,000", "+4,000", "+6,000"], fontsize=8.2)
    ax.set_xlabel("순매수 금액 (억원)", fontsize=9.2, color=GREY)
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.set_title("① 수급 — 기관이 코스피에서 4,219억 순매수, 외국인은 11거래일째 2,945억 매도",
                 fontsize=10.6, color=NAVY, fontweight="bold", loc="left", pad=10)

    # (2) 업종 상·하위
    ax = fig.add_subplot(gs[0, 1])
    up6 = [("가구", 7.83, 4, 5), ("건강관리기술", 6.50, 12, 1), ("소프트웨어", 6.21, 45, 26),
           ("생물공학", 3.58, 39, 18), ("생명과학도구·서비스", 3.04, 28, 13), ("조선", 3.00, 22, 8)]
    down6 = [("전기유틸리티", -3.06, 3, 1), ("창업투자", -2.87, 39, 21),
             ("석유와가스", -2.38, 10, 8), ("출판", -2.14, 2, 4),
             ("화장품", -2.07, 21, 39), ("가스유틸리티", -2.02, 1, 9)]
    data = up6 + down6
    names = ["%s (%d↑/%d↓)" % (d[0], d[2], d[3]) for d in data][::-1]
    vals = [d[1] for d in data][::-1]
    y = list(range(len(vals)))
    ax.barh(y, vals, color=[UP if v > 0 else DOWN for v in vals], height=0.58, zorder=3)
    ax.set_yticks(y)
    ax.set_yticklabels(names, fontsize=9.0, color=INK)
    ax.set_ylim(-0.7, len(vals) - 0.25)
    ax.axvline(0, color="#9aa3ad", lw=1.0, zorder=4)
    for yi, v in zip(y, vals):
        ax.text(v + (0.35 if v > 0 else -0.35), yi,
                ("+%.2f" % v if v > 0 else "−%.2f" % abs(v)) + "%",
                fontsize=8.8, va="center", ha="left" if v > 0 else "right",
                color=UP if v > 0 else DOWN, fontweight="bold")
    ax.set_xlim(-5.2, 10.6)
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.set_title("② 업종 79개 중 46개 상승 — 가구 +7.83%, 건강관리기술 +6.50%, 소프트웨어 +6.21%",
                 fontsize=10.4, color=NAVY, fontweight="bold", loc="left", pad=10)

    # (3) 거래대금 구성 — 비중(%) 가로 막대
    ax = fig.add_subplot(gs[1, 0])
    total = 23.3210   # 조원
    parts = [("삼성전자", 3.0459, NAVY),
             ("SK하이닉스", 3.6624, "#2b5b84"),
             ("다비오", 1.6378, "#d9741a"),
             ("정보보안·양자 14종", 1.6863, "#3f8f6b"),
             ("원전·건설·조선 15종", 0.9689, "#6c8ea4"),
             ("나머지 전체", total - (3.0459 + 3.6624 + 1.6378 + 1.6863 + 0.9689), "#c9cfd6")]
    ys = list(range(len(parts)))[::-1]
    shares = [v / total * 100 for _, v, _ in parts]
    ax.barh(ys, shares, color=[p[2] for p in parts], height=0.60, zorder=3)
    ax.set_yticks(ys)
    ax.set_yticklabels([p[0] for p in parts], fontsize=9.2, color=INK)
    ax.set_xlim(0, 68)
    for yi, (name, v, _), sh in zip(ys, parts, shares):
        ax.text(sh + 1.0, yi, "%.2f조원 (%.1f%%)" % (v, sh), fontsize=8.6, va="center", ha="left",
                color=INK if sh > 3 else GREY)
    ax.set_xlabel("코스피+코스닥 거래대금 23조 3,210억원 대비 비중 (%)", fontsize=9.0, color=GREY)
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.set_title("③ 거래대금 23조 3,210억 — 삼성전자·SK하이닉스 28.8%, 다비오 7.0%, 정보보안·양자 7.2%",
                 fontsize=10.2, color=NAVY, fontweight="bold", loc="left", pad=10)

    # (4) 시장 폭
    ax = fig.add_subplot(gs[1, 1])
    mk = [("코스피", 389, 50, 468, 0), ("코스닥", 936, 95, 716, 6)]
    for i, (name, rise, flat, fall, upper) in enumerate(mk):
        tot = rise + flat + fall
        left = 0
        for v, color, lab in [(rise, UP, "상승"), (flat, "#cfd4da", "보합"), (fall, DOWN, "하락")]:
            ax.barh([1 - i], [v / tot * 100], left=left, color=color, height=0.40, zorder=3)
            if v / tot > 0.15:
                ax.text(left + v / tot * 50, 1 - i - 0.02, "%s %s (%.0f%%)" % (lab, format(v, ","), v / tot * 100),
                        fontsize=8.8, va="center", ha="center",
                        color="white" if color != "#cfd4da" else INK, fontweight="bold")
            elif v > 0:
                ax.text(left + v / tot * 50, 1 - i + 0.26, "%s %d (%.0f%%)" % (lab, v, v / tot * 100),
                        fontsize=8.4, va="bottom", ha="center",
                        color=GREY if color != UP else UP, fontweight="bold")
            left += v / tot * 100
        ax.text(0, 1 - i + 0.30, "%s · 상한가 %d" % (name, upper), fontsize=9.8, va="bottom", ha="left",
                color=INK, fontweight="bold")
    ax.set_xlim(-2, 102)
    ax.set_ylim(-0.35, 1.55)
    ax.set_yticks([])
    ax.set_xlabel("상승·보합·하락 비중 (%)", fontsize=9.2, color=GREY)
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.set_title("④ 시장 폭 — 코스피 상승 42.9%, 코스닥 53.6%…상한가 6종(코스피 0)",
                 fontsize=10.9, color=NAVY, fontweight="bold", loc="left", pad=10)

    fig.text(0.012, 0.055,
             "자료: 한국거래소 마감 집계(수급·시장 폭은 16시 무렵 잠정 집계), 네이버금융 정규장 시세. 수급은 코스피·코스닥 각각의 순매수 금액이며 프로그램은 코스피 값입니다.\n"
             "업종 등락은 네이버금융 79개 업종 분류, 괄호는 상승·하락 종목 수입니다. 거래대금 23조 3,210억원 = 코스피 15조 6,345억원 + 코스닥 7조 6,865억원.\n"
             "테마 거래대금은 대표 종목 합계이고(중복 없음), 시간외 소량 거래가 포함돼 정규장 집계와 1% 안팎 차이가 날 수 있습니다.",
             fontsize=8.4, color=GREY, linespacing=1.55)
    save(fig, "2026-12-18-after-market.png")


# ── 그림 2. 다비오 상장 첫날 1분봉 ────────────────────────────────────────
def chart_dabio():
    u = json.load(open(os.path.join(SRC, "up20.json")))["0012G0"]
    m = u["min"]
    xs = [datetime.strptime(x["localDateTime"], "%Y%m%d%H%M%S") for x in m]
    ys = [float(x["currentPrice"]) for x in m]
    # 09:00 봉의 저가(15,100)는 봉 안에서 찍힌 값이라 선은 currentPrice만 잇는다

    fig, ax = plt.subplots(figsize=(13.2, 6.4))
    fig.patch.set_facecolor("white")
    ax.plot(xs, ys, color=NAVY, lw=1.9, zorder=4, label="1분봉 종가")

    x_lab = datetime(2026, 12, 18, 15, 36)
    ax.axhline(32000, color=RES, ls=(0, (5, 3)), lw=1.25, zorder=2)
    ax.text(x_lab, 32050, "고점 32,000원 (13:51)\n공모가 대비 +220%", fontsize=9.0, color=RES,
            va="bottom", ha="left", linespacing=1.35)
    ax.axhline(28000, color="#6c8ea4", ls=(0, (5, 3)), lw=1.2, zorder=2)
    ax.axhline(24600, color=SUP, ls=(0, (5, 3)), lw=1.2, zorder=2)
    ax.text(x_lab, 24200, "지지 24,600원\n(12:46 저점)", fontsize=9.0, color=SUP,
            va="top", ha="left", linespacing=1.35)
    ax.axhspan(15100, 15130, color="#e3f0e6", alpha=0.9, zorder=1)
    ax.axhline(15130, color=SUP, ls=(0, (5, 3)), lw=1.2, zorder=2)
    ax.text(x_lab, 15450, "시초가 15,130원\n저점 15,100원", fontsize=9.0, color=SUP,
            va="bottom", ha="left", linespacing=1.35)

    pts = [(datetime(2026, 12, 18, 10, 26), 29950, "10:26\n29,950원", (0, 10), "center", "bottom"),
           (datetime(2026, 12, 18, 12, 46), 24600, "12:46\n24,600원", (0, -12), "center", "top"),
           (datetime(2026, 12, 18, 13, 51), 32000, "13:51\n32,000원", (0, 8), "center", "bottom"),
           (datetime(2026, 12, 18, 14, 5), 28000, "14:05\n28,000원", (-12, -14), "right", "top")]
    for x, y, txt, off, ha, va in pts:
        ax.scatter([x], [y], s=38, color=UP, zorder=8)
        ax.annotate(txt, xy=(x, y), xytext=off, textcoords="offset points", fontsize=8.8,
                    color=UP, fontweight="bold", ha=ha, va=va, linespacing=1.25)

    i_last = len(xs) - 1
    ax.scatter([xs[i_last]], [ys[i_last]], s=70, color=UP, zorder=9)
    ax.annotate("15:30 종가\n28,000원 (+180.00%)", xy=(xs[i_last], ys[i_last]), xytext=(-10, -14),
                textcoords="offset points", fontsize=9.4, color=UP, fontweight="bold",
                ha="right", va="top", linespacing=1.3)

    ax.set_xlim(datetime(2026, 12, 18, 8, 57), datetime(2026, 12, 18, 16, 2))
    ax.set_ylim(13800, 34200)
    ax.xaxis.set_major_locator(mdates.HourLocator(byhour=[9, 10, 11, 12, 13, 14, 15, 16]))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
    ax.set_ylabel("주가 (원)", fontsize=10.5, labelpad=8)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax.grid(axis="y", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.legend(loc="upper left", fontsize=8.8, frameon=False, ncol=2)
    ax.set_title("다비오 — 코스닥 상장 첫날, 시초가 15,130원 → 13:51 32,000원 → 종가 28,000원(+180.00%)",
                 fontsize=12.2, color=NAVY, fontweight="bold", pad=14, loc="left")
    fig.text(0.012, -0.03,
             "자료: 네이버금융 1분봉(2026-12-18 09:00~15:30). 공모가는 10,000원으로 이 축(13,800~34,200원) 아래에 있어 그리지 않았습니다. 상장 첫날 등락률은 공모가 대비이며,\n"
             "15:30 종가는 장 마감 동시호가 체결가입니다(15:19 29,400원 → 15:30 28,000원). 09:00 시초가는 15,130원, 장중 저가는 15,100원입니다. 거래대금 1조 6,378억원(KRX),\n"
             "시가총액 2,428억원, 거래량 6,584만 9,000주. 상장일 가격제한폭은 공모가의 60~400%(6,000~40,000원)로 적용돼 '상한가'에는 닿지 않았습니다.",
             fontsize=8.5, color=GREY, linespacing=1.5)
    save(fig, "2026-12-18-after-0012G0.png")


# ── 그림 3. 다우데이타 일봉 ──────────────────────────────────────────────
def chart_daou():
    full = load_day("032190", prev_close=19060, override={"o": 19610, "h": 24750, "l": 19500, "c": 24750})
    k = plot_slice(full)
    s = full[k:]
    fig, ax = plt.subplots(figsize=(13.2, 6.4))
    fig.patch.set_facecolor("white")

    ax.plot([r["t"] for r in s], [r["c"] for r in s], color=NAVY, lw=1.9, zorder=4, label="종가")
    for n, col in ((5, "#d9a441"), (20, "#6c8ea4"), (60, "#b07aa1"), (120, "#8a6a3b")):
        m = [ma(full, n, i) for i in range(k, len(full))]
        ax.plot([r["t"] for r in s], m, color=col, lw=1.2, zorder=3, label="%d일선" % n)

    x_right = s[-1]["t"] + timedelta(days=12)
    ax.axhline(24750, color=RES, ls=(0, (5, 3)), lw=1.25, zorder=2)
    ax.text(x_right, 25050, "저항 24,750원\n(12/18 고가=종가=상한가)", fontsize=9.0, color=RES,
            va="bottom", ha="left", linespacing=1.35)
    ax.axhspan(18820, 19060, color="#e3f0e6", alpha=0.75, zorder=1)
    ax.axhline(19060, color=SUP, ls=(0, (5, 3)), lw=1.2, zorder=2)
    ax.text(x_right, 19300, "지지 18,820~19,060원\n(12/17 저가·종가)", fontsize=9.0, color=SUP,
            va="bottom", ha="left", linespacing=1.35)
    ax.axhline(18032, color="#6c8ea4", ls=(0, (5, 3)), lw=1.2, zorder=2)
    ax.text(x_right, 17750, "지지 18,032원\n(20일선)", fontsize=9.0, color="#4e6b80",
            va="top", ha="left", linespacing=1.35)

    i_last = len(s) - 1
    ax.scatter([s[i_last]["t"]], [s[i_last]["c"]], s=70, color=UP, zorder=8)
    ax.annotate("12/18\n24,750원\n(+29.85%)", xy=(s[i_last]["t"], s[i_last]["c"]), xytext=(-8, 16),
                textcoords="offset points", fontsize=9.6, color=UP, fontweight="bold",
                ha="right", va="bottom", linespacing=1.35)

    ax.set_ylim(13800, 26800)
    ax.set_xlim(s[0]["t"] - timedelta(days=2), s[-1]["t"] + timedelta(days=32))
    ax.set_ylabel("주가 (원)", fontsize=10.5, labelpad=8)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax.grid(axis="y", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.legend(loc="upper left", fontsize=8.6, frameon=False, ncol=5, columnspacing=1.1, handlelength=1.5)
    ax.set_title("다우데이타 — 10:21 상한가 24,750원(6월 이후 최고), 20일선 18,032원과는 37% 거리",
                 fontsize=12.2, color=NAVY, fontweight="bold", pad=14, loc="left")
    m5 = ma(full, 5, len(full) - 1)
    m20 = ma(full, 20, len(full) - 1)
    m60 = ma(full, 60, len(full) - 1)
    m120 = ma(full, 120, len(full) - 1)
    fig.text(0.012, -0.02,
             "자료: 네이버금융 일별 시세(2026-09-01~12-18 표시, 이동평균은 앞 구간 포함). 12월 17일 봉 종가와 12월 18일 봉은 정규장 값(시가 19,610원·고가 24,750원·저가 19,500원·종가 24,750원)으로\n"
             "덮어썼습니다(일별 API의 12/17 종가는 시간외 단일가 19,270원). 5일선 %s원·20일선 %s원·60일선 %s원·120일선 %s원은 12/18 정규장 종가 기준입니다.\n"
             "12/18 거래대금 731억원(KRX, 넥스트레이드 포함 통합 1,811억원), 시가총액 9,479억원, PER 3.07배·PBR 0.50배. 2월 23일 고가 31,450원(네이버 52주 최고 31,900원)은 이 축 위에 있습니다." % (format(m5, ",.0f"), format(m20, ",.0f"), format(m60, ",.0f"), format(m120, ",.0f")),
             fontsize=8.5, color=GREY, linespacing=1.5)
    save(fig, "2026-12-18-after-032190.png")


# ── 그림 4. 페스카로 일봉 ────────────────────────────────────────────────
def chart_fescaro():
    full = load_day("0015S0", prev_close=8120, override={"o": 8240, "h": 10550, "l": 8000, "c": 10550})
    k = plot_slice(full)
    s = full[k:]
    fig, ax = plt.subplots(figsize=(13.2, 6.4))
    fig.patch.set_facecolor("white")

    ax.plot([r["t"] for r in s], [r["c"] for r in s], color=NAVY, lw=1.9, zorder=4, label="종가")
    for n, col in ((5, "#d9a441"), (20, "#6c8ea4"), (60, "#b07aa1"), (120, "#8a6a3b")):
        m = [ma(full, n, i) for i in range(k, len(full))]
        ax.plot([r["t"] for r in s], m, color=col, lw=1.2, zorder=3, label="%d일선" % n)

    x_right = s[-1]["t"] + timedelta(days=12)
    ax.axhline(10550, color=RES, ls=(0, (5, 3)), lw=1.25, zorder=2)
    ax.text(x_right, 10620, "저항 10,550원\n(12/18 상한가=고가=종가)", fontsize=9.0, color=RES,
            va="bottom", ha="left", linespacing=1.35)
    ax.axhspan(8000, 8240, color="#e3f0e6", alpha=0.75, zorder=1)
    ax.axhline(8000, color=SUP, ls=(0, (5, 3)), lw=1.2, zorder=2)
    ax.text(x_right, 7860, "지지 8,000~8,240원\n(12/18 저가·시가)", fontsize=9.0, color=SUP,
            va="top", ha="left", linespacing=1.35)
    ax.axhline(7250, color="#6c8ea4", ls=(0, (5, 3)), lw=1.2, zorder=2)
    ax.text(x_right, 7120, "지지 7,250원\n(20일선)", fontsize=9.0, color="#4e6b80",
            va="top", ha="left", linespacing=1.35)

    i_last = len(s) - 1
    ax.scatter([s[i_last]["t"]], [s[i_last]["c"]], s=70, color=UP, zorder=8)
    ax.annotate("12/18\n10,550원\n(+29.93%)", xy=(s[i_last]["t"], s[i_last]["c"]), xytext=(-8, 16),
                textcoords="offset points", fontsize=9.6, color=UP, fontweight="bold",
                ha="right", va="bottom", linespacing=1.35)

    ax.set_ylim(4600, 11400)
    ax.set_xlim(s[0]["t"] - timedelta(days=2), s[-1]["t"] + timedelta(days=32))
    ax.set_ylabel("주가 (원)", fontsize=10.5, labelpad=8)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax.grid(axis="y", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.legend(loc="upper left", fontsize=8.6, frameon=False, ncol=5, columnspacing=1.1, handlelength=1.5)
    ax.set_title("페스카로 — 15:18 상한가 10,550원, 9월 15일 고점 10,040원을 넘어섰다",
                 fontsize=12.2, color=NAVY, fontweight="bold", pad=14, loc="left")
    m5 = ma(full, 5, len(full) - 1)
    m20 = ma(full, 20, len(full) - 1)
    m60 = ma(full, 60, len(full) - 1)
    m120 = ma(full, 120, len(full) - 1)
    fig.text(0.012, -0.02,
             "자료: 네이버금융 일별 시세(2026-09-01~12-18 표시, 이동평균은 앞 구간 포함). 12월 17일 봉 종가와 12월 18일 봉은 정규장 값(시가 8,240원·고가 10,550원·저가 8,000원·종가 10,550원)으로\n"
             "덮어썼습니다(일별 API의 12/17 종가는 시간외 단일가 8,270원). 5일선 %s원·20일선 %s원·60일선 %s원·120일선 %s원은 12/18 정규장 종가 기준입니다.\n"
             "12/18 거래대금 467억원, 시가총액 1,041억원, PER 29.97배·PBR 1.77배. 2025년 12월 10일 상장 첫날 고가(47,000원)·네이버 52주 최고(28,300원)는 이 축 위에 있습니다." % (format(m5, ",.0f"), format(m20, ",.0f"), format(m60, ",.0f"), format(m120, ",.0f")),
             fontsize=8.5, color=GREY, linespacing=1.5)
    save(fig, "2026-12-18-after-0015S0.png")


if __name__ == "__main__":
    setup_font()
    chart_market()
    chart_dabio()
    chart_daou()
    chart_fescaro()
