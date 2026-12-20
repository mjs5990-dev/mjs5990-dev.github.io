#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — 2026-12-21 美 상원 대중 반도체 수출통제 패키지 속보용 인포그래픽

왼쪽: 패키지에 담긴 4개 법안(AI 오버워치·칩보안·블레이드·매치)
오른쪽: 처리 경로(상원 → 하원 → 대통령 서명)와 국내 쟁점(중국 공장 예외 조항 미확인)

  python3 tools/make_20261221_breaking_export_chart.py
"""

import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import FancyBboxPatch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "charts", "2026-12-21-breaking-export-controls.png")

FONT_CANDIDATES = [
    "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf",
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
BLUE = "#1a5fa8"
BOX = "#f4f1e9"

fig = plt.figure(figsize=(14.6, 8.6), dpi=150)
fig.patch.set_facecolor("white")

fig.text(0.012, 0.965, "美 상원, 대중 첨단 AI칩·장비 수출통제 패키지 만장일치 통과",
         fontsize=23, color=INK, weight="bold", va="top")
fig.text(0.012, 0.913,
         "2026년 12월 20일(현지) 새벽 3:30 · 수출통제 현대화법(S.6088) 이의 없음 가결 · 하원은 12월 21일(현지) 규칙정지 표결 예정 · 통과안 전문은 아직 미공개",
         fontsize=11.2, color=MUTED, va="top")

# ---------------------------------------------------------------- 왼쪽: 4개 법안 카드
ax = fig.add_axes([0.02, 0.10, 0.50, 0.78])
ax.set_xlim(0, 10)
ax.set_ylim(0, 10)
ax.axis("off")
ax.text(0, 9.72, "① 패키지에 담긴 4개 법안 + 처벌 강화", fontsize=14.5, color=NAVY, weight="bold")


def card(x, y, w, h, tag, title, body, edge=INK, fill=BOX, accent=NAVY):
    ax.add_patch(FancyBboxPatch((x, y), w, h,
                                boxstyle="round,pad=0.02,rounding_size=0.12",
                                linewidth=1.2, edgecolor=edge, facecolor=fill, zorder=3))
    ax.text(x + 0.22, y + h - 0.30, tag, fontsize=10.0, color=accent, weight="bold", va="center")
    ax.text(x + w - 0.22, y + h - 0.30, title, fontsize=11.2, color=INK, weight="bold",
            ha="right", va="center")
    ax.text(x + 0.22, y + h - 0.72, body, fontsize=9.8, color=INK, va="top", linespacing=1.55)


card(0.0, 5.55, 4.80, 3.55, "1", "AI 오버워치법",
     "AI Overwatch Act\n· 중국·이란·쿠바·북한 등 우려국에\n  최첨단 AI 칩(블랙웰급) 수출 금지\n· 첨단 칩 수출에 의회 감독 강화,\n  수출 허가 전 의회 통보\n· 뱅크스(공)·워런(민) 발의")
card(5.20, 5.55, 4.80, 3.55, "2", "칩보안법",
     "Chip Security Act\n· 수출된 첨단 AI 칩의 위치 확인·\n  추적 의무 부과\n· 제3국을 통한 중국 우회 반출 차단\n· 코튼(공) 발의")
card(0.0, 1.75, 4.80, 3.55, "3", "블레이드법",
     "BLADE Act\n· 외국 적대세력이 미국 AI 모델에서\n  기술 역량을 추출하는 '증류' 차단\n· 비공개 모델의 무단 기술 탈취 억제")
card(5.20, 1.75, 4.80, 3.55, "4", "매치법",
     "MATCH Act\n· 동맹국도 ASML DUV 액침 노광장비 등\n  제조장비의 대중 판매·유지보수를\n  미국 수준으로 제한하도록 압박\n· 미이행 동맹국에는 불이익\n· 앤디 김(민)·리케츠(공) 발의", accent=RED)

ax.add_patch(FancyBboxPatch((0.0, 0.20), 10.0, 1.25,
                            boxstyle="round,pad=0.02,rounding_size=0.10",
                            linewidth=1.0, edgecolor=GRID, facecolor="#fbfaf6", zorder=1))
ax.text(0.25, 1.06, "+ 수출통제 위반 민사 제재금 인상(ECRA 처벌 강화법) · 원격접근 보안법(McCormick) 포함 보도",
        fontsize=9.6, color=INK)
ax.text(0.25, 0.58, "상원 통과안 전문은 미공개 — 발의안·NDAA 합의안 기준 내용이며 최종 문안은 확인되지 않음",
        fontsize=9.6, color=RED)

# ---------------------------------------------------------------- 오른쪽: 처리 경로와 국내 쟁점
ax2 = fig.add_axes([0.545, 0.10, 0.44, 0.78])
ax2.set_xlim(0, 10)
ax2.set_ylim(0, 10)
ax2.axis("off")
ax2.text(0, 9.72, "② 처리 경로와 국내 쟁점", fontsize=14.5, color=NAVY, weight="bold")


def step(y, round_txt, title, sub, edge=INK, fill=BOX, tcolor=INK):
    p = FancyBboxPatch((0.2, y), 9.5, 1.32,
                       boxstyle="round,pad=0.02,rounding_size=0.12",
                       linewidth=1.3, edgecolor=edge, facecolor=fill, zorder=3)
    ax2.add_patch(p)
    ax2.text(0.50, y + 0.66, round_txt, fontsize=11.0, color=tcolor, weight="bold", va="center")
    ax2.text(1.05, y + 0.90, title, fontsize=11.3, color=INK, weight="bold", va="center")
    ax2.text(1.05, y + 0.38, sub, fontsize=9.8, color=MUTED, va="center")


def down(y0, y1):
    ax2.annotate("", xy=(4.95, y1), xytext=(4.95, y0),
                 arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.5), zorder=2)


step(7.85, "12/20", "美 상원 — 만장일치(이의 없음) 가결", "현지 새벽 3:30 · NDAA 표결 무산 직후 별도 패키지로 처리 · 한국시간 12/20 저녁")
down(7.82, 7.52)
step(6.18, "12/21", "美 하원 — 규칙정지 표결 예정", "현지 12/21(한국시간 12/22 새벽) · 출석 의원 2/3 찬성 필요 · 내용 거의 동일")
down(6.15, 5.85)
step(4.51, "서명", "트럼프 대통령 서명 → 연내 법률 가능", "미중 무역휴전 1/10 만료 앞두고 중국 희토류 보복·EU 반발 변수", edge=RED, fill="#fbf3f2", tcolor=RED)

# 국내 쟁점 박스
ax2.add_patch(FancyBboxPatch((0.2, 0.15), 9.5, 3.95,
                             boxstyle="round,pad=0.02,rounding_size=0.10",
                             linewidth=1.2, edgecolor=NAVY, facecolor="#f7f9fc", zorder=1))
ax2.text(0.50, 3.78, "국내 쟁점 — 중국 공장 예외 조항이 유지됐는지 미확인", fontsize=11.8, color=NAVY, weight="bold", va="center")
ax2.text(0.50, 3.18,
         "· 삼성전자 시안(낸드) · SK하이닉스 우시(DRAM)·다롄(낸드) 기존 공장\n"
         "  → NDAA 합의안은 우려국 밖 본사 기업의 기존 공장을 제외했으나,\n"
         "     상원 통과안 유지 여부는 확인되지 않음\n"
         "· 미 상무부: 지난해 말 두 회사 중국 공장 장비 반입을 연간 승인으로 전환\n"
         "· 중국에 장비·소재를 공급하는 국내 소부장도 영향권\n"
         "· 반사이익론: 중국 증설·장비 조달 차질 → 메모리 공급 부족 장기화",
         fontsize=9.4, color=INK, va="top", linespacing=1.62)

ax2.text(0.50, 0.62,
         "12/18 종가: 코스피 5,150.48(−0.06%) · 삼성전자 178,100원(−0.50%) · SK하이닉스 1,225,000원(+0.08%)\n"
         "마이크론 806.37달러(−6.22%) · SK하이닉스 ADR 132.26달러(−3.33%) · 필라델피아 반도체 +0.14%",
         fontsize=8.8, color=MUTED, va="bottom", linespacing=1.55)

fig.text(0.012, 0.028,
         "자료: 미 상원·하원 기록(S.6088), CNBC·로이터·워싱턴포스트·폴리티코, 연합뉴스·뉴스핌·파이낸셜뉴스·전자신문, 한국거래소·야후 파이낸스. 매수·매도 의견 없음.",
         fontsize=9.2, color=MUTED)

fig.savefig(OUT, facecolor="white", bbox_inches="tight", pad_inches=0.25)
print("saved", OUT)
