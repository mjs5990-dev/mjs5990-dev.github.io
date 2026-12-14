# -*- coding: utf-8 -*-
"""2026-12-14 11:30 장중 시황 차트 4장"""
import json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np

D = '/workspace/tmp/mk1214b/data/'
OUT = '/workspace/jongmok-note/assets/charts/'

# 한글 폰트: 등록된 패밀리 이름 사용
names = {f.name for f in font_manager.fontManager.ttflist}
for cand in ['Noto Sans CJK KR', 'NanumGothic', 'Malgun Gothic', 'Apple SD Gothic Neo']:
    if cand in names:
        plt.rcParams['font.family'] = cand
        print('font:', cand)
        break
else:
    print('WARN no korean font')
plt.rcParams['axes.unicode_minus'] = False

def load(n):
    return json.load(open(D + n + '.json'))

def hm(s):
    return s[8:10] + ':' + s[10:12]

def series(rows):
    t = [hm(r['localDateTime']) for r in rows]
    c = [r['currentPrice'] for r in rows]
    return t, c

# ---------- 그림 1: 지수 분봉 ----------
k = load('m_kospi_f'); q = load('m_kosdaq_f')
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11.2, 8.4), gridspec_kw={'hspace': 0.42})
for ax, rows, prev, ma20, ma5, name, color, ylim in [
    (ax1, k, 5064.32, 5101.32, 5245.73, '코스피', '#1f3b8a', (5070, 5206)),
    (ax2, q, 707.88, 694.84, 720.62, '코스닥', '#b03060', (688, 741)),
]:
    t, c = series(rows)
    x = np.arange(len(c))
    ax.plot(x, c, color=color, lw=1.6, label='%s 지수(1분봉)' % name)
    ax.axhline(prev, color='#888888', ls=':', lw=1.1, label='전일 종가 %.2f' % prev)
    ax.axhline(ma20, color='#2e8b57', ls='--', lw=1.1, label='20일선 %.2f' % ma20)
    if name == '코스닥':
        ax.axhline(ma5, color='#d2691e', ls='--', lw=1.1, label='5일선 %.2f' % ma5)
    ax.set_ylim(*ylim)
    ax.set_xlim(-2, len(c) + 16)
    step = 30
    ticks = [i for i in range(0, len(t), step)]
    ax.set_xticks(ticks)
    ax.set_xticklabels([t[i] for i in ticks], fontsize=8.5)
    ax.grid(alpha=0.25, lw=0.6)
    ax.set_title('%s — 09:00~11:39 (2026-12-14)' % name, fontsize=11.5, loc='left')
    ax.set_ylabel('지수', fontsize=9)
    ax.legend(loc='upper left', fontsize=8.4, framealpha=0.9)
    # 마지막 값 라벨
    ax.annotate('{:,.2f}'.format(c[-1]), xy=(len(c) - 1, c[-1]), xytext=(len(c) + 2, c[-1]),
                fontsize=9.5, color=color, va='center', fontweight='bold')

# 코스피 주석
t1, c1 = series(k)
i_hi = int(np.argmax([r['highPrice'] for r in k]))
i_lo = int(np.argmin([r['lowPrice'] for r in k]))
ax1.annotate('10:06 고점 5,192.72', xy=(i_hi, 5192.72), xytext=(i_hi - 26, 5199.5),
             fontsize=8.8, color='#1f3b8a',
             arrowprops=dict(arrowstyle='-', color='#1f3b8a', lw=0.8))
ax1.annotate('10:59 저점 5,120.71', xy=(i_lo, 5120.71), xytext=(i_lo + 4, 5078.0),
             fontsize=8.8, color='#c0392b',
             arrowprops=dict(arrowstyle='-', color='#c0392b', lw=0.8))
ax1.annotate('09:42 5,166.55', xy=(42, 5166.55), xytext=(46, 5186.0), fontsize=8.4, color='#555555',
             arrowprops=dict(arrowstyle='-', color='#555555', lw=0.7))
# 코스닥 주석
t2, c2 = series(q)
j_hi = int(np.argmax([r['highPrice'] for r in q]))
j_lo = int(np.argmin([r['lowPrice'] for r in q]))
ax2.annotate('10:06 735.45', xy=(j_hi, 735.45), xytext=(j_hi + 6, 737.6), fontsize=8.8, color='#b03060',
             arrowprops=dict(arrowstyle='-', color='#b03060', lw=0.8))
ax2.annotate('09:19 저점 720.87\n(5일선 720.62 바로 위)', xy=(j_lo, 720.87), xytext=(30, 699.0),
             fontsize=8.6, color='#c0392b',
             arrowprops=dict(arrowstyle='-', color='#c0392b', lw=0.8))
fig.suptitle('코스피·코스닥 오전 경로 — 5,192를 찍고 72포인트를 밀어낸 뒤 09:42 자리로', fontsize=13, y=0.975)
fig.text(0.01, 0.012, '자료: 네이버금융 1분봉(2026-12-14 09:00~11:39). 점선 회색=전일 종가, 초록=20일선, 주황=5일선(코스닥).',
         fontsize=8.2, color='#555555')
fig.savefig(OUT + '2026-12-14-intraday-1130-index.png', dpi=150, bbox_inches='tight')
plt.close(fig)
print('fig1 done')

# ---------- 그림 2: 업종 ----------
ind = load('final_industry')
def fnum(r):
    try:
        return float(r['changeRate'].replace('+', ''))
    except Exception:
        return 0.0
gs = sorted(ind['groups'], key=fnum, reverse=True)
top = gs[:8]
bot = [r for r in gs if fnum(r) < 0][::-1][:6]
rows = bot + top[::-1]    # 아래에서 위로: 하위 -> 상위(최상단이 1위)
labels = []
vals = []
for r in rows:
    labels.append('%s (%s↑/%s↓/%s)' % (r['name'], r.get('riseCount'), r.get('fallCount'), r.get('totalCount')))
    vals.append(fnum(r))
fig, ax = plt.subplots(figsize=(10.6, 8.0))
y = np.arange(len(rows))
colors = ['#c0392b' if v < 0 else '#1f6fb2' for v in vals]
bars = ax.barh(y, vals, color=colors, height=0.62)
ax.set_yticks(y)
ax.set_yticklabels(labels, fontsize=9.2)
ax.axvline(0, color='#333333', lw=0.9)
ax.set_xlim(-3.6, 15.0)
for b, v in zip(bars, vals):
    if v >= 0:
        ax.text(b.get_width() - 0.25, b.get_y() + b.get_height() / 2, '%+.2f%%' % v,
                ha='right', va='center', color='white', fontsize=9.2, fontweight='bold')
    else:
        ax.text(b.get_width() - 0.18, b.get_y() + b.get_height() / 2, '%+.2f%%' % v,
                ha='right', va='center', color='#c0392b', fontsize=9.2, fontweight='bold')
ax.grid(axis='x', alpha=0.25, lw=0.6)
ax.set_xlabel('업종 등락률(%)', fontsize=9.5)
ax.set_title('업종 등락률 상위 8·하위 6 (2026-12-14 11:39, 79개 업종)\n내린 업종 10개 · 보합 1개(복합유틸리티) · 나머지 68개 상승', fontsize=12.2, loc='left')
fig.text(0.01, 0.012, '자료: 네이버금융 업종 분류(2026-12-14 11:39). 괄호는 업종 내 상승/하락/전체 종목 수. 소프트웨어·생물공학·창업투자는 상위권이 특정 테마에 몰려 있습니다.',
         fontsize=8.2, color='#555555')
fig.savefig(OUT + '2026-12-14-intraday-1130-sectors.png', dpi=150, bbox_inches='tight')
plt.close(fig)
print('fig2 done')

# ---------- 그림 3: 주도주 ----------
leaders = [
    ('엔키화이트햇', 30.00, '3,955억'),
    ('SV인베스트먼트', 26.41, '613억'),
    ('샌즈랩', 23.39, '372억'),
    ('한국전자인증', 23.34, '1,239억'),
    ('안랩', 22.56, '2,034억'),
    ('에이비엘바이오', 19.49, '315억'),
    ('삼성SDI', 7.94, '1,748억'),
]
fig, ax = plt.subplots(figsize=(10.4, 6.4))
names_ = [x[0] for x in leaders][::-1]
vals_ = [x[1] for x in leaders][::-1]
vals_txt = [x[2] for x in leaders][::-1]
y = np.arange(len(names_))
bars = ax.barh(y, vals_, color=['#7fb3d5' if n == '삼성SDI' else '#1f6fb2' for n in names_], height=0.6)
ax.set_yticks(y)
ax.set_yticklabels(names_, fontsize=10)
ax.set_xlim(0, 44)
ax.set_ylim(-0.6, len(names_) + 0.35)
for b, v, tv in zip(bars, vals_, vals_txt):
    ax.text(b.get_width() - 0.3, b.get_y() + b.get_height() / 2, '%+.2f%%' % v,
            ha='right', va='center', color='white', fontsize=9.6, fontweight='bold')
    ax.text(42.5, b.get_y() + b.get_height() / 2, tv, ha='right', va='center', fontsize=9.4, color='#333333')
ax.text(42.5, len(names_) - 0.28, '거래대금', ha='right', va='center', fontsize=8.8, color='#333333', fontweight='bold')
ax.set_xticks(range(0, 31, 5))
ax.grid(axis='x', alpha=0.25, lw=0.6)
ax.set_xlabel('등락률(%) — 막대 안 숫자가 등락률, 오른쪽 열이 정규장 누적 거래대금', fontsize=8.8)
ax.set_title('11:39 주도주 — 보안 4종과 창투·바이오, 그리고 삼성SDI', fontsize=12.5, loc='left')
fig.text(0.01, 0.012, '자료: 네이버금융 실시간 종목 시세(2026-12-14 11:39, polling 스냅샷). 등락률은 전일 종가 대비.',
         fontsize=8.2, color='#555555')
fig.savefig(OUT + '2026-12-14-intraday-1130-leaders.png', dpi=150, bbox_inches='tight')
plt.close(fig)
print('fig3 done')

# ---------- 그림 4: 보안 3종 경로 ----------
fig, ax = plt.subplots(figsize=(10.8, 6.2))
for name, fn, prev, color in [('엔키화이트햇', 'm_enkey_f', 56000.0, '#8e44ad'),
                              ('안랩', 'm_ahnlab_f', 215000.0, '#c0392b'),
                              ('한국전자인증', 'm_hncert_f', 4735.0, '#1f6fb2')]:
    rows = load(fn)
    t = [hm(r['localDateTime']) for r in rows]
    pct = [(r['currentPrice'] / prev - 1) * 100 for r in rows]
    x = np.arange(len(pct))
    ax.plot(x, pct, lw=1.7, color=color, label='%s (전일 종가 %s원)' % (name, format(int(prev), ',')) if name != '엔키화이트햇' else '엔키화이트햇 — 09:24 상한가 +30.00% 그대로 잠김')
    dy = {'한국전자인증': 0.9, '안랩': -0.9}.get(name, 0.0)
    ax.annotate('%+.2f%%' % pct[-1], xy=(len(pct) - 1, pct[-1]), xytext=(len(pct) + 2, pct[-1] + dy),
                fontsize=9, color=color, va='center', fontweight='bold')
    if name != '엔키화이트햇':
        idx = int(np.argmax(pct))
        ax.plot([idx], [pct[idx]], marker='o', ms=4.5, color=color)
        if name == '한국전자인증':
            ax.text(idx + 2, pct[idx] + 0.9, '10:48 고점 +27.1%(분봉)', fontsize=8.0, color=color)
t = [hm(r['localDateTime']) for r in load('m_kospi_f')]
ax.set_xlim(-2, len(t) + 14)
step = 30
ticks = [i for i in range(0, len(t), step)]
ax.set_xticks(ticks)
ax.set_xticklabels([t[i] for i in ticks], fontsize=8.5)
ax.set_ylim(0, 35.0)
ax.text(1, 33.4, '안랩 11:19 +29.8% → 11:39 +22.56% · 한국전자인증 10:48 +27.8% → 11:39 +23.34%', fontsize=8.8, color='#444444')
ax.grid(alpha=0.25, lw=0.6)
ax.set_ylabel('전일 종가 대비 등락률(%)', fontsize=9.5)
ax.legend(loc='lower right', fontsize=8.8, framealpha=0.92)
ax.set_title('보안 3종의 오전 경로 — 엔키는 상한가에 잠기고, 안랩·한국전자인증은 고점에서 6%p를 반납', fontsize=12, loc='left')
fig.text(0.01, 0.012, '자료: 네이버금융 1분봉(2026-12-14 09:00~11:39). 세로축은 각 종목 전일 종가 대비 등락률, 점은 분봉 종가 기준 고점.',
         fontsize=8.2, color='#555555')
fig.savefig(OUT + '2026-12-14-intraday-1130-security.png', dpi=150, bbox_inches='tight')
plt.close(fig)
print('fig4 done')
