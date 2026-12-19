#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — 2026-12-20 일요일 주간 결산 리포트 차트 생성기

캐시 data/us-20261220.json(야후 일봉), data/kr-20261220.json(네이버 일별)를 읽어
  ① 주간 지수·업종·유가/달러 요약
  ② 순환매(종목별 주간 등락 + 그룹 경로)
  ③ 닷새 경로(미국 정규화 + 국내 일별)
  ④ 다음 주(12/21~25) 일정 보드
네 장을 assets/charts/ 에 저장한다.

  python3 tools/make_20261220_charts.py
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
US_PATH = os.path.join(DATA_DIR, "us-20261220.json")
KR_PATH = os.path.join(DATA_DIR, "kr-20261220.json")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import FancyBboxPatch

FONT = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"
OUT = os.path.join(ROOT, "assets", "charts")
INK = "#16202c"; NAVY = "#0e2a47"; GRID = "#e6e2d9"; UP = "#c02b26"; DOWN = "#1a5fa8"
GRAY = "#9aa3ad"; MUTED = "#5c6673"
os.makedirs(OUT, exist_ok=True)

fm.fontManager.addfont(FONT)
plt.rcParams["font.family"] = fm.FontProperties(fname=FONT).get_name()
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 10

us = json.load(open(US_PATH))
kr = json.load(open(KR_PATH))

BASE_D = "2026-12-11"; LAST_D = "2026-12-18"
DAYS = ["2026-12-11", "2026-12-14", "2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18"]


def closes(key):
    return {r["date"]: r["close"] for r in us[key]["rows"]}


def last_on(key, day, default=None):
    c = closes(key)
    cand = [d for d in c if d <= day]
    return c[max(cand)] if cand else default


def wk(key, base=BASE_D, last=LAST_D):
    a = last_on(key, base); b = last_on(key, last)
    return (b / a - 1) * 100, a, b


def kr_closes(key):
    return {r["date"]: r["close"] for r in kr[key]}


def bar_panel(ax, items, title, xlabel="", width=0.6, fs=10.4, unit="%", pad_l=0.30, pad_r=0.32):
    names = [it[0] for it in items][::-1]
    vals = [it[1] for it in items][::-1]
    labs = [it[2] if len(it) > 2 else ("%+.2f%%" % it[1] if unit == "%" else "%+dbp" % it[1]) for it in items][::-1]
    ys = list(range(len(names)))
    ax.barh(ys, vals, color=[UP if v >= 0 else DOWN for v in vals], height=width, alpha=0.92, zorder=3)
    lo, hi = min(vals + [0]), max(vals + [0])
    span = hi - lo
    for y, v, lab in zip(ys, vals, labs):
        off = span * 0.018 + 0.12
        ax.annotate(lab,
                    xy=(v, y), xytext=(off if v >= 0 else -off, 0), textcoords="offset points",
                    va="center", ha="left" if v >= 0 else "right",
                    fontsize=fs, color=UP if v >= 0 else DOWN, fontweight="bold")
    ax.set_yticks(ys); ax.set_yticklabels(names, fontsize=fs + 0.4, color=INK)
    ax.axvline(0, color="#8b9099", lw=1.0, zorder=4)
    ax.set_xlim(lo - span * pad_l, hi + span * pad_r)
    ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
    ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#c9c4b9")
    ax.tick_params(axis="x", colors=MUTED, labelsize=8.6)
    ax.tick_params(axis="y", length=0)
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=8.8, color=MUTED, labelpad=6)
    ax.set_title(title, fontsize=12.2, color=NAVY, pad=10, loc="left", fontweight="bold")


# ---------------------------------------------------------------------------
# 그림 1 — 주간 지수·업종·유가/달러
# ---------------------------------------------------------------------------
def fig1():
    idx = [
        ("다우존스", wk("다우")[0]),
        ("S&P 500", wk("S&P500")[0]),
        ("나스닥 종합", wk("나스닥")[0]),
        ("나스닥100", wk("나스닥100")[0]),
        ("필라델피아 반도체", wk("SOX")[0]),
        ("러셀 2000", wk("러셀2000")[0]),
        ("코스피", 1.70),
        ("코스닥", 5.52),
    ]
    sectors = [
        ("기술(XLK)", wk("XLK")[0]),
        ("유틸리티(XLU)", wk("XLU")[0]),
        ("커뮤니케이션(XLC)", wk("XLC")[0]),
        ("에너지(XLE)", wk("XLE")[0]),
        ("경기소비재(XLY)", wk("XLY")[0]),
        ("부동산(XLRE)", wk("XLRE")[0]),
        ("산업재(XLI)", wk("XLI")[0]),
        ("금융(XLF)", wk("XLF")[0]),
        ("필수소비재(XLP)", wk("XLP")[0]),
        ("헬스케어(XLV)", wk("XLV")[0]),
        ("소재(XLB)", wk("XLB")[0]),
    ]
    sectors.sort(key=lambda x: x[1])
    rates = [
        ("WTI 유가", wk("WTI")[0]),
        ("브렌트유", wk("브렌트")[0]),
        ("달러인덱스", wk("달러인덱스")[0]),
        ("금(온스)", wk("금")[0]),
    ]

    fig = plt.figure(figsize=(13.6, 7.4), dpi=130)
    gs = fig.add_gridspec(1, 3, width_ratios=[1.0, 1.12, 0.80], wspace=0.64,
                          left=0.095, right=0.975, top=0.845, bottom=0.195)
    fig.text(0.095, 0.945, "지난주(12월 14~18일) 한 장 요약 — 지수·업종·유가와 달러", fontsize=15.4,
             color=NAVY, fontweight="bold", ha="left")
    fig.text(0.095, 0.905, "12월 11일 종가 → 12월 18일 종가. 국내도 같은 구간. 막대는 주간 등락률.",
             fontsize=9.6, color=MUTED, ha="left")
    ax1 = fig.add_subplot(gs[0]); ax2 = fig.add_subplot(gs[1]); ax3 = fig.add_subplot(gs[2])
    bar_panel(ax1, idx, "지수 — 반도체 +11.20%, 코스닥 +5.52%", "주간 등락률(%)")
    bar_panel(ax2, sectors, "S&P500 업종 ETF — 11개 중 9개 상승", "주간 등락률(%)")
    bar_panel(ax3, rates, "유가·달러·금", "", pad_l=0.50, pad_r=0.38)
    fig.text(0.735, 0.012,
             "VIX 23.25 → 17.39 (−25.20%)\n"
             "미 10년물 4.88% → 4.98% (+10bp)\n"
             "S&P500 최고(10/6 7,823.67) 대비 −6.7%\n"
             "원/달러 1,327.7 → 1,338.1원 (+10.4원)",
             fontsize=8.6, color=MUTED, ha="left", va="bottom", linespacing=1.45)
    fig.savefig(os.path.join(OUT, "2026-12-20-week-indices.png"), facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------------------
# 그림 2 — 순환매: 네 갈래 주간 등락 + 그룹 경로
# ---------------------------------------------------------------------------
GROUPS = {
    "반도체": ["AVGO", "MU", "AMD", "NVDA", "TSM"],
    "AI 인프라·전력": ["CRWV", "NBIS", "CEG", "GEV", "VRT"],
    "소프트웨어·보안": ["ORCL", "CRWD", "PANW", "FTNT", "DDOG"],
    "항공": ["UAL", "DAL", "ALK", "AAL"],
}
LABEL = {"AVGO": "브로드컴", "MU": "마이크론", "AMD": "AMD", "NVDA": "엔비디아", "TSM": "TSMC",
         "CRWV": "코어위브", "NBIS": "네비우스", "CEG": "컨스텔레이션", "GEV": "GE버노바", "VRT": "버티브",
         "ORCL": "오라클", "CRWD": "크라우드스트라이크", "PANW": "팔로알토", "FTNT": "포티넷", "DDOG": "데이터독",
         "UAL": "유나이티드항공", "DAL": "델타항공", "ALK": "알래스카항공", "AAL": "아메리칸항공"}
GCOLOR = {"반도체": "#5b3a86", "AI 인프라·전력": "#b5761a", "소프트웨어·보안": "#1f7a6b", "항공": "#4a6b3a"}


def fig2():
    fig = plt.figure(figsize=(13.4, 7.4), dpi=130)
    gs = fig.add_gridspec(1, 2, width_ratios=[1.15, 1.0], wspace=0.34,
                          left=0.095, right=0.975, top=0.835, bottom=0.105)
    fig.text(0.075, 0.945, "같은 한 주, 네 갈래로 갈라진 돈 — 종목별 주간 등락과 그룹 경로", fontsize=15.2,
             color=NAVY, fontweight="bold", ha="left")
    fig.text(0.075, 0.897, "왼쪽은 12월 11일 → 12월 18일 주간 등락률(야후 파이낸스 일봉). 오른쪽은 12월 11일 종가를 100으로 둔 그룹 동일가중 지수.",
             fontsize=9.5, color=MUTED, ha="left")

    ax = fig.add_subplot(gs[0])
    items = []
    for g, tickers in GROUPS.items():
        for t in tickers:
            items.append((g, LABEL[t], wk(t)[0]))
    items.sort(key=lambda x: x[2])
    ys = list(range(len(items)))
    ax.barh(ys, [v for _, _, v in items], color=[GCOLOR[g] for g, _, _ in items],
            height=0.62, alpha=0.9, zorder=3)
    for y, (g, n, v) in zip(ys, items):
        ax.annotate("%+.2f%%" % v, xy=(v, y), xytext=(5 if v >= 0 else -5, 0),
                    textcoords="offset points", va="center", ha="left" if v >= 0 else "right",
                    fontsize=9.4, color=GCOLOR[g], fontweight="bold")
    ax.set_yticks(ys); ax.set_yticklabels([n for _, n, _ in items], fontsize=9.4, color=INK)
    ax.axvline(0, color="#8b9099", lw=1.0, zorder=4)
    ax.set_xlim(min(v for *_, v in items) - 5.5, max(v for *_, v in items) + 6.0)
    ax.grid(axis="x", color=GRID, lw=0.8, zorder=0); ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#c9c4b9")
    ax.tick_params(axis="x", colors=MUTED, labelsize=8.6)
    ax.tick_params(axis="y", length=0)
    ax.set_xlabel("주간 등락률(%)", fontsize=9, color=MUTED, labelpad=6)
    handles = [plt.Rectangle((0, 0), 1, 1, color=GCOLOR[g]) for g in GROUPS]
    ax.legend(handles, list(GROUPS), loc="lower right", frameon=False, fontsize=9.6, ncol=2)

    ax2 = fig.add_subplot(gs[1])
    x = list(range(len(DAYS)))
    for g, tickers in GROUPS.items():
        vals = []
        for d in DAYS:
            rel = [last_on(t, d) / last_on(t, BASE_D) * 100 for t in tickers]
            vals.append(sum(rel) / len(rel))
        ax2.plot(x, vals, color=GCOLOR[g], lw=2.4, marker="o", ms=5, label=g, zorder=3)
        ax2.annotate("%.1f" % vals[-1], xy=(x[-1], vals[-1]), xytext=(7, 0), textcoords="offset points",
                     va="center", fontsize=10, color=GCOLOR[g], fontweight="bold")
    ax2.axhline(100, color="#b9b4a8", lw=1.0, ls=(0, (4, 3)), zorder=1)
    ax2.set_xticks(x)
    ax2.set_xticklabels(["12/11\n(기준)", "12/14\n월", "12/15\n화", "12/16\n수", "12/17\n목", "12/18\n금"],
                        fontsize=9.2, color=MUTED)
    ax2.set_xlim(-0.25, len(DAYS) - 0.55)
    ax2.grid(axis="y", color=GRID, lw=0.8, zorder=0); ax2.set_axisbelow(True)
    for s in ("top", "right"):
        ax2.spines[s].set_visible(False)
    ax2.spines["left"].set_color("#c9c4b9"); ax2.spines["bottom"].set_color("#c9c4b9")
    ax2.tick_params(colors=MUTED, labelsize=8.8)
    ax2.set_ylabel("12월 11일 = 100", fontsize=9, color=MUTED)
    ax2.set_title("그룹 동일가중 지수 — 12/11 = 100", fontsize=12.2, color=NAVY, loc="left", fontweight="bold", pad=10)
    ax2.legend(loc="upper left", frameon=False, fontsize=9.2, ncol=2)
    fig.savefig(os.path.join(OUT, "2026-12-20-week-rotation.png"), facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------------------
# 그림 3 — 닷새 경로: 미국과 국내
# ---------------------------------------------------------------------------
def fig3():
    fig = plt.figure(figsize=(13.2, 6.6), dpi=130)
    gs = fig.add_gridspec(1, 2, width_ratios=[1.18, 1.0], wspace=0.24,
                          left=0.065, right=0.975, top=0.83, bottom=0.14)
    fig.text(0.065, 0.945, "이틀 내리고 사흘 올랐다 — 하루하루의 경로", fontsize=15.2,
             color=NAVY, fontweight="bold", ha="left")
    fig.text(0.065, 0.895, "12월 11일 종가를 100으로 둔 정규화. 미국은 현지 거래일, 국내는 같은 날짜 기준. 음영: 12/16 애플·마이크론 계약(SOX +5.99%) · 12/17 앤트로픽 조달 보도(SOX +8.65%)",
             fontsize=9.0, color=MUTED, ha="left")

    x = list(range(len(DAYS)))
    ax = fig.add_subplot(gs[0])
    series = [("다우", "다우", "#3d6b8f"), ("S&P500", "S&P 500", "#1a5fa8"),
              ("나스닥", "나스닥", "#6b3fa0"), ("SOX", "필라델피아 반도체", "#c02b26")]
    for key, label, color in series:
        vals = [last_on(key, d) / last_on(key, BASE_D) * 100 for d in DAYS]
        ax.plot(x, vals, color=color, lw=2.3, marker="o", ms=4.6, label=label, zorder=3)
        ax.annotate("%.1f" % vals[-1], xy=(x[-1], vals[-1]), xytext=(6, 0), textcoords="offset points",
                    va="center", fontsize=9.4, color=color, fontweight="bold")
    ax.axhline(100, color="#b9b4a8", lw=1.0, ls=(0, (4, 3)), zorder=1)
    ax.axvspan(2.55, 3.45, color="#f3ede1", zorder=0)
    ax.axvspan(3.55, 4.45, color="#e8f1e4", zorder=0)
    allv = [last_on(k, d) / last_on(k, BASE_D) * 100 for k, _, _ in series for d in DAYS]
    ax.set_ylim(min(allv) - 1.6, 113.0)
    ax.set_xticks(x)
    ax.set_xticklabels(["12/11\n기준", "12/14\n월", "12/15\n화", "12/16\n수", "12/17\n목", "12/18\n금"],
                       fontsize=9.2, color=MUTED)
    ax.set_xlim(-0.25, len(DAYS) - 0.55)
    ax.grid(axis="y", color=GRID, lw=0.8, zorder=0); ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color("#c9c4b9"); ax.spines["bottom"].set_color("#c9c4b9")
    ax.tick_params(colors=MUTED, labelsize=8.8)
    ax.set_ylabel("12월 11일 = 100", fontsize=9, color=MUTED)
    ax.set_title("미국 — 15일 저점 뒤 사흘 반등", fontsize=12.2, color=NAVY, loc="left", fontweight="bold", pad=10)
    ax.legend(loc="lower left", frameon=False, fontsize=9.2, ncol=2)

    ax2 = fig.add_subplot(gs[1])
    kdays = ["20261214", "20261215", "20261216", "20261217", "20261218"]
    kospi = kr_closes("KOSPI"); kosdaq = kr_closes("KOSDAQ")

    def chg(series, d, prev):
        return (series[d] / series[prev] - 1) * 100

    kp = []; kq = []
    prev = "20261211"
    for d in kdays:
        kp.append(chg(kospi, d, prev)); kq.append(chg(kosdaq, d, prev)); prev = d
    xs = [i for i in range(len(kdays))]
    ax2.bar([i - 0.19 for i in xs], kp, width=0.36, color=UP, alpha=0.9, label="코스피", zorder=3)
    ax2.bar([i + 0.19 for i in xs], kq, width=0.36, color="#e08a2e", alpha=0.9, label="코스닥", zorder=3)
    for i, v in zip(xs, kp):
        ax2.annotate("%+.2f%%" % v, xy=(i - 0.19, v), xytext=(0, 4 if v >= 0 else -12),
                     textcoords="offset points", ha="center", fontsize=8.8, color=UP, fontweight="bold")
    for i, v in zip(xs, kq):
        ax2.annotate("%+.2f%%" % v, xy=(i + 0.19, v), xytext=(0, 4 if v >= 0 else -12),
                     textcoords="offset points", ha="center", fontsize=8.8, color="#b06a18", fontweight="bold")
    ax2.axhline(0, color="#8b9099", lw=1.0, zorder=4)
    ax2.set_xticks(xs)
    ax2.set_xticklabels(["12/14\n월", "12/15\n화", "12/16\n수", "12/17\n목", "12/18\n금"], fontsize=9.2, color=MUTED)
    ax2.set_ylim(min(kp + kq) - 1.9, max(kp + kq) + 2.4)
    ax2.grid(axis="y", color=GRID, lw=0.8, zorder=0); ax2.set_axisbelow(True)
    for s in ("top", "right"):
        ax2.spines[s].set_visible(False)
    ax2.spines["left"].set_color("#c9c4b9"); ax2.spines["bottom"].set_color("#c9c4b9")
    ax2.tick_params(colors=MUTED, labelsize=8.8)
    ax2.set_title("국내 — 코스피 +1.70%, 코스닥 +5.52%", fontsize=12.2, color=NAVY, loc="left", fontweight="bold", pad=10)
    ax2.legend(loc="upper right", frameon=False, fontsize=9.4)
    ax2.text(0.02, -0.155, "주간: 코스피 5,064.32 → 5,150.48 (+1.70%) · 코스닥 707.88 → 746.92 (+5.52%)",
             transform=ax2.transAxes, fontsize=8.8, color=MUTED)
    fig.savefig(os.path.join(OUT, "2026-12-20-week-path.png"), facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------------------
# 그림 4 — 다음 주 일정 보드
# ---------------------------------------------------------------------------
def fig4():
    cols = [
        ("12/21 월", "한국 12월 1~20일 수출 · 리밸런싱", [
            ("한국 12월 1~20일 수출", "오전 · 1~10일 377억 달러(+83.4%)"),
            ("중국 LPR 결정", "1년·5년 금리 동결 여부"),
            ("나스닥100·S&P500 변경 적용", "앤트로픽 등 편입 · 미국 개장 전"),
            ("美 11월 시카고 연은 지수", "22:30 · 국내는 한미 회담 후 첫 장"),
        ]),
        ("12/22 화", "美 12월 소비자신뢰지수 · 韓 PPI", [
            ("한국 11월 생산자물가지수", "06:00 · 한국은행"),
            ("유로존 12월 소비자신뢰지수", "19:00 · 유럽위원회"),
            ("美 12월 소비자신뢰지수·리치먼드", "23일 00:00 · 11월 103.3"),
            ("페이첵스·KB홈 실적", "장전 · 장후 (미국)"),
        ]),
        ("12/23 수", "美 11월 PCE · GDP 확정치", [
            ("한은 금융안정보고서", "11:00 · 금리 결정 아님"),
            ("美 11월 PCE·근원 PCE", "22:30 · 예상 +3.7%·+3.3%"),
            ("美 3분기 GDP 확정치·내구재", "22:30 · 잠정 +4.3%"),
            ("美 11월 신규주택판매", "24일 00:00"),
        ]),
        ("12/24 목", "한은 소비심리 · 우에다 연설 · 조기 폐장", [
            ("한국 12월 소비자심리지수", "06:00 · 한국은행"),
            ("우에다 BOJ 총재 연설", "13:00 무렵 · 경단련"),
            ("美 주간 신규 실업수당", "22:30 · 전주 18.1만 건"),
            ("미국 증시 조기 폐장", "25일 새벽 03:00 (현지 13:00)"),
        ]),
        ("12/25 금", "성탄절 — 한국·미국 휴장", [
            ("성탄절 휴장", "한국·미국·유럽·홍콩 증시"),
            ("일본 12월 도쿄 CPI", "08:30 · 근원 예상 +3.2%"),
            ("다음 거래일", "한국 12/28(월) · 미국 12/28 밤"),
            ("연말 한국 증시", "12/28 배당 마지막 매수 · 12/29 배당락"),
        ]),
    ]
    fig = plt.figure(figsize=(14.4, 7.0), dpi=130)
    fig.text(0.035, 0.945, "다음 주(12월 21~25일) 일정 — PCE와 성탄절이 끼어든 나흘", fontsize=15.4,
             color=NAVY, fontweight="bold", ha="left")
    fig.text(0.035, 0.898, "모두 한국 시간. 출처: 관세청·한국은행·미 BEA·연준·NYSE·일본은행 일정, 연합인포맥스·NH투자증권 주간 전망.",
             fontsize=9.2, color=MUTED, ha="left")
    ax = fig.add_axes([0.035, 0.045, 0.93, 0.80]); ax.set_xlim(0, 5); ax.set_ylim(0, 10); ax.axis("off")
    for i, (day, sub, items) in enumerate(cols):
        x0 = i
        ax.add_patch(FancyBboxPatch((x0 + 0.035, 8.55), 0.93, 1.05, boxstyle="round,pad=0.012,rounding_size=0.04",
                                    facecolor=NAVY, edgecolor="none"))
        ax.text(x0 + 0.5, 9.33, day, ha="center", va="center", fontsize=13.2, color="white", fontweight="bold")
        ax.text(x0 + 0.5, 8.83, sub, ha="center", va="center", fontsize=8.5, color="#d8e2ec")
        for j, (title, note) in enumerate(items):
            y = 7.55 - j * 1.72
            ax.add_patch(FancyBboxPatch((x0 + 0.035, y - 0.72), 0.93, 1.42,
                                        boxstyle="round,pad=0.012,rounding_size=0.05",
                                        facecolor="#f7f4ec", edgecolor="#e3ddd0"))
            ax.text(x0 + 0.10, y + 0.36, title, fontsize=8.9, color=INK, fontweight="bold", va="center")
            ax.text(x0 + 0.10, y - 0.16, note, fontsize=8.0, color=MUTED, va="center")
    fig.savefig(os.path.join(OUT, "2026-12-20-week-calendar.png"), facecolor="white")
    plt.close(fig)


def draw_all():
    fig1(); fig2(); fig3(); fig4()
    print("charts done")


if __name__ == "__main__":
    draw_all()
