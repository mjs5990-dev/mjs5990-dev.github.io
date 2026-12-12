#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 — 2026-12-13 일요일 주간 결산 리포트 차트 생성기

야후 파이낸스 일봉과 네이버 일별 시세를 받아
  ① 주간 지수·업종·금리 요약
  ② 순환매(종목별 주간 등락 + 그룹 경로)
  ③ 닷새 경로(미국 정규화 + 국내 일별)
  ④ 다음 주 일정 보드
네 장을 assets/charts/ 에 저장한다. 캐시는 data/us-20261213.json, data/kr-20261213.json.

  python3 tools/make_20261213_charts.py            # 캐시가 있으면 재사용
  python3 tools/make_20261213_charts.py --refetch  # 새로 받아서 그림
"""
import json, os, sys, time, datetime
import urllib.request, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
US_PATH = os.path.join(DATA_DIR, "us-20261213.json")
KR_PATH = os.path.join(DATA_DIR, "kr-20261213.json")
os.makedirs(DATA_DIR, exist_ok=True)


def fetch_all():
    def yahoo(sym, rng="3mo"):
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?range={rng}&interval=1d"
        req = urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0"})
        d = json.load(urllib.request.urlopen(req, timeout=30))
        r = d["chart"]["result"][0]
        ts = r["timestamp"]
        q = r["indicators"]["quote"][0]
        out=[]
        for i,t in enumerate(ts):
            dt = datetime.datetime.utcfromtimestamp(t) + datetime.timedelta(hours=-5)
            c = q["close"][i]
            if c is None: continue
            out.append({"date": dt.strftime("%Y-%m-%d"), "open": q["open"][i], "high": q["high"][i], "low": q["low"][i], "close": c, "volume": q["volume"][i]})
        return out, r["meta"]

    import urllib.parse
    syms = {
     "다우":"^DJI","S&P500":"^GSPC","나스닥":"^IXIC","나스닥100":"^NDX","SOX":"^SOX","러셀2000":"^RUT",
     "VIX":"^VIX","미10년물":"^TNX","달러인덱스":"DX-Y.NYB","WTI":"CL=F","브렌트":"BZ=F","원달러":"KRW=X",
     "NVDA":"NVDA","AVGO":"AVGO","MU":"MU","ORCL":"ORCL","UAL":"UAL","CRWV":"CRWV","NBIS":"NBIS","AMD":"AMD",
     "ASML":"ASML","TSM":"TSM","GOOGL":"GOOGL","MSFT":"MSFT","META":"META","AAPL":"AAPL","AMZN":"AMZN","TSLA":"TSLA",
     "PLTR":"PLTR","PANW":"PANW","CRWD":"CRWD","VST":"VST","CEG":"CEG","JPM":"JPM","GS":"GS","CAT":"CAT","LMT":"LMT",
     "XOM":"XOM","CVX":"CVX","HAL":"HAL","JBLU":"JBLU","ALK":"ALK","AAL":"AAL","LUV":"LUV","DAL":"DAL",
     "XLK":"XLK","XLE":"XLE","XLU":"XLU","XLV":"XLV","XLF":"XLF","XLI":"XLI","XLY":"XLY","XLP":"XLP","XLB":"XLB","XLRE":"XLRE","XLC":"XLC",
     "SMH":"SMH","HACK":"HACK","CIBR":"CIBR","IGV":"IGV","GLD":"GLD","JETS":"JETS","SOXL":"SOXL",
     "S":"S","FTNT":"FTNT","IBM":"IBM","T":"T","VZ":"VZ","NEE":"NEE","GEV":"GEV","ETN":"ETN","VRT":"VRT",
     "INTC":"INTC","TXN":"TXN","AMAT":"AMAT","LRCX":"LRCX","KLAC":"KLAC","ARM":"ARM","MRVL":"MRVL","QCOM":"QCOM",
     "005930.KS":"005930.KS","000660.KS":"000660.KS"
    }
    data={}
    for k,v in syms.items():
        try:
            rows, meta = yahoo(v)
            data[k]={"rows":rows,"meta":meta}
        except Exception as e:
            data[k]={"error":str(e)}
        time.sleep(0.15)
    json.dump(data, open("us.json","w"), ensure_ascii=False)

    def naver(code, start="20261101", end="20261213"):
        url=f"https://api.finance.naver.com/siseJson.naver?symbol={code}&requestType=1&startTime={start}&endTime={end}&timeframe=day"
        req=urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0"})
        txt=urllib.request.urlopen(req, timeout=30).read().decode("utf-8","ignore")
        txt=txt.replace("'",'"')
        arr=json.loads(txt)
        rows=[]
        for r in arr[1:]:
            rows.append({"date":str(r[0]),"open":r[1],"high":r[2],"low":r[3],"close":r[4],"volume":r[5]})
        return rows
    k={}
    for name,code in {"KOSPI":"KOSPI","KOSDAQ":"KOSDAQ","삼성전자":"005930","SK하이닉스":"000660","대한항공":"003490","제주항공":"089590","진에어":"272450","티웨이항공":"091810","S-Oil":"010950","SK이노베이션":"096770","GS":"078930","HD현대일렉트릭":"267260","LS일렉트릭":"010120","효성중공업":"298040","삼성SDI":"006400","한화에어로스페이스":"012450","LIG넥스원":"079550","현대로템":"064350","두산에너빌리티":"034020","삼성전기":"009150","NAVER":"035420","카카오":"035720","에코프로비엠":"247540","알테오젠":"196170","HLB":"028300","한미반도체":"042700","이오테크닉스":"039030","원익IPS":"240810","주성엔지니어링":"036930","삼성물산":"028260","KB금융":"105560","신한지주":"055550","현대차":"005380","기아":"000270","POSCO홀딩스":"005490","LG에너지솔루션":"373220","삼성바이오로직스":"207940","셀트리온":"068270","SK텔레콤":"017670","KT":"030200","LG전자":"066570","한국전력":"015760","한화시스템":"272210","현대건설":"000720","대우건설":"047040","금호타이어":"073240","아시아나항공":"020560"}.items():
        try:
            k[name]=naver(code)
        except Exception as e:
            k[name]={"error":str(e)}
        time.sleep(0.2)
    json.dump(k, open("kr.json","w"), ensure_ascii=False)
    return data, k


# --- 차트 ---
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

def closes(key):
    return {r["date"]: r["close"] for r in us[key]["rows"]}

def last_on(key, day, default=None):
    c = closes(key)
    cand = [d for d in c if d <= day]
    return c[max(cand)] if cand else default

BASE_D = "2026-12-04"; LAST_D = "2026-12-11"

def wk(key):
    a = last_on(key, BASE_D); b = last_on(key, LAST_D)
    return (b / a - 1) * 100, a, b

def kr_closes(key):
    return {r["date"]: r["close"] for r in kr[key]}

def kr_wk(key):
    c = kr_closes(key)
    a = c["20261204"]; b = c["20261126"] if "20261126" in c else c["20261211"]
    return (c["20261211"] / a - 1) * 100, a, c["20261211"]

def bar_panel(ax, items, title, xlabel="", width=0.6, fs=10.4, unit="%"):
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
    ax.set_xlim(lo - span * 0.30, hi + span * 0.30)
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
# 그림 1 — 주간 지수·업종·금리/원자재
# ---------------------------------------------------------------------------
def fig1():
    idx = [
        ("다우존스", wk("다우")[0]),
        ("S&P 500", wk("S&P500")[0]),
        ("나스닥100", wk("나스닥100")[0]),
        ("나스닥 종합", wk("나스닥")[0]),
        ("필라델피아 반도체", wk("SOX")[0]),
        ("러셀 2000", wk("러셀2000")[0]),
        ("코스피", -3.38),
        ("코스닥", -0.49),
    ]
    sectors = [
        ("커뮤니케이션(XLC)", wk("XLC")[0]),
        ("부동산(XLRE)", wk("XLRE")[0]),
        ("기술(XLK)", wk("XLK")[0]),
        ("헬스케어(XLV)", wk("XLV")[0]),
        ("필수소비재(XLP)", wk("XLP")[0]),
        ("금융(XLF)", wk("XLF")[0]),
        ("경기소비재(XLY)", wk("XLY")[0]),
        ("산업재(XLI)", wk("XLI")[0]),
        ("소재(XLB)", wk("XLB")[0]),
        ("유틸리티(XLU)", wk("XLU")[0]),
        ("에너지(XLE)", wk("XLE")[0]),
    ]
    sectors.sort(key=lambda x: x[1])
    rates = [
        ("WTI 유가", wk("WTI")[0]),
        ("브렌트유", wk("브렌트")[0]),
        ("달러인덱스", wk("달러인덱스")[0]),
        ("VIX", wk("VIX")[0]),
    ]

    fig = plt.figure(figsize=(13.6, 7.4), dpi=130)
    gs = fig.add_gridspec(1, 3, width_ratios=[1.0, 1.12, 0.86], wspace=0.62,
                          left=0.095, right=0.975, top=0.845, bottom=0.135)
    fig.text(0.095, 0.945, "지난주(12월 7~11일) 한 장 요약 — 지수·업종·금리", fontsize=15.4,
             color=NAVY, fontweight="bold", ha="left")
    fig.text(0.095, 0.905, "12월 4일 종가 → 12월 11일 종가. 국내도 같은 구간. 막대는 주간 등락률.",
             fontsize=9.6, color=MUTED, ha="left")
    ax1 = fig.add_subplot(gs[0]); ax2 = fig.add_subplot(gs[1]); ax3 = fig.add_subplot(gs[2])
    bar_panel(ax1, idx, "지수 — 다우 −3.48%, 코스피 −3.38%", "주간 등락률(%)")
    bar_panel(ax2, sectors, "S&P500 업종 ETF — 오른 곳은 한 곳", "주간 등락률(%)")
    bar_panel(ax3, rates, "금리·달러·유가", "")
    fig.text(0.745, 0.022, "미 10년물 5.02% → 4.88% (−14bp)\n연준 인상에도 유가 급락이 물가 기대를 낮췄습니다",
             fontsize=9.2, color=MUTED, ha="left", va="bottom", linespacing=1.5)
    fig.savefig(os.path.join(OUT, "2026-12-13-week-indices.png"), facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------------------
# 그림 2 — 순환매: 네 갈래 주간 등락 + 정규화 경로
# ---------------------------------------------------------------------------
GROUPS = {
    "반도체": ["AVGO", "MU", "AMD", "NVDA", "TSM"],
    "AI 인프라": ["CRWV", "NBIS", "GEV", "VRT", "CEG"],
    "항공": ["ALK", "UAL", "AAL", "DAL"],
    "에너지": ["HAL", "CVX", "XOM"],
}
LABEL = {"AVGO": "브로드컴", "MU": "마이크론", "AMD": "AMD", "NVDA": "엔비디아", "TSM": "TSMC",
         "CRWV": "코어위브", "NBIS": "네비우스", "GEV": "GE버노바", "VRT": "버티브", "CEG": "컨스텔레이션",
         "ALK": "알래스카항공", "UAL": "유나이티드항공", "AAL": "아메리칸항공", "DAL": "델타항공",
         "HAL": "할리버튼", "CVX": "셰브론", "XOM": "엑슨모빌"}
GCOLOR = {"반도체": "#5b3a86", "AI 인프라": "#b5761a", "항공": "#1f7a6b", "에너지": "#4a6b3a"}

def fig2():
    fig = plt.figure(figsize=(13.4, 7.0), dpi=130)
    gs = fig.add_gridspec(1, 2, width_ratios=[1.15, 1.0], wspace=0.30,
                          left=0.075, right=0.975, top=0.835, bottom=0.105)
    fig.text(0.075, 0.945, "같은 한 주, 네 갈래로 갈라진 돈 — 종목별 주간 등락과 그룹 경로", fontsize=15.2,
             color=NAVY, fontweight="bold", ha="left")
    fig.text(0.075, 0.897, "왼쪽은 12월 4일 → 12월 11일 주간 등락률(야후 파이낸스 일봉). 오른쪽은 12월 4일 종가를 100으로 둔 그룹 동일가중 지수.",
             fontsize=9.5, color=MUTED, ha="left")

    # 왼쪽: 종목별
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
                    fontsize=9.6, color=GCOLOR[g], fontweight="bold")
    ax.set_yticks(ys); ax.set_yticklabels([n for _, n, _ in items], fontsize=9.6, color=INK)
    ax.axvline(0, color="#8b9099", lw=1.0, zorder=4)
    ax.set_xlim(min(v for *_, v in items) - 4.2, max(v for *_, v in items) + 4.2)
    ax.grid(axis="x", color=GRID, lw=0.8, zorder=0); ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#c9c4b9")
    ax.tick_params(axis="x", colors=MUTED, labelsize=8.6)
    ax.tick_params(axis="y", length=0)
    ax.set_xlabel("주간 등락률(%)", fontsize=9, color=MUTED, labelpad=6)
    handles = [plt.Rectangle((0, 0), 1, 1, color=GCOLOR[g]) for g in GROUPS]
    ax.legend(handles, list(GROUPS), loc="lower right", frameon=False, fontsize=10.2, ncol=2)

    # 오른쪽: 그룹 경로 (12/4=100)
    ax2 = fig.add_subplot(gs[1])
    days = ["2026-12-04", "2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11"]
    x = list(range(len(days)))
    for g, tickers in GROUPS.items():
        vals = []
        for d in days:
            rel = [last_on(t, d) / last_on(t, BASE_D) * 100 for t in tickers]
            vals.append(sum(rel) / len(rel))
        ax2.plot(x, vals, color=GCOLOR[g], lw=2.4, marker="o", ms=5, label=g, zorder=3)
        ax2.annotate("%.1f" % vals[-1], xy=(x[-1], vals[-1]), xytext=(7, 0), textcoords="offset points",
                     va="center", fontsize=10, color=GCOLOR[g], fontweight="bold")
    ax2.axhline(100, color="#b9b4a8", lw=1.0, ls=(0, (4, 3)), zorder=1)
    ax2.set_xticks(x)
    ax2.set_xticklabels(["12/4\n(기준)", "12/7\n월", "12/8\n화", "12/9\n수\nFOMC", "12/10\n목", "12/11\n금"], fontsize=9.2, color=MUTED)
    ax2.set_xlim(-0.25, len(days) - 0.55)
    ax2.grid(axis="y", color=GRID, lw=0.8, zorder=0); ax2.set_axisbelow(True)
    for s in ("top", "right"):
        ax2.spines[s].set_visible(False)
    ax2.spines["left"].set_color("#c9c4b9"); ax2.spines["bottom"].set_color("#c9c4b9")
    ax2.tick_params(colors=MUTED, labelsize=8.8)
    ax2.set_ylabel("12월 4일 = 100", fontsize=9, color=MUTED)
    ax2.set_title("그룹 동일가중 지수 — 12/4 = 100", fontsize=12.2, color=NAVY, loc="left", fontweight="bold", pad=10)
    ax2.legend(loc="lower left", frameon=False, fontsize=9.6, ncol=2)
    fig.savefig(os.path.join(OUT, "2026-12-13-week-rotation.png"), facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------------------
# 그림 3 — 닷새 경로: 미국과 국내
# ---------------------------------------------------------------------------
def fig3():
    fig = plt.figure(figsize=(13.2, 6.6), dpi=130)
    gs = fig.add_gridspec(1, 2, width_ratios=[1.18, 1.0], wspace=0.24,
                          left=0.065, right=0.975, top=0.83, bottom=0.14)
    fig.text(0.065, 0.945, "닷새는 버텼고 금요일에 무너졌다 — 하루하루의 경로", fontsize=15.2,
             color=NAVY, fontweight="bold", ha="left")
    fig.text(0.065, 0.895, "12월 4일 종가를 100으로 둔 정규화. 미국은 현지 거래일, 국내는 같은 날짜 기준.",
             fontsize=9.5, color=MUTED, ha="left")

    days = ["2026-12-04", "2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11"]
    x = list(range(len(days)))
    ax = fig.add_subplot(gs[0])
    series = [("다우", "다우", "#3d6b8f"), ("S&P500", "S&P 500", "#1a5fa8"),
              ("나스닥", "나스닥", "#6b3fa0"), ("SOX", "필라델피아 반도체", "#c02b26")]
    for key, label, color in series:
        vals = [last_on(key, d) / last_on(key, BASE_D) * 100 for d in days]
        ax.plot(x, vals, color=color, lw=2.3, marker="o", ms=4.6, label=label, zorder=3)
        ax.annotate("%.1f" % vals[-1], xy=(x[-1], vals[-1]), xytext=(6, 0), textcoords="offset points",
                    va="center", fontsize=9.4, color=color, fontweight="bold")
    ax.axhline(100, color="#b9b4a8", lw=1.0, ls=(0, (4, 3)), zorder=1)
    ax.axvspan(2.55, 3.45, color="#f3ede1", zorder=0)
    ax.axvspan(3.55, 4.45, color="#f7e3e0", zorder=0)
    allv = [last_on(k, d) / last_on(k, BASE_D) * 100 for k, _, _ in series for d in days]
    ax.set_ylim(min(allv) - 1.3, 100.8)
    ax.text(3.0, 100.28, "FOMC 결정", ha="center", fontsize=8.8, color="#8a6d3b")
    ax.text(4.0, 100.28, "엔스케일·CPI", ha="center", fontsize=8.8, color="#a0524d")
    ax.set_xticks(x)
    ax.set_xticklabels(["12/4\n기준", "12/7\n월", "12/8\n화", "12/9\n수", "12/10\n목", "12/11\n금"], fontsize=9.2, color=MUTED)
    ax.set_xlim(-0.25, len(days) - 0.55)
    ax.grid(axis="y", color=GRID, lw=0.8, zorder=0); ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color("#c9c4b9"); ax.spines["bottom"].set_color("#c9c4b9")
    ax.tick_params(colors=MUTED, labelsize=8.8)
    ax.set_ylabel("12월 4일 = 100", fontsize=9, color=MUTED)
    ax.set_title("미국 — 금요일 하루가 한 주를 지웠다", fontsize=12.2, color=NAVY, loc="left", fontweight="bold", pad=10)
    ax.legend(loc="lower left", frameon=False, fontsize=9.4, ncol=2)

    # 국내 일별 막대
    ax2 = fig.add_subplot(gs[1])
    kdays = ["20261207", "20261208", "20261209", "20261210", "20261211"]
    kospi = kr_closes("KOSPI"); kosdaq = kr_closes("KOSDAQ")
    def chg(series, d, prev):
        return (series[d] / series[prev] - 1) * 100
    kp = []
    prev = "20261204"
    for d in kdays:
        kp.append(chg(kospi, d, prev)); prev = d
    kq = []
    prev = "20261204"
    for d in kdays:
        kq.append(chg(kosdaq, d, prev)); prev = d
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
    ax2.set_xticklabels(["12/7\n월", "12/8\n화", "12/9\n수", "12/10\n목\n(만기)", "12/11\n금"], fontsize=9.2, color=MUTED)
    ax2.set_ylim(min(kp + kq) - 1.8, max(kp + kq) + 1.6)
    ax2.grid(axis="y", color=GRID, lw=0.8, zorder=0); ax2.set_axisbelow(True)
    for s in ("top", "right"):
        ax2.spines[s].set_visible(False)
    ax2.spines["left"].set_color("#c9c4b9"); ax2.spines["bottom"].set_color("#c9c4b9")
    ax2.tick_params(colors=MUTED, labelsize=8.8)
    ax2.set_title("국내 — 금요일 5.36%가 닷새를 지웠다", fontsize=12.2, color=NAVY, loc="left", fontweight="bold", pad=10)
    ax2.legend(loc="upper left", frameon=False, fontsize=9.4)
    ax2.text(0.02, -0.155, "주간: 코스피 5,241.55 → 5,064.32 (−3.38%) · 코스닥 711.39 → 707.88 (−0.49%)",
             transform=ax2.transAxes, fontsize=8.8, color=MUTED)
    fig.savefig(os.path.join(OUT, "2026-12-13-week-path.png"), facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------------------
# 그림 4 — 다음 주 일정 보드
# ---------------------------------------------------------------------------
def fig4():
    cols = [
        ("12/14 월", "미국 주요 지표 없음", [
            ("G20 정상회의 개막", "마이애미 · 14~15일"),
            ("미·중 정상회담 · 만찬", "현지 15일 밤 → 한국 16일 오전"),
            ("오라클 실적", "현지 14일 장 마감 뒤 → 15일 새벽"),
            ("국내 개장", "코스피 5,000선 · 외국인 7일째"),
        ]),
        ("12/15 화", "미국 11월 PPI · 중국 지표", [
            ("오라클 콘퍼런스", "07:00 · 수주잔고·FCF·자금조달"),
            ("중국 11월 산업생산·소매판매", "11:00"),
            ("미국 11월 PPI", "22:30 · 예상 전년 +5.8%"),
            ("한국은행 수출입물가", "11월분 · 15일"),
        ]),
        ("12/16 수", "미국 11월 소매판매", [
            ("한국 11월 고용동향", "오전"),
            ("미국 11월 소매판매", "22:30 · 예상 전월비 0.0%"),
            ("미국 산업생산", "23:15"),
            ("S&P글로벌 PMI 예비치", "23:45"),
        ]),
        ("12/17 목", "ECB·영란은행 · 러트닉", [
            ("영란은행 금리 결정", "21:00"),
            ("ECB 금리 결정", "22:15"),
            ("미국 주택착공·필라델피아 연준", "22:30"),
            ("러트닉 상무장관 청문회", "대중 수출통제"),
        ]),
        ("12/18 금", "마이크론 · 일본은행 · 만기", [
            ("마이크론 1분기 실적", "06:30 · 매출 615억±15억 달러"),
            ("일본은행 금리 결정", "발표 시각 미정"),
            ("미국 쿼드러플 위칭", "선물·옵션 동시 만기"),
            ("S&P500 리밸런스", "장 마감 뒤 적용"),
        ]),
    ]
    fig = plt.figure(figsize=(14.2, 6.9), dpi=130)
    fig.text(0.035, 0.945, "다음 주(12월 14~18일) 일정 — AI 자금줄에 답하는 나흘", fontsize=15.4,
             color=NAVY, fontweight="bold", ha="left")
    fig.text(0.035, 0.898, "모두 한국 시간. 출처: 각 사 IR·미 노동통계국·인구조사국·ECB·영란은행·일본은행 일정, CNBC·아주경제 주간 전망.",
             fontsize=9.2, color=MUTED, ha="left")
    ax = fig.add_axes([0.035, 0.045, 0.93, 0.80]); ax.set_xlim(0, 5); ax.set_ylim(0, 10); ax.axis("off")
    for i, (day, sub, items) in enumerate(cols):
        x0 = i
        ax.add_patch(FancyBboxPatch((x0 + 0.035, 8.55), 0.93, 1.05, boxstyle="round,pad=0.012,rounding_size=0.04",
                                    facecolor=NAVY, edgecolor="none"))
        ax.text(x0 + 0.5, 9.33, day, ha="center", va="center", fontsize=13.2, color="white", fontweight="bold")
        ax.text(x0 + 0.5, 8.83, sub, ha="center", va="center", fontsize=8.9, color="#d8e2ec")
        for j, (title, note) in enumerate(items):
            y = 7.55 - j * 1.72
            ax.add_patch(FancyBboxPatch((x0 + 0.035, y - 0.72), 0.93, 1.42,
                                        boxstyle="round,pad=0.012,rounding_size=0.05",
                                        facecolor="#f7f4ec", edgecolor="#e3ddd0"))
            ax.text(x0 + 0.11, y + 0.36, title, fontsize=9.5, color=INK, fontweight="bold", va="center")
            ax.text(x0 + 0.11, y - 0.16, note, fontsize=8.4, color=MUTED, va="center", wrap=True)
    fig.savefig(os.path.join(OUT, "2026-12-13-week-calendar.png"), facecolor="white")
    plt.close(fig)




def draw_all():
    fig1(); fig2(); fig3(); fig4()
    print("charts done")


if __name__ == "__main__":
    if "--refetch" in sys.argv or not (os.path.exists(US_PATH) and os.path.exists(KR_PATH)):
        us, kr = fetch_all()
        json.dump(us, open(US_PATH, "w"), ensure_ascii=False)
        json.dump(kr, open(KR_PATH, "w"), ensure_ascii=False)
    draw_all()

