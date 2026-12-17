#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — 2026-12-17 장후 평가용 차트 생성기 (4장)

1) 시장 인포그래픽 — 수급(코스피·코스닥) · 업종 상하위 · 거래대금 구성 · 시장 폭
2) 윈스테크넷(136540) 일봉 — 상한가 자리 24,300원과 시가·저가 18,500~18,610원, 20일선
3) 안랩(053800) 일봉 — 308,000원(+25.71%) 신고가와 지지 241,500~245,000원, 20일선
4) 엔키화이트햇(0091L0) 상장 5거래일 일봉 — 84,100원 상한가와 64,700원 지지

  python3 tools/make_20261217_after_charts.py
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
SRC = "/workspace/tmp/mk1217af"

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


def load_day(code, override=None):
    rows = json.load(open(os.path.join(SRC, "day_%s.json" % code)))
    out = []
    for r in rows:
        d = datetime.strptime(r["localDate"], "%Y%m%d")
        out.append({"t": d, "o": float(r["openPrice"]), "h": float(r["highPrice"]),
                    "l": float(r["lowPrice"]), "c": float(r["closePrice"])})
    if override:
        out[-1].update(override)
    return out


def plot_slice(s, start=datetime(2026, 9, 1)):
    """표시 구간은 2026-09-01부터. 이동평균은 전체 데이터로 계산한 값을 잘라 쓴다."""
    idx = next(i for i, r in enumerate(s) if r["t"] >= start)
    return idx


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
    rows = [("개인", -3784, "코스피"), ("외국인", -4806, "코스피"), ("기관", 8375, "코스피"),
            ("프로그램", 2389, "코스피"), ("개인", -1314, "코스닥"), ("외국인", 313, "코스닥"),
            ("기관", 891, "코스닥")]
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
    ax.set_xlim(-6.5, 11.0)
    ax.set_xticks([-5, -2.5, 0, 2.5, 5, 7.5, 10])
    ax.set_xticklabels(["−5,000", "−2,500", "0", "+2,500", "+5,000", "+7,500", "+10,000"], fontsize=8.2)
    ax.set_xlabel("순매수 금액 (억원)", fontsize=9.2, color=GREY)
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.set_title("① 수급 — 기관이 코스피에서 8,375억 순매수, 외국인은 10거래일째 4,806억 매도",
                 fontsize=10.9, color=NAVY, fontweight="bold", loc="left", pad=10)

    # (2) 업종 상·하위
    ax = fig.add_subplot(gs[0, 1])
    up6 = [("소프트웨어", 13.46, 51, 17), ("전자제품", 7.65, 9, 7), ("손해보험", 7.30, 10, 2),
           ("생명보험", 6.35, 3, 0), ("건강관리기술", 5.51, 13, 0), ("통신장비", 3.58, 29, 18)]
    down6 = [("방송·엔터테인먼트", -2.24, 18, 29), ("우주항공·국방", -2.10, 11, 24),
             ("판매업체", -1.71, 3, 4), ("게임엔터테인먼트", -1.66, 9, 20),
             ("건강관리장비·용품", -1.57, 33, 51), ("항공사", -1.37, 2, 6)]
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
        ax.text(v + (0.45 if v > 0 else -0.45), yi,
                ("+%.2f" % v if v > 0 else "−%.2f" % abs(v)) + "%",
                fontsize=8.8, va="center", ha="left" if v > 0 else "right",
                color=UP if v > 0 else DOWN, fontweight="bold")
    ax.set_xlim(-6.0, 18.6)
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.set_title("② 업종 79개 중 59개 상승 — 소프트웨어 +13.46%, 보험 +6~7%대",
                 fontsize=10.9, color=NAVY, fontweight="bold", loc="left", pad=10)

    # (3) 거래대금 구성 — 비중(%) 가로 막대
    ax = fig.add_subplot(gs[1, 0])
    total = 19.7738   # 조원
    parts = [("삼성전자", 2.9699, NAVY),
             ("SK하이닉스", 2.8828, "#2b5b84"),
             ("정보보안 대표 8종", 1.8839, "#d9741a"),
             ("삼성전기·SK스퀘어", 0.7713, "#6c8ea4"),
             ("반도체 장비·부품 8종", 0.5117, "#e3a45c"),
             ("보험 7종", 0.2843, "#3f8f6b"),
             ("나머지 전체", total - (2.9699 + 2.8828 + 0.7713 + 1.8839 + 0.5117 + 0.2843), "#c9cfd6")]
    ys = list(range(len(parts)))[::-1]
    shares = [v / total * 100 for _, v, _ in parts]
    ax.barh(ys, shares, color=[p[2] for p in parts], height=0.60, zorder=3)
    ax.set_yticks(ys)
    ax.set_yticklabels([p[0] for p in parts], fontsize=9.2, color=INK)
    ax.set_xlim(0, 68)
    for yi, (name, v, _), sh in zip(ys, parts, shares):
        ax.text(sh + 1.0, yi, "%.2f조원 (%.1f%%)" % (v, sh), fontsize=8.6, va="center", ha="left",
                color=INK if sh > 3 else GREY)
    ax.set_xlabel("코스피+코스닥 거래대금 19조 7,738억원 대비 비중 (%)", fontsize=9.0, color=GREY)
    ax.grid(axis="x", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.set_title("③ 거래대금 19조 7,738억 — 삼성전자·SK하이닉스가 29.6%, 정보보안 8종이 9.5%",
                 fontsize=10.7, color=NAVY, fontweight="bold", loc="left", pad=10)

    # (4) 시장 폭
    ax = fig.add_subplot(gs[1, 1])
    mk = [("코스피", 575, 45, 287, 1), ("코스닥", 867, 101, 778, 5)]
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
    ax.set_title("④ 시장 폭 — 코스피 상승 63.4%, 코스닥 49.7%…상한가 6종",
                 fontsize=10.9, color=NAVY, fontweight="bold", loc="left", pad=10)

    fig.text(0.012, 0.055,
             "자료: 한국거래소 마감 집계(수급·시장 폭은 16시 무렵 집계), 네이버금융 정규장 시세. 수급은 코스피·코스닥 각각의 순매수 금액이며 프로그램은 코스피 값입니다.\n"
             "업종 등락은 네이버금융 79개 업종 분류, 괄호는 상승·하락 종목 수입니다. 거래대금 19조 7,738억원 = 코스피 12조 7,760억원 + 코스닥 6조 9,978억원.\n"
             "테마 거래대금은 대표 종목 합계이고(중복 없음), 시간외 소량 거래가 포함돼 정규장 집계와 1% 안팎 차이가 날 수 있습니다.",
             fontsize=8.4, color=GREY, linespacing=1.55)
    path = os.path.join(OUT_DIR, "2026-12-17-after-market.png")
    save(fig, "2026-12-17-after-market.png")


# ── 그림 2. 윈스테크넷 일봉 ──────────────────────────────────────────────
def chart_wins():
    full = load_day("136540", override={"o": 18610, "h": 24300, "l": 18500, "c": 23700})
    k = plot_slice(full)
    s = full[k:]
    fig, ax = plt.subplots(figsize=(13.2, 6.4))
    fig.patch.set_facecolor("white")

    ax.plot([r["t"] for r in s], [r["c"] for r in s], color=NAVY, lw=1.9, zorder=4, label="종가")
    for n, col in ((5, "#d9a441"), (20, "#6c8ea4"), (60, "#b07aa1"), (120, "#8a6a3b")):
        m = [ma(full, n, i) for i in range(k, len(full))]
        ax.plot([r["t"] for r in s], m, color=col, lw=1.2, zorder=3, label="%d일선" % n)

    x_right = s[-1]["t"] + timedelta(days=12)
    ax.axhline(24300, color=RES, ls=(0, (5, 3)), lw=1.25, zorder=2)
    ax.text(x_right, 24650, "저항 24,300원\n(12/17 고가 = 상한가 자리)", fontsize=9.0, color=RES,
            va="bottom", ha="left", linespacing=1.35)
    ax.axhspan(18500, 18610, color="#e3f0e6", alpha=0.75, zorder=1)
    ax.axhline(18500, color=SUP, ls=(0, (5, 3)), lw=1.2, zorder=2)
    ax.text(x_right, 18100, "지지 18,500~18,610원\n(12/17 저가·시가)", fontsize=9.0, color=SUP,
            va="top", ha="left", linespacing=1.35)
    ax.axhline(15688, color="#6c8ea4", ls=(0, (5, 3)), lw=1.2, zorder=2)
    ax.text(x_right, 15200, "지지 15,688원\n(20일선)", fontsize=9.0, color="#4e6b80",
            va="top", ha="left", linespacing=1.35)

    i_last = len(s) - 1
    ax.scatter([s[i_last]["t"]], [s[i_last]["c"]], s=70, color=UP, zorder=8)
    ax.annotate("12/17\n23,700원\n(+26.60%)", xy=(s[i_last]["t"], s[i_last]["c"]), xytext=(-8, 22),
                textcoords="offset points", fontsize=9.6, color=UP, fontweight="bold",
                ha="right", va="bottom", linespacing=1.35)

    ax.set_ylim(9500, 27200)
    ax.set_xlim(s[0]["t"] - timedelta(days=2), s[-1]["t"] + timedelta(days=32))
    ax.set_ylabel("주가 (원)", fontsize=10.5, labelpad=8)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax.grid(axis="y", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.legend(loc="upper left", fontsize=8.6, frameon=False, ncol=5, columnspacing=1.1, handlelength=1.5)
    ax.set_title("윈스테크넷 — 14:24 상한가 24,300원에 닿았다가 23,700원, 20일선(15,688원)과는 51% 거리",
                 fontsize=12.2, color=NAVY, fontweight="bold", pad=14, loc="left")
    fig.text(0.012, -0.02,
             "자료: 네이버금융 일별 시세(2026-09-01~12-17 표시, 이동평균은 앞 구간 포함). 12월 17일 봉은 정규장 시가 18,610원·고가 24,300원·저가 18,500원·종가 23,700원으로 덮어썼습니다\n"
             "(일별 API의 당일 값은 시간외 단일가 23,650원). 5일선 19,980원·20일선 15,688원·60일선 12,731원·120일선 11,620원은 12/17 종가 기준입니다. "
             "12/17 거래대금 1,595억원, 시가총액 2,910억원, PER 16.07배·PBR 1.35배.",
             fontsize=8.5, color=GREY)
    save(fig, "2026-12-17-after-136540.png")


# ── 그림 3. 안랩 일봉 ────────────────────────────────────────────────────
def chart_ahnlab():
    full = load_day("053800", override={"o": 250500, "h": 309500, "l": 241500, "c": 308000})
    k = plot_slice(full)
    s = full[k:]
    fig, ax = plt.subplots(figsize=(13.2, 6.4))
    fig.patch.set_facecolor("white")

    ax.plot([r["t"] for r in s], [r["c"] for r in s], color=NAVY, lw=1.9, zorder=4, label="종가")
    for n, col in ((5, "#d9a441"), (20, "#6c8ea4"), (60, "#b07aa1"), (120, "#8a6a3b")):
        m = [ma(full, n, i) for i in range(k, len(full))]
        ax.plot([r["t"] for r in s], m, color=col, lw=1.2, zorder=3, label="%d일선" % n)

    x_right = s[-1]["t"] + timedelta(days=12)
    ax.axhline(309500, color=RES, ls=(0, (5, 3)), lw=1.25, zorder=2)
    ax.text(x_right, 312000, "저항 309,500원\n(12/17 장중 고가)", fontsize=9.0, color=RES,
            va="bottom", ha="left", linespacing=1.35)
    ax.axhspan(241500, 245000, color="#e3f0e6", alpha=0.75, zorder=1)
    ax.axhline(245000, color=SUP, ls=(0, (5, 3)), lw=1.2, zorder=2)
    ax.text(x_right, 236000, "지지 241,500~245,000원\n(12/17 저가·12/16 종가)", fontsize=9.0, color=SUP,
            va="top", ha="left", linespacing=1.35)
    ax.axhline(191020, color="#6c8ea4", ls=(0, (5, 3)), lw=1.2, zorder=2)
    ax.text(x_right, 187000, "지지 191,020원\n(20일선)", fontsize=9.0, color="#4e6b80",
            va="top", ha="left", linespacing=1.35)

    i_last = len(s) - 1
    ax.scatter([s[i_last]["t"]], [s[i_last]["c"]], s=70, color=UP, zorder=8)
    ax.annotate("12/17\n308,000원\n(+25.71%)", xy=(s[i_last]["t"], s[i_last]["c"]), xytext=(-8, 28),
                textcoords="offset points", fontsize=9.8, color=UP, fontweight="bold",
                ha="right", va="bottom", linespacing=1.35)

    ax.set_ylim(60000, 342000)
    ax.set_xlim(s[0]["t"] - timedelta(days=2), s[-1]["t"] + timedelta(days=32))
    ax.set_ylabel("주가 (원)", fontsize=10.5, labelpad=8)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax.grid(axis="y", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.legend(loc="upper left", fontsize=8.6, frameon=False, ncol=5, columnspacing=1.1, handlelength=1.5)
    ax.set_title("안랩 — 308,000원(+25.71%), 7월 말 50,800원에서 약 6배…20일선은 191,020원",
                 fontsize=12.2, color=NAVY, fontweight="bold", pad=14, loc="left")
    fig.text(0.012, -0.02,
             "자료: 네이버금융 일별 시세(2026-09-01~12-17 표시, 이동평균은 앞 구간 포함). 12월 17일 봉은 정규장 시가 250,500원·고가 309,500원·저가 241,500원·종가 308,000원으로 덮어썼습니다\n"
             "(일별 API의 당일 값은 시간외 단일가 313,000원). 5일선 261,900원·20일선 191,020원·60일선 125,732원·120일선 91,172원은 12/17 종가 기준입니다.\n"
             "12/17 거래대금 3,816억원, 시가총액 3조 4,269억원, PER 77.93배·PBR 7.37배. 12/16 투자경고종목에서 해제돼 12/17 하루 투자주의종목입니다. 7월 말 저가 50,800원은 이 축 아래입니다.",
             fontsize=8.5, color=GREY)
    save(fig, "2026-12-17-after-053800.png")


# ── 그림 4. 엔키화이트햇 상장 5거래일 일봉 ────────────────────────────────
def chart_enki():
    # 정규장 기준 일봉 OHLC (12/11~12/16은 보도·앞선 리포트에서 확인, 12/17은 1분봉)
    rows = [
        (datetime(2026, 12, 11), 40150, 56000, 38000, 56000, "상장 첫날\n종가 56,000원"),
        (datetime(2026, 12, 14), 55500, 72800, 54400, 72800, "상한가\n72,800원"),
        (datetime(2026, 12, 15), 84400, 89000, 72000, 73800, "장중 89,000원\n→ 종가 73,800원"),
        (datetime(2026, 12, 16), 75300, 87700, 62800, 64700, "종가 64,700원\n(−12.33%)"),
        (datetime(2026, 12, 17), 66000, 84100, 64800, 79800, "종가 79,800원\n(+23.34%)"),
    ]
    fig, ax = plt.subplots(figsize=(12.8, 6.6))
    fig.patch.set_facecolor("white")
    for i, (t, o, h, l, c, _) in enumerate(rows):
        col = UP if c >= o else DOWN
        ax.plot([i, i], [l, h], color=col, lw=1.6, zorder=3)
        bottom, height = min(o, c), max(abs(c - o), (h - l) * 0.012)
        ax.bar(i, height, bottom=bottom, width=0.36, color=col if c != o else "white",
               edgecolor=col, lw=1.2, zorder=4)

    closes = [r[4] for r in rows]
    ma5 = sum(closes) / 5.0
    xs = list(range(len(rows)))
    ax.plot(xs, [ma5] * len(xs), color="#d9a441", lw=1.3, zorder=3, label="5일선 %.0f원" % ma5)

    ax.axhline(84100, color=RES, ls=(0, (5, 3)), lw=1.25, zorder=2)
    ax.text(-0.35, 84700, "저항 84,100원 (상한가)", fontsize=9.0, color=RES,
            va="bottom", ha="left")
    ax.axhline(89000, color=RES, ls=(0, (2, 3)), lw=1.0, zorder=2)
    ax.text(4.55, 89600, "12/15 고가 89,000원", fontsize=8.8, color=RES, va="bottom", ha="left")
    ax.axhspan(64700, 64800, color="#e3f0e6", alpha=0.8, zorder=1)
    ax.axhline(64700, color=SUP, ls=(0, (5, 3)), lw=1.2, zorder=2)
    ax.text(4.55, 63500, "지지 64,700~64,800원\n(12/16 종가·12/17 저가)", fontsize=9.0, color=SUP,
            va="top", ha="left", linespacing=1.35)
    ax.axhline(56000, color="#7fb08f", ls=(0, (2, 3)), lw=1.0, zorder=2)
    ax.text(4.55, 54600, "12/11 종가 56,000원", fontsize=8.8, color="#4b7d5c", va="top", ha="left")

    for i, (t, o, h, l, c, note) in enumerate(rows):
        dy = 12 if i != 2 else 15
        va = "bottom" if i != 3 else "top"
        xoff = -26 if i == 3 else 0
        if i == 4:
            note = "12/17 종가\n79,800원 (+23.34%)"
            ax.annotate(note, xy=(i, h), xytext=(2, 14), textcoords="offset points", fontsize=8.4,
                        color=UP, ha="right", va="bottom", linespacing=1.3, fontweight="bold")
        else:
            ax.annotate(note, xy=(i, h if va == "bottom" else l), xytext=(xoff, dy if va == "bottom" else -dy),
                        textcoords="offset points", fontsize=8.4, color=UP if c >= o else DOWN,
                        ha="center", va=va, linespacing=1.3, fontweight="bold")

    ax.set_xticks(xs)
    ax.set_xticklabels(["12/11\n(상장일)", "12/14", "12/15", "12/16", "12/17"], fontsize=9.4)
    ax.set_xlim(-0.55, 6.9)
    ax.set_ylim(33000, 101000)
    ax.set_ylabel("주가 (원)", fontsize=10.5, labelpad=8)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax.grid(axis="y", color=GRID, lw=0.9)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.legend(loc="lower right", fontsize=8.8, frameon=False)
    ax.set_title("엔키화이트햇 — 상장 5거래일, 56,000원 → 79,800원…84,100원 상한가와 64,700원 사이",
                 fontsize=12.4, color=NAVY, fontweight="bold", pad=14, loc="left")
    fig.text(0.012, -0.02,
             "자료: 네이버금융 일별 시세와 앞선 장후 평가(12/11)·장중 시황(12/15·12/16)에서 확인한 정규장 OHLC. 일별 API의 종가는 시간외 단일가가 섞여 있어(12/16 66,200원, 12/17 81,200원)\n"
             "정규장 종가(56,000·72,800·73,800·64,700·79,800원)로 바꿔 그렸습니다. 12/11~12/16 저·고가 일부는 장중 보도 기준입니다. "
             "5일선 69,420원은 정규장 종가 5개 평균. 12/17 거래대금 9,917억원, 시가총액 8,457억원, PBR 49.48배·EPS −365원.\n"
             "공모가 16,500원은 이 축(33,000~101,000원) 아래에 있어 그리지 않았습니다.",
             fontsize=8.5, color=GREY)
    save(fig, "2026-12-17-after-0091L0.png")


if __name__ == "__main__":
    setup_font()
    chart_market()
    chart_wins()
    chart_ahnlab()
    chart_enki()
