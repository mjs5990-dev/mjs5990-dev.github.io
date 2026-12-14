# -*- coding: utf-8 -*-
"""2026-12-14 13:30 장중 시황 차트 4장"""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np

D = '/workspace/tmp/mk1214c/data/'
OUT = '/workspace/jongmok-note/assets/charts/'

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
    return [hm(r['localDateTime']) for r in rows], [r['currentPrice'] for r in rows]


# ---------- 그림 1: 지수 분봉 ----------
k = load('min_kospi'); q = load('min_kosdaq')
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11.2, 8.6), gridspec_kw={'hspace': 0.40})
for ax, rows, prev, ma20, ma5, name, color, ylim in [
    (ax1, k, 5064.32, 5101.32, 5245.73, '코스피', '#1f3b8a', (5088, 5212)),
    (ax2, q, 707.88, 694.84, 720.62, '코스닥', '#b03060', (712, 743)),
]:
    t, c = series(rows)
    x = np.arange(len(c))
    ax.plot(x, c, color=color, lw=1.6, label='%s 지수(1분봉)' % name)
    ax.axhline(prev, color='#888888', ls=':', lw=1.1, label='전일 종가 %s' % format(prev, ',.2f'))
    if name == '코스피':
        ax.axhline(ma20, color='#2e8b57', ls='--', lw=1.1, label='20일선 5,101.32')
    else:
        ax.axhline(ma5, color='#d2691e', ls='--', lw=1.1, label='5일선 720.62')
        ax.axhline(ma20, color='#2e8b57', ls='--', lw=1.0, label='20일선 694.84')
    ax.set_ylim(*ylim)
    ax.set_xlim(-2, len(c) + 24)
    ticks = [i for i in range(0, len(t), 30)]
    ax.set_xticks(ticks)
    ax.set_xticklabels([t[i] for i in ticks], fontsize=8.5)
    ax.grid(alpha=0.25, lw=0.6)
    ax.set_title('%s — 09:00~13:39 (2026-12-14)' % name, fontsize=11.5, loc='left')
    ax.set_ylabel('지수', fontsize=9)
    ax.legend(loc='lower left' if name == '코스피' else 'upper left', fontsize=8.3, framealpha=0.92, ncol=2)
    ax.annotate('{:,.2f}'.format(c[-1]), xy=(len(c) - 1, c[-1]), xytext=(len(c) + 2, c[-1]),
                fontsize=9.5, color=color, va='center', fontweight='bold')

# 코스피 주석
t1, c1 = series(k)
i_hi = int(np.argmax([r['highPrice'] for r in k]))
i_lo = int(np.argmin([r['lowPrice'] for r in k]))
ax1.annotate('10:06 고점 5,192.72', xy=(i_hi, 5192.4), xytext=(i_hi - 34, 5199.0),
             fontsize=8.8, color='#1f3b8a', arrowprops=dict(arrowstyle='-', color='#1f3b8a', lw=0.8))
ax1.annotate('10:59 저점 5,120.71', xy=(i_lo, 5121.2), xytext=(i_lo + 6, 5104.0),
             fontsize=8.8, color='#c0392b', arrowprops=dict(arrowstyle='-', color='#c0392b', lw=0.8))
ax1.axvline(99, color='#555555', ls='-.', lw=0.9, alpha=0.75)
ax1.text(101, 5206.5, '11:39 = 11시 30분 시황 기준점(5,165.84)', fontsize=8.3, color='#555555', va='center')
ax1.annotate('11:52 오후 고점 5,169.05', xy=(112, 5169.05), xytext=(118, 5178.0),
             fontsize=8.6, color='#1f3b8a', arrowprops=dict(arrowstyle='-', color='#1f3b8a', lw=0.8))
ax1.annotate('12:28 오후 저점 5,142.50', xy=(168, 5142.5), xytext=(172, 5131.5),
             fontsize=8.6, color='#c0392b', arrowprops=dict(arrowstyle='-', color='#c0392b', lw=0.8))
# 코스닥 주석
t2, c2 = series(q)
j_lo = int(np.argmin([r['lowPrice'] for r in q]))
ax2.annotate('13:06 당일 고점 736.77', xy=(186, 736.77), xytext=(150, 741.0), fontsize=8.8, color='#b03060',
             arrowprops=dict(arrowstyle='-', color='#b03060', lw=0.8))
ax2.annotate('09:18 저점 720.87', xy=(j_lo, 721.1), xytext=(j_lo + 5, 715.4),
             fontsize=8.4, color='#c0392b', arrowprops=dict(arrowstyle='-', color='#c0392b', lw=0.8))
fig.suptitle('코스피는 오후에 27포인트를 오갔고, 코스닥은 13:06에 당일 고점을 새로 썼다', fontsize=13, y=0.975)
fig.text(0.01, 0.012, '자료: 네이버금융 1분봉(2026-12-14 09:00~13:39). 점선 회색=전일 종가, 초록=20일선, 주황=5일선(코스닥).',
         fontsize=8.2, color='#555555')
fig.savefig(OUT + '2026-12-14-intraday-1330-index.png', dpi=150, bbox_inches='tight')
plt.close(fig)
print('fig1 done')

# ---------- 그림 2: 업종 ----------
ind = load('final_industry2')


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
ax.set_xlim(-3.9, 13.6)
for b, v in zip(bars, vals):
    if v >= 0:
        ax.text(b.get_width() - 0.22, b.get_y() + b.get_height() / 2, '%+.2f%%' % v,
                ha='right', va='center', color='white', fontsize=9.2, fontweight='bold')
    else:
        ax.text(b.get_width() - 0.16, b.get_y() + b.get_height() / 2, '%+.2f%%' % v,
                ha='right', va='center', color='#c0392b', fontsize=9.2, fontweight='bold')
ax.grid(axis='x', alpha=0.25, lw=0.6)
ax.set_xlabel('업종 등락률(%)', fontsize=9.5)
ax.set_title('업종 등락률 상위 8·하위 6 (2026-12-14 13:39, 79개 업종)\n내린 업종 12개 · 보합 1개(문구류) · 나머지 66개 상승',
             fontsize=12.2, loc='left')
fig.text(0.01, 0.012, '자료: 네이버금융 업종 분류(2026-12-14 13:39). 괄호는 업종 내 상승/하락/전체 종목 수. 11시 39분에는 내린 업종이 10개였습니다.',
         fontsize=8.2, color='#555555')
fig.savefig(OUT + '2026-12-14-intraday-1330-sectors.png', dpi=150, bbox_inches='tight')
plt.close(fig)
print('fig2 done')

# ---------- 그림 3: 11:39 → 13:39 달라진 것 ----------
shift = [
    ('엔키화이트햇', 30.00, 30.00, '상한가 그대로'),
    ('한국전자인증', 22.28, 26.08, '확대'),
    ('에이비엘바이오', 19.02, 24.39, '확대'),
    ('SV인베스트먼트', 26.61, 20.77, '반납'),
    ('안랩', 21.63, 19.07, '반납'),
    ('화신정공', 22.42, 18.02, '반납'),
    ('제주항공', 9.19, 13.69, '확대'),
    ('SK하이닉스', 4.38, 3.52, '반납'),
]
fig, ax = plt.subplots(figsize=(10.6, 6.6))
labels = [s[0] for s in shift][::-1]
a_vals = [s[1] for s in shift][::-1]
b_vals = [s[2] for s in shift][::-1]
ys = np.arange(len(labels))
for i, (nm, a, b, tag) in enumerate([s for s in shift][::-1]):
    col = '#1f6fb2' if b > a else ('#c0392b' if b < a else '#777777')
    ax.plot([a, b], [i, i], color=col, lw=2.4, alpha=0.55, zorder=1)
    ax.scatter([a], [i], s=46, facecolor='white', edgecolor='#555555', lw=1.2, zorder=3)
    ax.scatter([b], [i], s=64, color=col, zorder=4)
    ax.text(max(a, b) + 1.0, i, '%+.2f%% (%s)' % (b, tag), va='center', fontsize=8.8, color=col)
ax.set_yticks(ys)
ax.set_yticklabels(labels, fontsize=10)
ax.set_xlim(0, 40)
ax.set_ylim(-0.7, len(labels) - 0.15)
ax.grid(axis='x', alpha=0.25, lw=0.6)
ax.set_xlabel('전일 종가 대비 등락률(%) — 빈 원이 11:39, 채운 원이 13:39', fontsize=9)
ax.set_title('오후 두 시간 동안 바뀐 것 — 바이오·인증·항공은 더 갔고, 안랩·창투·자동차부품은 되돌렸다',
             fontsize=11.8, loc='left')
fig.text(0.01, 0.012, '자료: 네이버금융 1분봉 11:39 종가와 실시간 종목 시세 13:39. 두 값 모두 전일 종가 대비 등락률입니다.',
         fontsize=8.2, color='#555555')
fig.savefig(OUT + '2026-12-14-intraday-1330-shift.png', dpi=150, bbox_inches='tight')
plt.close(fig)
print('fig3 done')

# ---------- 그림 4: 바이오 대장 vs 보안 대장 ----------
fig, ax = plt.subplots(figsize=(10.8, 6.2))
for name, fn, prev, color in [('엔키화이트햇', 'm_0091L0', 56000.0, '#8e44ad'),
                              ('안랩', 'm_053800', 215000.0, '#c0392b'),
                              ('에이비엘바이오', 'm_298380', 42850.0, '#1f6fb2')]:
    rows = load(fn)
    pct = [(r['currentPrice'] / prev - 1) * 100 for r in rows]
    x = np.arange(len(pct))
    ax.plot(x, pct, lw=1.7, color=color, label='%s' % name)
    dy = {'한국전자인증': 0.9, '안랩': -0.9, '에이비엘바이오': 0.7}.get(name, 0.0)
    ax.annotate('%+.2f%%' % pct[-1], xy=(len(pct) - 1, pct[-1]), xytext=(len(pct) + 2, pct[-1] + dy),
                fontsize=9, color=color, va='center', fontweight='bold')
    if name != '엔키화이트햇':
        idx = int(np.argmax(pct))
        ax.plot([idx], [pct[idx]], marker='o', ms=4.5, color=color)
        off = -1.9 if name == '안랩' else 1.0
        ax.text(idx + 2, pct[idx] + off, '%s 고점 +%.1f%%' % (hm(rows[idx]['localDateTime']), pct[idx]),
                fontsize=8.2, color=color)
t = [hm(r['localDateTime']) for r in k]
ax.set_xlim(-2, len(t) + 22)
ticks = [i for i in range(0, len(t), 30)]
ax.set_xticks(ticks)
ax.set_xticklabels([t[i] for i in ticks], fontsize=8.5)
ax.set_ylim(-1.5, 32.5)
ax.grid(alpha=0.25, lw=0.6)
ax.set_ylabel('전일 종가 대비 등락률(%)', fontsize=9.5)
ax.legend(loc='lower right', fontsize=8.8, framealpha=0.95)
ax.set_title('보안 대장과 바이오 대장이 12:14에 엇갈렸다 — 엔키는 상한가에 잠긴 채, 안랩은 내려오고 에이비엘은 올라갔다',
             fontsize=11.3, loc='left')
fig.text(0.01, 0.012, '자료: 네이버금융 1분봉(2026-12-14 09:00~13:39). 세로축은 각 종목 전일 종가 대비 등락률, 점은 분봉 종가 기준 고점. 12:14에 에이비엘바이오가 안랩을 넘어선 뒤 두 선은 다시 뒤집히지 않았습니다.',
         fontsize=8.2, color='#555555')
fig.savefig(OUT + '2026-12-14-intraday-1330-bio.png', dpi=150, bbox_inches='tight')
plt.close(fig)
print('fig4 done')
