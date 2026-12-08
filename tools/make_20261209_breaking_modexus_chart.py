#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — 2026-12-09 삼성전자·모덱서스 인수 속보용 인포그래픽

왼쪽: 삼성전자 역대 주요 M&A 규모 비교(하만 80억달러 vs 모덱서스 144.6억달러)
오른쪽: 공시에 적힌 거래 구조(삼성전자 → SEA → Santana → Modexus 역삼각합병)

  python3 tools/make_20261209_breaking_modexus_chart.py
"""

import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import FancyBboxPatch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "charts", "2026-12-09-breaking-samsung-modexus.png")

FONT_CANDIDATES = [
    "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
]
for path in FONT_CANDIDATES:
    if os.path.exists(path):
        fm.fontManager.addfont(path)
        plt.rcParams["font.family"] = fm.FontProperties(fname=path).get_name()
        break
plt.rcParams["axes.unicode_minus"] = False

INK = "#16202c"
NAVY = "#0e2a47"
MUTED = "#6b7280"
GRID = "#e6e2d9"
RED = "#c02b26"
LIGHT_RED = "#e8a9a5"
BLUE = "#1a5fa8"
BOX = "#f4f1e9"

fig = plt.figure(figsize=(14.6, 8.6), dpi=150)
fig.patch.set_facecolor("white")

fig.text(0.012, 0.965, "삼성전자 역대 최대 M&A — 하만의 1.8배, 19조 199억원",
         fontsize=23, color=INK, weight="bold", va="top")
fig.text(0.012, 0.913,
         "2026년 12월 9일 07:56 공시 · 미국 데이터센터 냉각·공조 Modexus Solutions 지분 100% 현금 취득 · 주당 267.35달러 · 환율 1,315.20원",
         fontsize=11.5, color=MUTED, va="top")

# ---------------------------------------------------------------- 왼쪽: M&A 규모
ax = fig.add_axes([0.035, 0.19, 0.40, 0.60])
ax.set_facecolor("white")

deals = [
    ("하만 (2017)\n자동차 전장", 8.0, "80억 달러", LIGHT_RED),
    ("플랙트그룹 (2025)\n유럽 중앙공조", 1.6, "유로 15억", "#cfc9bb"),
    ("모덱서스 (2026)\n데이터센터 냉각", 14.46, "144.6억 달러 · 19조 199억원", RED),
]
ys = [2, 1, 0]
for (label, val, note, color), y in zip(deals, ys):
    ax.barh(y, val, height=0.52, color=color, edgecolor="none", zorder=3)
    ax.text(-0.35, y, label, ha="right", va="center", fontsize=12.5, color=INK, linespacing=1.5)
    ax.text(val + 0.22, y, note, ha="left", va="center", fontsize=12,
            color=RED if color == RED else "#4b5563",
            weight="bold" if color == RED else "normal")

ax.annotate("1.8배", xy=(12.2, 0.30), xytext=(9.0, 1.05),
            fontsize=15, color=RED, weight="bold", ha="center",
            arrowprops=dict(arrowstyle="-|>", color=RED, lw=1.6,
                            connectionstyle="arc3,rad=-0.25"))

ax.set_xlim(0, 18.6)
ax.set_ylim(-0.65, 2.6)
ax.set_yticks([])
ax.set_xticks([0, 4, 8, 12, 16])
ax.set_xticklabels(["0", "40", "80", "120", "160"], fontsize=10.5, color=MUTED)
ax.set_xlabel("지분 가치(억 달러)", fontsize=10.5, color=MUTED, labelpad=6)
ax.grid(axis="x", color=GRID, lw=0.9, zorder=0)
for side in ("top", "right", "left"):
    ax.spines[side].set_visible(False)
ax.spines["bottom"].set_color(GRID)

ax.text(0, 2.52, "① 역대 M&A 지분 가치 비교", fontsize=14.5, color=NAVY, weight="bold")
ax.text(0.02, -0.55, "플랙트그룹은 유로 15억 표기(달러 환산은 대략치). 하만은 2017년 발표 금액.",
        fontsize=9.5, color=MUTED)

# ---------------------------------------------------------------- 오른쪽: 거래 구조
ax2 = fig.add_axes([0.475, 0.10, 0.505, 0.72])
ax2.set_xlim(0, 10)
ax2.set_ylim(0, 10)
ax2.axis("off")
ax2.text(0, 9.72, "② 공시에 적힌 거래 구조 — 역삼각합병", fontsize=14.5, color=NAVY, weight="bold")


def box(x, y, w, h, title, sub, edge=INK, fill=BOX, tcolor=INK, tsize=12.5):
    p = FancyBboxPatch((x - w / 2, y - h / 2), w, h,
                       boxstyle="round,pad=0.02,rounding_size=0.12",
                       linewidth=1.3, edgecolor=edge, facecolor=fill, zorder=3)
    ax2.add_patch(p)
    ax2.text(x, y + (0.20 if sub else 0), title, ha="center", va="center",
             fontsize=tsize, color=tcolor, weight="bold", zorder=4)
    if sub:
        ax2.text(x, y - 0.33, sub, ha="center", va="center",
                 fontsize=9.8, color=MUTED, zorder=4, linespacing=1.45)


def arrow(y0, y1, text, color=INK, x=3.3):
    ax2.annotate("", xy=(x, y1), xytext=(x, y0),
                 arrowprops=dict(arrowstyle="-|>", color=color, lw=1.6), zorder=2)
    ax2.text(x + 0.18, (y0 + y1) / 2, text, ha="left", va="center",
             fontsize=10.3, color=color, linespacing=1.45)


box(3.3, 8.55, 4.5, 1.05, "삼성전자 (005930)", "이사회 2026-12-09 승인 · 사외이사 5명 전원 참석")
arrow(8.00, 7.45, "현금출자 19조 199억원\n(SEA 신주 발행 없음)")
box(3.3, 6.85, 4.5, 1.10, "Samsung Electronics America (SEA)", "미국 법인 · 현금출자로 주식발행초과금 증가")
arrow(6.28, 5.75, "Santana 단독주주로서\n합병 승인·대가 지급")
box(3.3, 5.15, 4.5, 1.10, "Santana WI Holdings", "SEA가 세운 100% 신설 법인(합병 소멸 법인)")
arrow(4.58, 4.05, "역삼각합병\n(Wisconsin주 법)")
box(3.3, 3.40, 4.5, 1.20, "Modexus Solutions (NYSE: MOD)", "지분 100% 취득 · 존속법인으로 SEA의 자회사")

ax2.annotate("", xy=(7.55, 3.40), xytext=(5.60, 3.40),
             arrowprops=dict(arrowstyle="-|>", color=RED, lw=1.6))
ax2.text(7.72, 3.40, "기존 주주\n주당 267.35달러 현금\n(총 144.6억 달러,\n주식보상 약 2억 달러 포함)",
         ha="left", va="center", fontsize=9.8, color=RED, linespacing=1.5)

ax2.add_patch(FancyBboxPatch((0.35, 0.35), 9.3, 1.85,
                             boxstyle="round,pad=0.02,rounding_size=0.10",
                             linewidth=1.0, edgecolor=GRID, facecolor="#fbfaf6", zorder=1))
ax2.text(0.62, 1.86, "남은 관문", fontsize=11.5, color=NAVY, weight="bold")
ax2.text(0.62, 1.32,
         "① Modexus 주주총회 2/3 승인   ② 미국 반독점(HSR) 심사   ③ 미국 외국인투자심의위원회(CFIUS) 승인",
         fontsize=9.9, color=INK)
ax2.text(0.62, 0.78,
         "종결 예정 2027년 3분기 · 취득가액은 연결자산의 3.4%, 자기자본의 4.4%",
         fontsize=9.9, color=INK)

fig.text(0.012, 0.028,
         "자료: 금융감독원 전자공시시스템(DART) 2026-12-09 타법인주식및출자증권취득결정·유상증자결정, 삼성전자·Modexus 발표, 언론 보도. "
         "금액은 2026-12-08 서울외국환중개 매매기준율 1,315.20원 적용. 매수·매도 의견 없음.",
         fontsize=9.2, color=MUTED)

fig.savefig(OUT, facecolor="white", bbox_inches="tight", pad_inches=0.25)
print("saved", OUT)
