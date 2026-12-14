# -*- coding: utf-8 -*-
"""2026-12-14 15:00(마감) 장중 시황 차트 4장"""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np

D = '/workspace/tmp/mk1214d/data/'
OUT = '/workspace/jongmok-note/assets/charts/'
TAG = '_b'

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
    return json.load(open(D + n + TAG + '.json'))


def hm(s):
    return s[8:10] + ':' + s[10:12]


def series(rows):
    return [hm(r['localDateTime']) for r in rows], [r['currentPrice'] for r in rows]


# ---------- 그림 1: 지수 분봉 ----------
k = load('min_kospi'); q = load('min_kosdaq')
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11.2, 8.8), gridspec_kw={'hspace': 0.42})
for ax, rows, prev, ma, name, color, ylim in [
    (ax1, k, 5064.32, 5101.32, '코스피', '#1f3b8a', (5094, 5206)),
    (ax2, q, 707.88, 720.62, '코스닥', '#b03060', (715, 741.5)),
]:
    t, c = series(rows)
    x = np.arange(len(c))
    ax.plot(x, c, color=color, lw=1.6, label='%s 지수(1분봉)' % name)
    ax.axhline(prev, color='#888888', ls=':', lw=1.1, label='전일 종가 %s' % format(prev, ',.2f'))
    if name == '코스피':
        ax.axhline(ma, color='#2e8b57', ls='--', lw=1.1, label='20일선 5,101.32')
    else:
        ax.axhline(ma, color='#d2691e', ls='--', lw=1.1, label='5일선 720.62')
    ax.set_ylim(*ylim)
    ax.set_xlim(-2, len(c) + 26)
    ticks = [i for i in range(0, len(t), 30)]
    ax.set_xticks(ticks)
    ax.set_xticklabels([t[i] for i in ticks], fontsize=8.5)
    ax.grid(alpha=0.25, lw=0.6)
    ax.set_title('%s — 09:00~15:30 마감 (2026-12-14)' % name, fontsize=11.5, loc='left')
    ax.set_ylabel('지수', fontsize=9)
    ax.legend(loc='lower left' if name == '코스피' else 'upper left', fontsize=8.3, framealpha=0.92, ncol=2)
    ax.annotate('종가 {:,.2f}'.format(c[-1]), xy=(len(c) - 1, c[-1]), xytext=(len(c) + 2, c[-1]),
                fontsize=9.5, color=color, va='center', fontweight='bold')

# 코스피 주석
t1, c1 = series(k)
ax1.annotate('10:06 고점 5,192.72', xy=(66, 5192.4), xytext=(30, 5200.5),
             fontsize=8.8, color='#1f3b8a', arrowprops=dict(arrowstyle='-', color='#1f3b8a', lw=0.8))
ax1.annotate('14:42 저점 5,115.62', xy=(342, 5115.9), xytext=(238, 5108.2),
             fontsize=8.8, color='#c0392b', arrowprops=dict(arrowstyle='-', color='#c0392b', lw=0.8))
ax1.axvline(280, color='#555555', ls='-.', lw=0.9, alpha=0.75)
ax1.text(283, 5196.5, '13:40 = 13시 30분 시황 기준점(5,147.41)', fontsize=8.2, color='#555555', va='center')
ax1.annotate('11:52 고점 5,169.05', xy=(172, 5169.6), xytext=(150, 5186.0), fontsize=8.4, color='#1f3b8a',
             arrowprops=dict(arrowstyle='-', color='#1f3b8a', lw=0.7))
# 코스닥 주석
t2, c2 = series(q)
ax2.annotate('13:06 당일 고점 736.87', xy=(186, 736.6), xytext=(196, 739.4), fontsize=8.6, color='#b03060',
             arrowprops=dict(arrowstyle='-', color='#b03060', lw=0.8))
ax2.annotate('09:19 저점 720.87', xy=(19, 721.2), xytext=(24, 717.6), fontsize=8.4, color='#c0392b',
             arrowprops=dict(arrowstyle='-', color='#c0392b', lw=0.8))
fig.suptitle('종가 5,131.24 — 오후 2시 42분에 당일 저점 5,115.62를 새로 쓰고, 마감 동시호가에서 5,131로 돌아왔다', fontsize=12.6, y=0.975)
fig.text(0.01, 0.012, '자료: 네이버금융 1분봉(2026-12-14 09:00~15:30). 점선 회색=전일 종가, 초록=코스피 20일선, 주황=코스닥 5일선. 15:30 봉은 마감 동시호가 체결가입니다.',
         fontsize=8.2, color='#555555')
fig.savefig(OUT + '2026-12-14-intraday-1500-index.png', dpi=150, bbox_inches='tight')
plt.close(fig)
print('fig1 done')

# ---------- 그림 2: 업종 ----------
ind = load('industry')


def fnum(r):
    try:
        return float(r['changeRate'].replace('+', ''))
    except Exception:
        return 0.0


gs = sorted(ind['groups'], key=fnum, reverse=True)
top = gs[:8]
bot = [r for r in gs if fnum(r) < 0][::-1][:6]
rows = bot + top[::-1]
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
ax.set_xlim(-4.6, 16.2)
for b, v in zip(bars, vals):
    if v >= 1.2:
        ax.text(b.get_width() - 0.2, b.get_y() + b.get_height() / 2, '%+.2f%%' % v,
                ha='right', va='center', color='white', fontsize=9.2, fontweight='bold')
    elif v < 0:
        ax.text(b.get_width() - 0.14, b.get_y() + b.get_height() / 2, '%+.2f%%' % v,
                ha='right', va='center', color='#c0392b', fontsize=9.2, fontweight='bold')
    else:
        ax.text(b.get_width() + 0.18, b.get_y() + b.get_height() / 2, '%+.2f%%' % v,
                ha='left', va='center', color='#1f6fb2', fontsize=9.2, fontweight='bold')
ax.grid(axis='x', alpha=0.25, lw=0.6)
ax.set_xlabel('업종 등락률(%)', fontsize=9.5)
ax.set_title('업종 등락률 상위 8·하위 6 (2026-12-14 마감, 79개 업종)\n내린 업종 8개 · 보합 1개(문구류) · 나머지 70개 상승',
             fontsize=12.2, loc='left')
fig.text(0.01, 0.012, '자료: 네이버금융 업종 분류(2026-12-14 15:42 집계). 괄호는 업종 내 상승/하락/전체 종목 수. 13시 40분에는 내린 업종이 12개였습니다.',
         fontsize=8.2, color='#555555')
fig.savefig(OUT + '2026-12-14-intraday-1500-sectors.png', dpi=150, bbox_inches='tight')
plt.close(fig)
print('fig2 done')

# ---------- 그림 3: 13:40 → 종가 덤벨 ----------
shift = [
    ('엔키화이트햇', 30.00, 30.00, '상한가 그대로'),
    ('샌즈랩', 19.12, 29.97, '상한가'),
    ('한국전자인증', 25.87, 29.88, '상한가'),
    ('안랩', 19.30, 23.95, '확대'),
    ('에이비엘바이오', 24.15, 22.52, '반납'),
    ('화신정공', 17.61, 17.19, '반납'),
    ('SK하이닉스', 3.52, 2.23, '반납'),
    ('삼성전자', 0.40, -0.23, '마이너스'),
]
fig, ax = plt.subplots(figsize=(10.6, 6.4))
labels = [s[0] for s in shift][::-1]
ys = np.arange(len(labels))
for i, (nm, a, b, tag) in enumerate(shift[::-1]):
    col = '#1f6fb2' if b > a else ('#c0392b' if b < a else '#777777')
    ax.plot([a, b], [i, i], color=col, lw=2.4, alpha=0.55, zorder=1)
    ax.scatter([a], [i], s=46, facecolor='white', edgecolor='#555555', lw=1.2, zorder=3)
    ax.scatter([b], [i], s=64, color=col, zorder=4)
    ax.text(max(a, b) + 1.0, i, '%+.2f%% (%s)' % (b, tag), va='center', fontsize=8.8, color=col)
ax.set_yticks(ys)
ax.set_yticklabels(labels, fontsize=10)
ax.set_xlim(-4, 40)
ax.set_ylim(-0.7, len(labels) - 0.15)
ax.grid(axis='x', alpha=0.25, lw=0.6)
ax.set_xlabel('전일 종가 대비 등락률(%) — 빈 원이 13:40, 채운 원이 종가', fontsize=9)
ax.set_title('마지막 두 시간 — 샌즈랩·한국전자인증은 상한가로 더 갔고, 반도체 두 종목은 13:40보다 낮게 끝났다',
             fontsize=11.8, loc='left')
fig.text(0.01, 0.012, '자료: 네이버금융 1분봉 13:40 종가와 종가(15:30). 두 값 모두 전일 종가 대비 등락률입니다. 한국전자인증의 종가는 상한가 6,150원입니다.',
         fontsize=8.2, color='#555555')
fig.savefig(OUT + '2026-12-14-intraday-1500-shift.png', dpi=150, bbox_inches='tight')
plt.close(fig)
print('fig3 done')

# ---------- 그림 4: 오후 지수 vs 반도체 두 종목 (13:30 대비 %) ----------
def mins(t):
    return int(t[:2]) * 60 + int(t[3:])


fig, ax = plt.subplots(figsize=(10.8, 6.2))
after = [r for r in k if hm(r['localDateTime']) >= '13:30']
tx = [mins(hm(r['localDateTime'])) for r in after]
base_k = after[0]['currentPrice']
ax.plot(tx, [(r['currentPrice'] / base_k - 1) * 100 for r in after], color='#1f3b8a', lw=2.1, label='코스피')
for name, rows, col in [('SK하이닉스', load('m_000660'), '#c0392b'), ('삼성전자', load('m_005930'), '#2e8b57')]:
    ra = [r for r in rows if hm(r['localDateTime']) >= '13:30']
    b0 = ra[0]['currentPrice']
    ax.plot([mins(hm(r['localDateTime'])) for r in ra],
            [(r['currentPrice'] / b0 - 1) * 100 for r in ra], lw=1.7, color=col, label=name)
ax.set_ylim(-2.2, 0.9)
ax.set_xlim(810, 936)
ax.set_ylabel('13:30 대비 등락률(%)', fontsize=9.5)
ax.grid(alpha=0.25, lw=0.6)
ticks = [810, 825, 840, 855, 870, 885, 900, 915, 930]
ax.set_xticks(ticks)
ax.set_xticklabels(['13:30', '13:45', '14:00', '14:15', '14:30', '14:45', '15:00', '15:15', '15:30'], fontsize=8.3)
ax.axhline(0, color='#333333', lw=0.8)
i_low = int(np.argmin([r['lowPrice'] for r in after]))
ax.plot([mins('14:42')], [(5115.62 / base_k - 1) * 100], 'o', ms=5, color='#1f3b8a', zorder=5)
h = [r for r in load('m_000660') if hm(r['localDateTime']) >= '13:30']
hb = h[0]['currentPrice']
ax.plot([mins('14:36')], [(1185000 / hb - 1) * 100], 'o', ms=5, color='#c0392b', zorder=5)
sb = [r for r in load('m_005930') if hm(r['localDateTime']) >= '13:30']
s0 = sb[0]['currentPrice']
ax.plot([mins('14:41')], [(174800 / s0 - 1) * 100], 'o', ms=5, color='#2e8b57', zorder=5)
ax.text(813, 0.62, '14:42  코스피 저점 5,115.62  (13:30 대비 −0.73%)\n'
                   '14:36  SK하이닉스 저점 1,185,000원  (−1.90%)\n'
                   '14:41  삼성전자 저점 174,800원  (−1.13%)',
        fontsize=8.6, color='#333333', va='top', linespacing=1.55)
ax.text(930, -0.22, '종가\n코스피 5,131.24\n하이닉스 1,191,000원\n삼성전자 175,500원',
        fontsize=8.2, color='#333333', va='top', ha='right', linespacing=1.5,
        bbox=dict(boxstyle='round,pad=0.35', facecolor='white', edgecolor='#cccccc', lw=0.6))
ax.set_title('오후 2시 36~42분, 코스피와 반도체 두 종목이 같은 자리에서 저점을 찍었다', fontsize=11.8, loc='left')
ax.legend(loc='lower right', fontsize=8.6, framealpha=0.95)
fig.text(0.01, 0.012, '자료: 네이버금융 1분봉(2026-12-14 13:30~15:30). 세 선 모두 13:30 값 대비 등락률입니다. 코스피 13:30 5,153.04 / SK하이닉스 1,208,000 / 삼성전자 176,800. 15:20~15:30은 마감 동시호가로, 다음 점이 15:30 체결가입니다.',
         fontsize=8.2, color='#555555')
fig.savefig(OUT + '2026-12-14-intraday-1500-pm.png', dpi=150, bbox_inches='tight')
plt.close(fig)
print('fig4 done')
