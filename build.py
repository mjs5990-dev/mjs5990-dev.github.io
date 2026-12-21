#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
수급맥 정적 사이트 빌더

content/*.md  ->  index.html, posts/*.html, category/*.html,
                  about.html, privacy.html, 404.html, sitemap.xml,
                  robots.txt, feed.xml
data/market_snapshot.json -> 메인 상단 시장 스냅샷 카드

외부 라이브러리 없이 파이썬 표준 라이브러리만 사용합니다.
사용법:  python3 build.py
"""

import html
import json
import os
import re
import shutil
import unicodedata
from datetime import date, datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
CONTENT_DIR = os.path.join(ROOT, "content")
STATIC_DIR = os.path.join(ROOT, "static")
SNAPSHOT_PATH = os.path.join(ROOT, "data", "market_snapshot.json")

SITE = {
    "name": "수급맥",
    "latin": "SUGEUP MAEK",
    "tagline": "공시와 공개 데이터로 시장을 정리하는 리서치 아카이브",
    "description": (
        "수급맥은 장전·장중·장후 시황과 급등주 수급·지지·저항, 공시·실적을 매일 기록하는 "
        "주식 리서치 아카이브입니다. (정보 제공 목적)"
    ),
    "base_url": "https://mjs5990-dev.github.io",
    "editor": "수급맥 편집실",
    "repo": "https://github.com/mjs5990-dev/mjs5990-dev.github.io",
    "since": "2026",
}

DISCLAIMER = (
    "본 사이트(수급맥)의 모든 자료는 공시·뉴스·공개 데이터를 바탕으로 정리한 정보 제공 목적의 "
    "리서치 노트이며, 특정 종목의 매수·매도를 권유하거나 투자 자문을 제공하지 않습니다. "
    "투자의 최종 판단과 책임은 투자자 본인에게 있습니다."
)

AI_NOTE = (
    "이 사이트의 글은 AI 도구를 활용해 공시·뉴스·공개 데이터를 수집·정리하고, "
    "운영자가 검수해 발행합니다."
)

YOUTUBE_URL = "https://www.youtube.com/@bankers-eye"

EBOOK = {
    "name": "코딩없이 ChatGPT로 키움 조건검색기 2종 전자책",
    "label": "전자책",
    "headline": "직접 키움 검색기를 만들고 싶다면?",
    "blurb": (
        "코딩을 몰라도 ChatGPT에 프롬프트를 붙여넣는 것만으로 키움 조건검색기와 "
        "종가배팅 스캐너 2종을 만드는 43쪽 PDF 가이드입니다."
    ),
    "meta": "A4 43쪽 PDF · 프롬프트 모음·예제 CSV 포함 · 25,000원",
    "price": "25,000원",
    "url": "https://kmong.com/gig/892698",
}

CATEGORIES = [
    {
        "key": "market",
        "name": "시장 동향",
        "short": "증시·금리·유가·환율 흐름 정리",
        "desc": "국내외 주요 지수, 금리, 유가, 환율을 마감 수치와 함께 정리합니다. 지표 발표 일정과 다음 이벤트를 함께 기록합니다. 장후 평가와 주간 결산이 이 섹션에 쌓이며, 하루의 등락보다 주 단위 흐름과 이벤트 전후의 변화를 같은 기준으로 비교할 수 있게 정리합니다.",
    },
    {
        "key": "intraday",
        "name": "장중 시황",
        "short": "장중 수급·특징주·테마 흐름",
        "desc": "개장 전 점검과 장중 수급·특징주·테마 흐름을 시간대별로 정리합니다. 상한가·급등 종목의 가격 구조와 거래대금, 오늘 확인할 지표를 함께 기록합니다. 장중 수치는 잠정치라 기준 시각과 출처를 글마다 명시하고, 마감 후 확정 수치는 장후 평가에서 다시 기록합니다.",
    },
    {
        "key": "stock",
        "name": "종목 리서치",
        "short": "사업 구조·실적·수주 공시 정리",
        "desc": "상장사의 사업 구조와 분기 실적, 수주·계약 공시 등 공개된 자료를 같은 기준으로 정리합니다. 공시 원문과 회사 발표를 구분해 표기하고, 잠정치와 확정치를 나눠 적으며, 목표주가나 매매 의견은 담지 않습니다.",
    },
    {
        "key": "macro",
        "name": "산업·매크로",
        "short": "산업 데이터와 거시 지표",
        "desc": "산업별 수출입·생산 데이터와 주요 거시 지표를 공개 통계 기준으로 정리합니다. 통계의 발표 기관과 기준 기간, 전년 대비와 전월 대비를 구분해 적고, 국내 상장사 실적과의 연결은 확인된 범위에서만 기록합니다.",
    },
    {
        "key": "oversold",
        "name": "과대낙폭 분석",
        "short": "급락 종목의 낙폭 원인과 가격 구조",
        "desc": "거래일마다 크게 밀린 종목을 골라 낙폭의 원인(공시·수급·지수 동반)을 구분하고, 거래대금과 투자자별 수급, 지지·저항 가격대를 공개 데이터로 정리합니다. 반등을 전망하는 글이 아니라, 왜 밀렸는지를 기록해 다음에 같은 패턴이 나올 때 비교할 수 있게 하는 아카이브입니다.",
    },
]
CAT_BY_KEY = {c["key"]: c for c in CATEGORIES}

MONTHS = None


# ---------------------------------------------------------------------------
# 작은 유틸
# ---------------------------------------------------------------------------

def read(path):
    # utf-8-sig: BOM 이 섞여 들어와도 첫 글자가 깨지지 않게 한다.
    # U+FFFD(�)는 인코딩이 이미 깨진 자리라, 화면에 그대로 내보내지 않고 제거한다.
    with open(path, "r", encoding="utf-8-sig", errors="replace") as f:
        return f.read().replace("\ufffd", "")


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text.replace("\ufffd", ""))


def esc(text):
    return html.escape(text, quote=False)


def strip_tags(text):
    return re.sub(r"<[^>]+>", "", text)


def slugify(text):
    text = unicodedata.normalize("NFKC", text).lower()
    text = re.sub(r"[^0-9a-z가-힣\- ]", "", text)
    text = re.sub(r"\s+", "-", text.strip())
    return text or "section"


def date_only(iso):
    """'2026-12-03 16:00' 처럼 시각이 붙은 값에서 날짜만 떼어낸다."""
    return (iso or "").strip()[:10]


META_DESC_LIMIT = 80  # 네이버 서치어드바이저 권장: 페이지 설명 80자 이내


def clip_meta(text, limit=META_DESC_LIMIT):
    """검색엔진·SNS 설명문이 limit자를 넘지 않도록 자른다.

    limit 안에 문장이 끝나는 지점(마침표·물음표·느낌표)이 있으면 거기서 끊고,
    없으면 공백에서 끊은 뒤 말줄임표를 붙인다."""
    text = re.sub(r"\s+", " ", (text or "")).strip()
    if len(text) <= limit:
        return text
    window = text[:limit]
    # 문장이 끝나는 지점(마침표·물음표·느낌표 뒤에 공백이나 끝) 중 가장 뒤쪽
    ends = [m.end() for m in re.finditer(r"[.!?](?= |$)", window)]
    if ends and ends[-1] >= limit // 3:
        return window[: ends[-1]].strip()
    # 문장 경계가 없으면 어절 단위로 끊고 말줄임표를 붙인다.
    cut = window.rfind(" ")
    if cut < limit // 2:
        cut = limit - 1
    head = window[:cut].rstrip(" ,·ㆍ")
    trimmed = re.sub(r"(에|은|는|을|를|의|와|과|로|으로|며|고)$", "", head)
    return (trimmed if len(trimmed) >= limit // 2 else head) + "…"


def fmt_date(iso):
    d = datetime.strptime(date_only(iso), "%Y-%m-%d").date()
    tail = (iso or "").strip()[10:].strip()
    if tail:
        return "%d년 %d월 %d일 %s" % (d.year, d.month, d.day, tail)
    return "%d년 %d월 %d일" % (d.year, d.month, d.day)


def fmt_date_short(iso):
    d = datetime.strptime(date_only(iso), "%Y-%m-%d").date()
    return "%d.%02d.%02d" % (d.year, d.month, d.day)


# ---------------------------------------------------------------------------
# 최소 마크다운 변환기
#   지원: 제목(#~####), 문단, 굵게/기울임/인라인코드/링크, 목록, 인용,
#         표(| ... |), 구분선, 코드블록
# ---------------------------------------------------------------------------

BLOCK_PREFIX = ("#", "|", ">", "```")
REL_IMAGE = "{{rel}}"


def _is_block_start(lines, i):
    s = lines[i].strip()
    if not s:
        return True
    if s.startswith(BLOCK_PREFIX):
        return True
    if s.startswith("!["):
        return True
    if re.match(r"^(-{3,}|\*{3,})$", s):
        return True
    if re.match(r"^[-*]\s", s):
        return True
    if re.match(r"^\d+\.\s", s):
        return True
    return False


def inline(text):
    """이미 escape 된 텍스트에 인라인 서식을 적용한다."""
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(
        r"!\[([^\]]*)\]\(([^)\s]+)\)",
        r'<img src="\2" alt="\1" loading="lazy">',
        text,
    )
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<em>\1</em>", text)
    text = re.sub(
        r"\[([^\]]+)\]\(([^)\s]+)\)",
        r'<a href="\2" target="_blank" rel="noopener">\1</a>',
        text,
    )
    return text


def _parse_table(lines, i):
    header = [c.strip() for c in lines[i].strip().strip("|").split("|")]
    i += 2
    rows = []
    while i < len(lines) and lines[i].strip().startswith("|"):
        rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
        i += 1

    parts = ['<div class="table-wrap" role="region" aria-label="표" tabindex="0"><table>', "<thead><tr>"]
    for cell in header:
        parts.append("<th>%s</th>" % inline(esc(cell)))
    parts.append("</tr></thead><tbody>")
    for row in rows:
        parts.append("<tr>")
        for cell in row:
            parts.append("<td>%s</td>" % inline(esc(cell)))
        parts.append("</tr>")
    parts.append("</tbody></table></div>")
    return "".join(parts), i


# ---------------------------------------------------------------------------
# 인라인 SVG 차트 (```chart 블록의 JSON -> SVG)
#   외부 라이브러리 없이 순수 SVG. 색은 CSS 변수(--up 빨강/--down 파랑 등)를
#   써서 라이트·다크 모두 가독성을 유지한다. 사용법은 README "차트 넣기" 참고.
#   종류: bar(막대) · line(라인) · heatmap(업종 타일) · breadth(시장 폭)
# ---------------------------------------------------------------------------

CHART_W = 680
CHART_FONT = "inherit"


def _num(v, default=0.0):
    try:
        return float(str(v).replace(",", "").replace("−", "-").replace("+", ""))
    except (TypeError, ValueError):
        return default


def _fmt_val(v, unit="", decimals=None):
    if decimals is None:
        decimals = 0 if float(v) == int(v) else 2
    sign = "+" if v > 0 else ("−" if v < 0 else "")
    return "%s%s%s" % (sign, format(abs(v), ",.%df" % decimals), unit)


def _chart_wrap(spec, svg, height):
    title = esc(spec.get("title", ""))
    as_of = esc(spec.get("as_of", ""))
    note = esc(spec.get("note", ""))
    head = ""
    if title or as_of:
        head = '<figcaption class="chart-head"><span class="chart-title">%s</span>%s</figcaption>' % (
            title,
            '<span class="chart-asof">%s</span>' % as_of if as_of else "",
        )
    foot = '<p class="chart-note">%s</p>' % note if note else ""
    label = esc((spec.get("title") or "차트") + ((" " + spec["as_of"]) if spec.get("as_of") else ""))
    return (
        '<figure class="chart chart-%s" role="img" aria-label="%s">%s'
        '<svg viewBox="0 0 %d %d" width="100%%" role="presentation" '
        'font-family="%s">%s</svg>%s</figure>'
        % (esc(spec.get("type", "")), label, head, CHART_W, height, CHART_FONT, svg, foot)
    )


def _text_w(text, size=17, bold=False):
    """SVG 텍스트 폭 추정(px). 한글은 전각, 숫자·기호는 반각으로 본다."""
    w = 0.0
    for ch in str(text):
        if ord(ch) >= 0x1100:  # 한글·전각
            w += size
        elif ch == " ":
            w += size * 0.3
        elif ch == "%":
            w += size * 0.9
        else:
            w += size * 0.58
    return w * (1.06 if bold else 1.0)


def _chart_bar(spec):
    data = spec.get("data") or []
    unit = spec.get("unit", "")
    decimals = spec.get("decimals")
    row_h, bar_h, pad = 44, 26, 8
    height = pad * 2 + row_h * max(len(data), 1)
    vals = [_num(d.get("value")) for d in data] or [0]
    lo, hi = min(min(vals), 0), max(max(vals), 0)
    span = (hi - lo) or 1
    # 카테고리 라벨 열 폭은 실제 라벨 길이에 맞추고,
    # 값 라벨이 막대 바깥에 들어갈 공간을 양쪽(음수=왼쪽, 양수=오른쪽)에 예약한다.
    # (예전에는 왼쪽 공간을 예약하지 않아 음수 값 라벨이 카테고리 라벨과 겹쳤다)
    cat_w = max([_text_w(d.get("label", "")) for d in data] + [40]) + 14
    if spec.get("label_width"):
        cat_w = max(cat_w, int(spec["label_width"]))
    val_w = max(
        [_text_w(d.get("value_label") or _fmt_val(_num(d.get("value")), unit, decimals), bold=True)
         for d in data] + [40]
    ) + 20
    x0 = cat_w + (val_w if lo < 0 else 0)
    x1 = CHART_W - (val_w if hi > 0 else 8)
    if x1 - x0 < 120:  # 라벨이 아주 길면 플롯 최소 폭을 지키며 양쪽을 줄인다
        x0, x1 = cat_w + 60, CHART_W - 60
    zero_x = x0 + (0 - lo) / span * (x1 - x0)
    parts = []
    if lo < 0 < hi:
        parts.append(
            '<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="var(--line-2)" stroke-width="1.5"/>'
            % (zero_x, pad - 2, zero_x, height - pad + 2)
        )
    for i, d in enumerate(data):
        v = _num(d.get("value"))
        y = pad + i * row_h + (row_h - bar_h) / 2
        vx = x0 + (v - lo) / span * (x1 - x0)
        bx, bw = min(zero_x, vx), max(abs(vx - zero_x), 2)
        color = d.get("color") or ("var(--up)" if v > 0 else "var(--down)" if v < 0 else "var(--ink-3)")
        val_text = d.get("value_label") or _fmt_val(v, unit, decimals)
        parts.append(
            '<text x="%.1f" y="%.1f" text-anchor="end" font-size="17" fill="var(--ink)">%s</text>'
            % (cat_w - 12, y + bar_h / 2 + 6, esc(d.get("label", "")))
        )
        parts.append(
            '<rect x="%.1f" y="%.1f" width="%.1f" height="%d" rx="5" fill="%s"/>'
            % (bx, y, bw, bar_h, esc(color))
        )
        # 값 라벨: 항상 막대 끝 바깥쪽 (양수=오른쪽, 음수=왼쪽).
        # 양쪽에 val_w만큼 예약해 뒀으므로 카테고리 라벨·차트 경계와 겹치지 않는다.
        if v >= 0:
            tx, anchor, fill = vx + 9, "start", "var(--up-deep)"
        else:
            tx, anchor, fill = vx - 9, "end", "var(--down-deep)"
        parts.append(
            '<text x="%.1f" y="%.1f" text-anchor="%s" font-size="17" font-weight="700" fill="%s">%s</text>'
            % (tx, y + bar_h / 2 + 6, anchor, fill, esc(val_text))
        )
        if d.get("note"):
            parts.append(
                '<text x="%.1f" y="%.1f" font-size="13.5" fill="var(--ink-3)">%s</text>'
                % (cat_w, y + bar_h + 15, esc(d["note"]))
            )
    return _chart_wrap(spec, "".join(parts), height)


def _chart_line(spec):
    series = spec.get("series") or []
    unit = spec.get("unit", "")
    decimals = spec.get("decimals", 2)
    labels = spec.get("labels") or []
    height, top, bottom = 320, 34, 44
    # 오른쪽 끝값 라벨 공간은 실제 라벨 길이에 맞춰 예약 (잘림 방지)
    end_w = 128
    for s in series:
        pts = s.get("points") or s.get("values") or []
        if pts:
            last = pts[-1]
            lv = _num(last[1] if isinstance(last, (list, tuple)) else
                      last.get("value") if isinstance(last, dict) else last)
            lab = s.get("end_label") or (
                "%s %s" % (s.get("name", ""), format(lv, ",.%df" % decimals) + unit)
            ).strip()
            end_w = max(end_w, _text_w(lab, 16.5, bold=True) + 24)
    left, right = 14, CHART_W - end_w
    all_vals = []
    norm = []
    for s in series:
        pts = s.get("points") or s.get("values") or []
        vals, labs = [], []
        for p in pts:
            if isinstance(p, (list, tuple)):
                labs.append(str(p[0])); vals.append(_num(p[1]))
            elif isinstance(p, dict):
                labs.append(str(p.get("label", ""))); vals.append(_num(p.get("value")))
            else:
                vals.append(_num(p))
        if labs and not labels:
            labels = labs
        norm.append((s, vals))
        all_vals += vals
    if spec.get("baseline") is not None:
        all_vals.append(_num(spec["baseline"]))
    if not all_vals:
        return _chart_wrap(spec, "", height)
    lo, hi = min(all_vals), max(all_vals)
    pad_v = (hi - lo) * 0.12 or 1
    lo, hi = lo - pad_v, hi + pad_v
    plot_h = height - top - bottom
    colors = ["var(--accent-2)", "var(--gold)", "var(--accent)", "var(--up)"]

    def X(i, n):
        return left + (i / max(n - 1, 1)) * (right - left)

    def Y(v):
        return top + (hi - v) / (hi - lo) * plot_h

    parts = []
    if spec.get("baseline") is not None:
        by = Y(_num(spec["baseline"]))
        parts.append(
            '<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="var(--ink-3)" '
            'stroke-width="1.5" stroke-dasharray="6 5"/>' % (left, by, right, by)
        )
        if spec.get("baseline_label"):
            parts.append(
                '<text x="%d" y="%.1f" font-size="14" fill="var(--ink-3)">%s</text>'
                % (left + 2, by - 7, esc(spec["baseline_label"]))
            )
    # 고점·저점 눈금
    for v in (max(all_vals), min(all_vals)):
        parts.append(
            '<text x="%d" y="%.1f" font-size="14" fill="var(--ink-3)">%s</text>'
            % (left + 2, Y(v) - 8 if v == max(all_vals) else Y(v) + 20,
               esc(format(v, ",.%df" % decimals) + unit))
        )
    for si, (s, vals) in enumerate(norm):
        if not vals:
            continue
        color = s.get("color") or colors[si % len(colors)]
        pts = " ".join("%.1f,%.1f" % (X(i, len(vals)), Y(v)) for i, v in enumerate(vals))
        if len(norm) == 1 and spec.get("area", True):
            parts.append(
                '<polygon points="%s %.1f,%d %.1f,%d" fill="%s" fill-opacity="0.13"/>'
                % (pts, X(len(vals) - 1, len(vals)), height - bottom, X(0, len(vals)), height - bottom, esc(color))
            )
        parts.append(
            '<polyline points="%s" fill="none" stroke="%s" stroke-width="3" '
            'stroke-linejoin="round" stroke-linecap="round"/>' % (pts, esc(color))
        )
        for i, v in enumerate(vals):
            if v in (max(vals), min(vals)) or i in (0, len(vals) - 1):
                parts.append(
                    '<circle cx="%.1f" cy="%.1f" r="4.5" fill="%s"/>' % (X(i, len(vals)), Y(v), esc(color))
                )
        end_label = s.get("end_label") or (
            "%s %s" % (s.get("name", ""), format(vals[-1], ",.%df" % decimals) + unit)
        ).strip()
        parts.append(
            '<text x="%.1f" y="%.1f" font-size="16.5" font-weight="700" fill="%s">%s</text>'
            % (right + 12, Y(vals[-1]) + 6, esc(color), esc(end_label))
        )
    if labels:
        n = len(labels)
        step = max(1, (n + 5) // 6)
        for i, lab in enumerate(labels):
            if i % step and i != n - 1:
                continue
            anchor = "start" if i == 0 else "end" if i == n - 1 else "middle"
            parts.append(
                '<text x="%.1f" y="%d" text-anchor="%s" font-size="14.5" fill="var(--ink-3)">%s</text>'
                % (X(i, n), height - 14, anchor, esc(lab))
            )
    return _chart_wrap(spec, "".join(parts), height)


def _chart_heatmap(spec):
    data = spec.get("data") or []
    unit = spec.get("unit", "%")
    decimals = spec.get("decimals", 2)
    cols = int(spec.get("cols", 4))
    gap, tile_h = 8, 86
    rows = (len(data) + cols - 1) // cols or 1
    height = rows * tile_h + (rows - 1) * gap
    tile_w = (CHART_W - gap * (cols - 1)) / cols
    max_abs = max([abs(_num(d.get("value"))) for d in data] + [1])
    parts = []
    for i, d in enumerate(data):
        v = _num(d.get("value"))
        x = (i % cols) * (tile_w + gap)
        y = (i // cols) * (tile_h + gap)
        opacity = 0.14 + 0.76 * min(abs(v) / max_abs, 1)
        color = "var(--up)" if v > 0 else "var(--down)" if v < 0 else "var(--ink-3)"
        strong = opacity > 0.55
        ink = "#fff" if strong else "var(--ink)"
        sub_ink = "rgba(255,255,255,.85)" if strong else "var(--ink-3)"
        parts.append(
            '<rect x="%.1f" y="%.1f" width="%.1f" height="%d" rx="10" fill="%s" fill-opacity="%.2f"/>'
            % (x, y, tile_w, tile_h, color, opacity)
        )
        # 타일보다 긴 라벨은 글자를 줄여 타일 밖으로 넘치지 않게 한다
        lab, vlab = d.get("label", ""), d.get("value_label") or _fmt_val(v, unit, decimals)
        lab_fs = min(16, 16 * (tile_w - 12) / max(_text_w(lab, 16, bold=True), 1))
        val_fs = min(21, 21 * (tile_w - 12) / max(_text_w(vlab, 21, bold=True), 1))
        parts.append(
            '<text x="%.1f" y="%.1f" text-anchor="middle" font-size="%.1f" font-weight="600" fill="%s">%s</text>'
            % (x + tile_w / 2, y + 32, lab_fs, ink, esc(lab))
        )
        parts.append(
            '<text x="%.1f" y="%.1f" text-anchor="middle" font-size="%.1f" font-weight="800" fill="%s">%s</text>'
            % (x + tile_w / 2, y + 60, val_fs, ink, esc(vlab))
        )
        if d.get("sub"):
            parts.append(
                '<text x="%.1f" y="%.1f" text-anchor="middle" font-size="13" fill="%s">%s</text>'
                % (x + tile_w / 2, y + 78, sub_ink, esc(d["sub"]))
            )
    return _chart_wrap(spec, "".join(parts), height)


def _chart_breadth(spec):
    rows = spec.get("rows") or spec.get("data") or []
    row_h, bar_h, pad = 76, 34, 6
    height = pad * 2 + row_h * max(len(rows), 1)
    parts = []
    for i, r in enumerate(rows):
        up, flat, down = _num(r.get("up")), _num(r.get("flat")), _num(r.get("down"))
        total = up + flat + down or 1
        y = pad + i * row_h
        parts.append(
            '<text x="0" y="%.1f" font-size="17" font-weight="700" fill="var(--ink)">%s</text>'
            % (y + 20, esc(r.get("label", "")))
        )
        # 행 라벨과 겹칠 만큼 긴 note는 생략 (겹쳐 읽을 수 없는 것보다 낫다)
        if r.get("note") and _text_w(r.get("label", ""), 17, bold=True) + 16 + _text_w(r["note"], 14.5) <= CHART_W:
            parts.append(
                '<text x="%d" y="%.1f" text-anchor="end" font-size="14.5" fill="var(--ink-3)">%s</text>'
                % (CHART_W, y + 20, esc(r["note"]))
            )
        by = y + 30
        x = 0.0
        segs = [
            (up, "var(--up)", "상승 %s" % format(int(up), ",")),
            (flat, "var(--ink-3)", "보합 %s" % format(int(flat), ",")),
            (down, "var(--down)", "하락 %s" % format(int(down), ",")),
        ]
        for j, (v, color, text) in enumerate(segs):
            w = v / total * CHART_W
            if w > 0:
                rx = 7 if j in (0, 2) else 0
                parts.append(
                    '<rect x="%.1f" y="%.1f" width="%.1f" height="%d" rx="%d" fill="%s" fill-opacity="%s"/>'
                    % (x, by, max(w - 2, 0), bar_h, rx, color, "0.45" if j == 1 else "0.92")
                )
                if w > _text_w(text, 16, bold=True) + 14:
                    parts.append(
                        '<text x="%.1f" y="%.1f" text-anchor="middle" font-size="16" '
                        'font-weight="700" fill="#fff">%s</text>'
                        % (x + w / 2, by + bar_h / 2 + 6, esc(text))
                    )
            x += w
    return _chart_wrap(spec, "".join(parts), height)


CHART_RENDERERS = {
    "bar": _chart_bar,
    "line": _chart_line,
    "heatmap": _chart_heatmap,
    "breadth": _chart_breadth,
}


def chart_html(spec):
    """차트 스펙 dict -> figure HTML. 잘못된 스펙은 경고와 함께 원문을 남긴다."""
    renderer = CHART_RENDERERS.get((spec or {}).get("type", ""))
    if not renderer:
        print("경고: 알 수 없는 차트 종류 %r" % (spec or {}).get("type"))
        return '<pre><code>%s</code></pre>' % esc(json.dumps(spec, ensure_ascii=False, indent=1))
    return renderer(spec)


def chart_block_html(raw):
    try:
        spec = json.loads(raw)
    except ValueError as e:
        print("경고: chart 블록 JSON 파싱 실패: %s" % e)
        return '<pre><code>%s</code></pre>' % esc(raw)
    return chart_html(spec)


def md_to_html(md):
    lines = md.split("\n")
    out = []
    i, n = 0, len(lines)
    while i < n:
        raw = lines[i]
        s = raw.strip()
        if not s:
            i += 1
            continue

        # 코드블록 (```chart 는 JSON 스펙을 인라인 SVG 차트로 렌더링)
        if s.startswith("```"):
            lang = s[3:].strip().lower()
            i += 1
            buf = []
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1
            if lang in ("chart", "chart-json"):
                out.append(chart_block_html("\n".join(buf)))
            else:
                out.append("<pre><code>%s</code></pre>" % "\n".join(esc(b) for b in buf))
            continue

        # 이미지 (한 줄짜리 ![설명](경로) → 캡션 포함 figure)
        m = re.match(r"^!\[([^\]]*)\]\(([^)\s]+)\)$", s)
        if m:
            alt = esc(m.group(1).strip())
            src = esc(m.group(2))
            if not src.startswith(("http://", "https://", "/")):
                src = REL_IMAGE + src.lstrip("./")
            caption = "<figcaption>%s</figcaption>" % inline(alt) if alt else ""
            label = esc("이미지 크게 보기" + (": " + m.group(1).strip() if m.group(1).strip() else ""))
            out.append(
                '<figure class="post-figure"><a class="post-figure-link" href="%s" '
                'target="_blank" rel="noopener" data-lightbox aria-label="%s"><img src="%s" alt="%s" loading="lazy">'
                '<span class="figure-zoom" aria-hidden="true">확대</span></a>%s</figure>'
                % (src, label, src, alt, caption)
            )
            i += 1
            continue

        # 제목
        m = re.match(r"^(#{1,6})\s+(.*)$", s)
        if m:
            level = len(m.group(1))
            text = inline(esc(m.group(2).strip()))
            out.append('<h%d id="%s">%s</h%d>' % (level, slugify(strip_tags(text)), text, level))
            i += 1
            continue

        # 구분선
        if re.match(r"^(-{3,}|\*{3,})$", s):
            out.append("<hr>")
            i += 1
            continue

        # 표
        if s.startswith("|") and i + 1 < n and re.match(r"^\|?[\s:\-\|]+\|?$", lines[i + 1].strip()):
            table, i = _parse_table(lines, i)
            out.append(table)
            continue

        # 인용
        if s.startswith(">"):
            buf = []
            while i < n and lines[i].strip().startswith(">"):
                buf.append(inline(esc(lines[i].strip().lstrip(">").strip())))
                i += 1
            out.append("<blockquote><p>%s</p></blockquote>" % " ".join(buf))
            continue

        # 목록
        if re.match(r"^[-*]\s+", s):
            items = []
            while i < n and re.match(r"^[-*]\s+", lines[i].strip()):
                items.append("<li>%s</li>" % inline(esc(re.sub(r"^[-*]\s+", "", lines[i].strip()))))
                i += 1
            out.append("<ul>%s</ul>" % "".join(items))
            continue

        if re.match(r"^\d+\.\s+", s):
            items = []
            while i < n and re.match(r"^\d+\.\s+", lines[i].strip()):
                items.append("<li>%s</li>" % inline(esc(re.sub(r"^\d+\.\s+", "", lines[i].strip()))))
                i += 1
            out.append("<ol>%s</ol>" % "".join(items))
            continue

        # 문단
        buf = []
        while i < n and not _is_block_start(lines, i):
            buf.append(lines[i].strip())
            i += 1
        if not buf:
            buf = [s]
            i += 1
        para = " ".join(buf)
        cls = ' class="table-caption"' if re.match(r"^(표|그림)\s*\d*[.:)]", para) else ""
        out.append("<p%s>%s</p>" % (cls, inline(esc(para))))

    return "\n".join(out)


# ---------------------------------------------------------------------------
# 콘텐츠 로딩
# ---------------------------------------------------------------------------

def parse_front_matter(text):
    meta = {}
    body = text
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
    if m:
        for line in m.group(1).split("\n"):
            if ":" not in line:
                continue
            key, value = line.split(":", 1)
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            meta[key.strip()] = value
        body = text[m.end():]
    return meta, body.strip()


def load_content():
    posts, pages = [], []
    paths = []
    for base, _dirs, names in os.walk(CONTENT_DIR):
        for name in names:
            if name.endswith(".md"):
                paths.append(os.path.join(base, name))
    for path in sorted(paths):
        name = os.path.basename(path)
        meta, body = parse_front_matter(read(path))
        slug = meta.get("slug") or name[:-3]
        item = {
            "slug": slug,
            "title": meta.get("title", slug),
            "date": meta.get("date", "2026-01-01"),
            "updated": meta.get("updated", ""),
            "category": meta.get("category", "market"),
            "summary": meta.get("summary", ""),
            "lede": meta.get("lede", ""),
            "key_points": meta.get("key_points", ""),
            "kind": meta.get("type", "post"),
            "body_md": body,
            "body_html": md_to_html(body),
            "body_text": strip_tags(md_to_html(body)),
        }
        if item["kind"] == "page":
            pages.append(item)
        else:
            posts.append(item)
    posts.sort(key=lambda p: (p["date"], p["slug"]), reverse=True)
    return posts, pages


def reading_time(text):
    chars = len(re.sub(r"\s", "", text))
    return max(1, round(chars / 550))


def key_points_html(post):
    """프런트마터 key_points: "가 || 나 || 다" → 본문 상단 빨간 핵심 포인트 박스"""
    raw = post.get("key_points") or ""
    items = [t.strip() for t in raw.split("||") if t.strip()]
    if not items:
        return ""
    lis = "".join("<li>%s</li>" % inline(esc(t)) for t in items)
    return (
        '<div class="key-box"><p class="key-box-title">핵심 포인트</p><ul>%s</ul></div>' % lis
    )


# ---------------------------------------------------------------------------
# HTML 조각
# ---------------------------------------------------------------------------

LOGO_SVG = (
    '<svg class="mark" viewBox="0 0 32 32" role="img" aria-label="수급맥 로고">'
    "<defs>"
    '<linearGradient id="smMark" x1="0" y1="0" x2="1" y2="1">'
    '<stop offset="0" stop-color="#12c2ae"/>'
    '<stop offset="1" stop-color="#1c6fd0"/>'
    "</linearGradient>"
    "</defs>"
    '<rect width="32" height="32" rx="9.5" fill="url(#smMark)"/>'
    '<path d="M9 22.5V15M13.7 22.5V9.5M18.4 22.5V17M23.1 22.5V12.5" '
    'stroke="#ffffff" stroke-width="2.4" stroke-linecap="round"/>'
    "</svg>"
)


def nav_html(rel, active=""):
    items = [("index.html", "홈", "home")]
    for cat in CATEGORIES:
        items.append(("category/%s.html" % cat["key"], cat["name"], cat["key"]))
    items.append(("guide.html", "수급 가이드", "guide"))
    items.append(("about.html", "소개", "about"))
    out = []
    for href, label, key in items:
        cls = ' class="is-active"' if key == active else ""
        out.append('<a href="%s%s"%s>%s</a>' % (rel, href, cls, label))
    out.append(
        '<a class="nav-ebook" href="%s" target="_blank" rel="noopener">%s'
        '<span class="nav-ebook-arrow" aria-hidden="true">↗</span></a>' % (EBOOK["url"], EBOOK["label"])
    )
    return "".join(out)


THEME_INIT = """<script>
(function () {
  try {
    var t = localStorage.getItem('sm-theme');
    if (t !== 'light' && t !== 'dark') {
      t = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
    }
    document.documentElement.setAttribute('data-theme', t);
  } catch (e) {}
})();
</script>"""

ICON_SUN = (
    '<svg class="ico ico-sun" viewBox="0 0 20 20" aria-hidden="true">'
    '<circle cx="10" cy="10" r="4.1" fill="none" stroke="currentColor" stroke-width="1.7"/>'
    '<path d="M10 2.2v1.8M10 16v1.8M2.2 10h1.8M16 10h1.8M4.5 4.5l1.3 1.3M14.2 14.2l1.3 1.3M15.5 4.5l-1.3 1.3M5.8 14.2l-1.3 1.3" '
    'stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/>'
    "</svg>"
)

ICON_MOON = (
    '<svg class="ico ico-moon" viewBox="0 0 20 20" aria-hidden="true">'
    '<path d="M16.2 12.4A6.7 6.7 0 0 1 7.6 3.8 7.1 7.1 0 1 0 16.2 12.4Z" '
    'fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/>'
    "</svg>"
)


def header_html(rel, active=""):
    return f"""<header class="site-header" id="siteHeader">
  <div class="wrap header-inner">
    <a class="brand" href="{rel}index.html" aria-label="수급맥 홈">
      {LOGO_SVG}
      <span class="brand-text">
        <strong>수급맥</strong>
        <span class="brand-latin">SUGEUP MAEK</span>
      </span>
    </a>
    <nav class="nav" id="siteNav" aria-label="주요 메뉴">{nav_html(rel, active)}</nav>
    <div class="header-actions">
      <button type="button" class="icon-btn theme-toggle" id="themeToggle" aria-label="다크 모드로 전환" aria-pressed="false" title="다크 모드로 전환">{ICON_SUN}{ICON_MOON}</button>
      <button type="button" class="icon-btn nav-toggle" id="navToggle" aria-label="메뉴 열기" aria-expanded="false" aria-controls="siteNav">
        <span class="nav-bars" aria-hidden="true"><i></i><i></i><i></i></span>
      </button>
    </div>
  </div>
</header>"""


def footer_html(rel):
    cat_links = "".join(
        '<a href="%scategory/%s.html">%s</a>' % (rel, c["key"], c["name"]) for c in CATEGORIES
    )
    return f"""<footer class="site-footer">
  <div class="wrap footer-top">
    <div class="footer-brand">
      <span class="footer-name">수급맥</span>
      <p>{esc(SITE["tagline"])}</p>
      <p class="footer-meta">공시·뉴스·공개 데이터 기반 · 발행 {SITE["since"]}~</p>
    </div>
    <div class="footer-links">
      <div>
        <h3>섹션</h3>
        {cat_links}
      </div>
      <div>
        <h3>사이트</h3>
        <a href="{rel}about.html">사이트 소개</a>
        <a href="{rel}guide.html">수급 읽는 법 가이드</a>
        <a href="{rel}indicators.html">시장 지표 읽는 법</a>
        <a href="{rel}archive.html">전체 아카이브</a>
        <a href="{EBOOK["url"]}" target="_blank" rel="noopener">전자책 (크몽)</a>
        <a href="{YOUTUBE_URL}" target="_blank" rel="noopener">수급맥 유튜브</a>
        <a href="{rel}privacy.html">개인정보처리방침</a>
        <a href="{rel}feed.xml">RSS</a>
        <a href="{SITE["repo"]}/issues" target="_blank" rel="noopener">정정 요청</a>
      </div>
    </div>
  </div>
  <div class="wrap footer-note">
    <p class="disclaimer">{esc(DISCLAIMER)}</p>
    <p class="ai-note">{esc(AI_NOTE)}</p>
    <p class="copyright">© {SITE["since"]} {esc(SITE["name"])}. 자체 제작 정적 사이트 · GitHub Pages.</p>
  </div>
</footer>"""


def static_version():
    """style.css·app.js 중 더 최근에 고친 파일 시각을 캐시 무효화 값으로 쓴다."""
    stamp = 0
    for name in ("style.css", "app.js"):
        path = os.path.join(STATIC_DIR, name)
        if os.path.exists(path):
            stamp = max(stamp, int(os.path.getmtime(path)))
    return str(stamp)


SITE["version"] = static_version()


def page_html(title, description, body, rel, active="", canonical="", extra_head="", body_class="", og_type="website", robots="index,follow"):
    full_title = title if title.startswith(SITE["name"]) else "%s | %s" % (title, SITE["name"])
    canonical_url = (SITE["base_url"] + "/" + canonical) if canonical else SITE["base_url"] + "/"
    description = clip_meta(description)
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtm.js?id=GTM-MR9T8ZQD"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  gtag('js', new Date());
  gtag('config', 'G-V99GXTELGD');
</script>
<!-- Google AdSense -->
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-4638604981559976"
     crossorigin="anonymous"></script>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{THEME_INIT}
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(description)}">
<meta name="author" content="{esc(SITE["editor"])}">
<meta name="robots" content="{robots}">
<link rel="canonical" href="{canonical_url}">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{esc(SITE["name"])}">
<meta property="og:title" content="{esc(full_title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{canonical_url}">
<meta name="theme-color" id="metaTheme" content="#ffffff">
<link rel="icon" href="{rel}assets/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<link rel="stylesheet" href="{rel}static/style.css?v={SITE["version"]}">
<link rel="alternate" type="application/rss+xml" title="{esc(SITE["name"])}" href="{rel}feed.xml">
{extra_head}</head>
<body class="{body_class}">
<a class="skip-link" href="#main">본문으로 바로가기</a>
<div class="read-progress" aria-hidden="true"><span id="readBar"></span></div>
{header_html(rel, active)}
<main id="main">
{body}
</main>
{footer_html(rel)}
<button type="button" class="to-top" id="toTop" aria-label="맨 위로 이동" title="맨 위로">
  <svg viewBox="0 0 20 20" aria-hidden="true"><path d="M10 16V5M5 9.5 10 4.5l5 5" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg>
</button>
<div class="lightbox" id="lightbox" role="dialog" aria-modal="true" aria-label="이미지 크게 보기" hidden>
  <button type="button" class="lightbox-close" id="lightboxClose" aria-label="닫기">×</button>
  <img id="lightboxImg" alt="">
</div>
<script src="{rel}static/app.js?v={SITE["version"]}" defer></script>
</body>
</html>
"""


def search_blob(post, cat):
    """카드의 검색용 텍스트 — 제목·요약·카테고리·핵심 포인트를 한 줄로."""
    points = re.sub(r"[|*`>#\-]", " ", post.get("key_points") or "")
    blob = " ".join([post.get("title") or "", post.get("summary") or "", cat["name"], cat["short"], points])
    return html.escape(re.sub(r"\s+", " ", blob).strip(), quote=True)


def post_card(post, rel, extra_class="", is_new=False):
    cat = CAT_BY_KEY.get(post["category"], CATEGORIES[0])
    badge = '<span class="card-new">최신</span>' if is_new else ""
    return f"""<article class="card{extra_class}" data-cat="{cat["key"]}" data-search="{search_blob(post, cat)}">
  <a class="card-link" href="{rel}posts/{post["slug"]}.html">
    <div class="card-top">
      <span class="tag tag-{cat["key"]}">{cat["name"]}</span>{badge}
      <time datetime="{post["date"]}">{fmt_date_short(post["date"])}</time>
    </div>
    <h2 class="card-title">{esc(post["title"])}</h2>
    <p class="card-summary">{esc(one_line(post["summary"], 150 if "is-featured" in extra_class else 110))}</p>
    <div class="card-foot">
      <span>약 {reading_time(post["body_text"])}분 읽기</span>
      <span class="card-go" aria-hidden="true">→</span>
    </div>
  </a>
</article>"""


def search_html(placeholder="종목명·키워드·제목으로 검색", label="리포트 검색"):
    return f"""<div class="search-field">
        <svg class="search-ico" viewBox="0 0 20 20" aria-hidden="true"><circle cx="8.4" cy="8.4" r="5.4" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="m12.6 12.6 4.2 4.2" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>
        <input type="search" id="postSearch" class="search-input" placeholder="{esc(placeholder)}" aria-label="{esc(label)}" autocomplete="off" spellcheck="false">
        <button type="button" class="search-clear" id="searchClear" aria-label="검색어 지우기" hidden>×</button>
        <kbd class="search-kbd" aria-hidden="true">/</kbd>
      </div>"""


# ---------------------------------------------------------------------------
# 시황 글 계열(장전·장중·장후) 인식
#   slug 규칙: YYYY-MM-DD-premarket / YYYY-MM-DD-intraday-HHMM / YYYY-MM-DD-aftermarket
#   홈 '지금 읽을 글' 배너와 같은 날 후속 글 안내에 함께 쓴다.
# ---------------------------------------------------------------------------

SERIES_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})-(premarket|intraday(?:-(\d{4}))?|aftermarket)$")
SERIES_DEFAULT_TIME = {"premarket": "07:00", "aftermarket": "16:00"}


def series_label(kind, hh, mm):
    if kind == "premarket":
        return "장전 점검"
    if kind == "aftermarket":
        return "%d시 장후 평가" % int(hh)
    if int(mm) == 0:
        return "%d시 장중 시황" % int(hh)
    return "%d시 %d분 장중 시황" % (int(hh), int(mm))


def series_info(post):
    """시황 글(장전·장중·장후)이면 기준 날짜·시각과 표시 라벨을 돌려준다."""
    m = SERIES_RE.match(post.get("slug") or "")
    if not m:
        return None
    day, kind, slug_hhmm = m.group(1), m.group(2), m.group(3)
    tail = (post.get("date") or "").strip()[10:].strip()
    if slug_hhmm:
        hh, mm = slug_hhmm[:2], slug_hhmm[2:]
    elif re.match(r"^\d{2}:\d{2}", tail):
        hh, mm = tail[:2], tail[3:5]
    else:
        hh, mm = SERIES_DEFAULT_TIME.get(kind, "09:30").split(":")
    label = series_label(kind, hh, mm)
    return {
        "day": day,
        "kind": kind,
        "time": "%s:%s" % (hh, mm),
        "stamp": "%s %s:%s" % (day, hh, mm),
        "label": label,
        "cta": label + " 읽기",
    }


def series_days(posts):
    """날짜별 시황 글 목록(시간 오름차순)."""
    days = {}
    for post in posts:
        info = series_info(post)
        if not info:
            continue
        days.setdefault(info["day"], []).append((info["time"], info, post))
    for items in days.values():
        items.sort(key=lambda x: x[0])
    return days


def post_stamp(post):
    """모든 글의 기준 시각·표시 라벨.

    시황 글(장전·장중·장후)은 series_info를 그대로 쓰고, 주말·특별 글
    (`*-pre-us`, `*-weekly`, `*-oversold-map`, `*-special-*`)도 자기 라벨을 갖도록
    확장했습니다. 그래서 홈 '지금 읽을 글'이 12/4 장후에 멈추지 않고
    가장 최근 발행 글을 가리킵니다.
    """
    info = series_info(post)
    if info:
        return info
    raw = (post.get("date") or "").strip()
    day = raw[:10] or "-"
    time = raw[11:16].strip() if len(raw) >= 16 else ""
    slug = post.get("slug") or ""
    label = ""
    for suffix, name in POST_SUFFIX_LABEL:
        if slug.endswith(suffix) or ("-" + suffix.strip("-")) in slug:
            label = name
            break
    # 속보 글(YYYY-MM-DD-breaking-HHMM)은 파일명에서 시각을 가져온다
    m = re.search(r"-breaking-(\d{2})(\d{2})$", slug)
    if m:
        time = time or ("%s:%s" % (m.group(1), m.group(2)))
    if not label:
        cat = CAT_BY_KEY.get(post.get("category"))
        label = cat["name"] if cat else "리서치 노트"
    return {
        "day": day,
        "kind": "post",
        "time": time,
        "stamp": (day + " " + time).strip(),
        "label": label,
        "cta": label + " 읽기",
    }


POST_SUFFIX_LABEL = [
    ("-pre-us", "미국장 마감 점검"),
    ("-weekly", "주간 결산"),
    ("-oversold-map", "과대낙폭 분석"),
    ("-breaking-", "속보"),
    ("-special-", "특별 분석"),
]


def latest_post(posts):
    """가장 최근 발행 글 — 홈 '지금 읽을 글'의 주인공.

    날짜·시각·슬러그 순으로 모든 글을 비교합니다(장전·장중·장후뿐 아니라
    주말 미국장 점검, 주간 결산, 과대낙폭 지도까지 포함).
    """
    best = None
    for post in posts:
        info = post_stamp(post)
        key = (info["day"], info["time"] or "00:00", post.get("slug") or "")
        if best is None or key > best[0]:
            best = (key, post, info)
    return (best[1], best[2]) if best else (None, None)


def one_line(text, limit=96):
    """한 줄 요약 — 마크다운 기호를 지우고 limit자에서 어절 단위로 자른다."""
    text = re.sub(r"\*\*|__|`|~~", "", text or "")
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= limit:
        return text
    cut = text[:limit].rfind(" ")
    if cut < limit // 2:
        cut = limit - 1
    return text[:cut].rstrip(" ,·ㆍ…") + "…"


def post_headline(post):
    """제목의 '—' 뒤 문장(없으면 첫 핵심 포인트)을 5초 요약 한 줄로 쓴다."""
    title = post.get("title") or ""
    if "—" in title:
        tail = title.split("—", 1)[1].strip()
        if tail:
            return one_line(tail)
    first = (post.get("key_points") or "").split("||")[0].strip()
    return one_line(first or post.get("summary") or title)


def now_card_html(posts):
    """히어로 오른쪽 '지금 읽을 글' 카드 — 기준 시각·한 줄 요약·바로가기."""
    post, info = latest_post(posts)
    if not post:
        return ""
    stamp = "%s 기준 · %s" % (info["stamp"], info["label"])
    snap_stamp = ((SNAP or {}).get("updated") or "").strip()
    if snap_stamp and snap_stamp > info["stamp"]:
        stamp += " · 장중 스냅샷 %s 갱신" % snap_stamp[11:16]
    return f"""<a class="now-card" href="posts/{post["slug"]}.html">
      <span class="now-body">
        <span class="now-flag"><span class="now-dot" aria-hidden="true"></span>지금 읽을 글</span>
        <span class="now-stamp">{esc(stamp)}</span>
        <span class="now-line" id="now-read-line">{esc(post_headline(post))}</span>
      </span>
      <span class="now-cta">최신 글 읽기 <span aria-hidden="true">→</span></span>
    </a>"""


def oversold_strip(posts):
    """홈 첫 화면 — '과대낙폭 분석' 코너 바로가기와 최신 글 한 줄."""
    cat = CAT_BY_KEY.get("oversold")
    if not cat:
        return ""
    items = [p for p in posts if p["category"] == "oversold"]
    latest_html = ""
    if items:
        latest = items[0]
        latest_html = (
            '<span class="oversold-latest">'
            '<span class="oversold-latest-flag">최신 분석 · %s</span>'
            '<span class="oversold-latest-title">%s</span>'
            "</span>"
            % (fmt_date_short(latest["date"]), esc(latest["title"]))
        )
    return f"""<section class="oversold-strip" aria-labelledby="oversold-title">
  <div class="wrap">
    <a class="oversold-card" href="category/{cat["key"]}.html">
      <span class="oversold-body">
        <span class="oversold-flag">NEW CORNER · 과대낙폭</span>
        <span class="oversold-title" id="oversold-title">왜 이렇게 빠졌나 — 낙폭의 원인과 가격 구조</span>
        <span class="oversold-desc">{esc(cat["desc"])}</span>
      </span>
      {latest_html}
      <span class="oversold-cta">코너 보기 <span aria-hidden="true">→</span></span>
    </a>
  </div>
</section>"""


def followup_html(post, days):
    """같은 날 더 최신 시황 글이 있으면 본문 앞에 '최신 후속 기록' 안내를 붙인다."""
    info = series_info(post)
    if not info:
        return ""
    later = [x for x in (days.get(info["day"]) or []) if x[0] > info["time"]]
    if not later:
        return ""
    latest = later[-1]
    return f"""<div class="followup">
  <p class="followup-text">이 글은 <strong>{esc(info["time"])} 기준</strong> 기록입니다 · 같은 날 최신 흐름 보기</p>
  <a class="followup-link" href="{latest[2]["slug"]}.html">{esc(latest[1]["cta"])} <span aria-hidden="true">→</span></a>
</div>"""


# ---------------------------------------------------------------------------
# 페이지 생성
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# 시장 스냅샷 (data/market_snapshot.json)
#   카드 1: 오늘(장전·장중) 스냅샷 / 카드 2: 직전 거래일 마감 스냅샷
#   발행할 때 이 JSON만 고치고 python3 build.py 를 실행하면 메인이 갱신된다.
#   cards[].quotes[] = {name, value, change, dir(up|down|flat), note, key}
#   cards[].flow    = {market, as_of, items:[{who, value, dir(buy|sell), tag, sub}], note}
# ---------------------------------------------------------------------------

SNAP_SYNC_SCRIPT = """<script>
(function () {
  var nodes = document.querySelectorAll('[data-snap]');
  if (!nodes.length || !window.fetch) return;
  var stamp = null;
  function card(cards, id) {
    for (var i = 0; i < cards.length; i++) if (cards[i].id === id) return cards[i];
    return null;
  }
  function setText(el, text) {
    if (typeof text === 'string' && el.textContent !== text) el.textContent = text;
  }
  function apply(data) {
    if (!data || !data.cards || !data.cards.length) return;
    if (data.updated && data.updated === stamp) return;
    stamp = data.updated;
    Array.prototype.forEach.call(nodes, function (el) {
      var p = el.getAttribute('data-snap').split('|');
      var c = card(data.cards, p[0]);
      if (!c) return;
      var slot = p[1] || '', field = p[2] || '';
      if (slot === 'as_of' || slot === 'status') { setText(el, c[slot]); return; }
      var m = /^q(\\d+)$/.exec(slot);
      if (m) {
        var q = (c.quotes || [])[+m[1]];
        if (!q) return;
        setText(el, q[field]);
        if (field === 'change') el.className = 'snap-chg ' + (q.dir || 'flat');
        return;
      }
      m = /^f(\\d+)$/.exec(slot);
      if (m && c.flow) {
        var it = (c.flow.items || [])[+m[1]];
        if (!it) return;
        setText(el, it[field]);
        var li = el.parentNode;
        while (li && li.className && li.className.indexOf('flow-item') < 0) li = li.parentNode;
        if (li && li.className) li.className = 'flow-item is-' + (it.dir || 'flat');
        return;
      }
      if (slot === 'flow' && field === 'as_of' && c.flow) setText(el, c.flow.as_of);
    });
    var t = document.querySelector('[data-snap-updated]');
    if (t && data.updated) setText(t, data.updated + ' KST');
  }
  function poll() {
    fetch('data/market_snapshot.json?t=' + new Date().getTime(), { cache: 'no-store' })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) { if (d) apply(d); })
      .catch(function () {});
  }
  poll();
  window.setInterval(poll, 60000);
})();
</script>"""


def load_snapshot():
    if not os.path.exists(SNAPSHOT_PATH):
        print("경고: data/market_snapshot.json 이 없어 스냅샷을 건너뜁니다.")
        return None
    with open(SNAPSHOT_PATH, "r", encoding="utf-8") as f:
        return json.load(f)



def _flow_charts_html(flow):
    """스냅샷 flow 데이터에서 수급 막대·시장 폭 차트를 자동 생성한다."""
    items = flow.get("items") or []
    bar_data, breadth_rows = [], []
    for it in items:
        who = it.get("who", "")
        value = str(it.get("value", ""))
        if who == "시장 폭":
            m = re.findall(r"[\d,]+", value)
            if len(m) >= 3:
                breadth_rows.append({
                    "label": (it.get("tag", "").split()[0] or "시장") + " 시장 폭",
                    "up": _num(m[0]), "flat": _num(m[1]), "down": _num(m[2]),
                    "note": it.get("sub", ""),
                })
            continue
        m = re.match(r"^([+\-−]?[\d,]+)억$", value.strip())
        if m and who:
            bar_data.append({"label": who, "value": _num(m.group(1)), "value_label": value})
    out = ""
    if len(bar_data) >= 2:
        out += chart_html({
            "type": "bar",
            "title": "%s 투자자별 수급" % flow.get("market", "코스피"),
            "as_of": flow.get("as_of", ""),
            "unit": "억",
            "data": bar_data,
        })
    if breadth_rows:
        out += chart_html({
            "type": "breadth", "title": "시장 폭", "as_of": flow.get("as_of", ""),
            "rows": breadth_rows,
        })
    return ('<div class="snap-charts">%s</div>' % out) if out else ""


def _snap_card_html(card):
    cid = card.get("id", "card")
    kind = card.get("status_kind", "closed")
    status = card.get("status", "")
    quotes = card.get("quotes") or []
    q_html = ""
    for i, q in enumerate(quotes):
        key_cls = " is-key" if q.get("key") else ""
        q_html += (
            '<div class="snap">'
            '<span class="snap-name">%s</span>'
            '<span class="snap-value%s" data-snap="%s|q%d|value">%s</span>'
            '<span class="snap-chg %s" data-snap="%s|q%d|change">%s</span>'
            '<span class="snap-note" data-snap="%s|q%d|note">%s</span>'
            "</div>"
            % (
                esc(q.get("name", "")),
                key_cls,
                cid, i, esc(q.get("value", "")),
                esc(q.get("dir", "flat")),
                cid, i, esc(q.get("change", "")),
                cid, i, esc(q.get("note", "")),
            )
        )
    grid_cls = "snap-grid snap-grid--3" if len(quotes) == 3 else "snap-grid"

    flow = card.get("flow") or {}
    f_html = ""
    stat = (
        '<span class="snap-status is-live"><span class="snap-dot" aria-hidden="true"></span>%s</span>'
        % esc(status)
        if kind == "live"
        else '<span class="snap-status is-closed">%s</span>' % esc(status)
    )
    if flow:
        items = ""
        for i, it in enumerate(flow.get("items") or []):
            items += (
                '<li class="flow-item is-%s">'
                '<span class="flow-who">%s<span class="flow-tag" data-snap="%s|f%d|tag">%s</span></span>'
                '<strong class="flow-val" data-snap="%s|f%d|value">%s</strong>'
                '<span class="flow-sub" data-snap="%s|f%d|sub">%s</span>'
                "</li>"
                % (
                    esc(it.get("dir", "flat")),
                    esc(it.get("who", "")),
                    cid, i, esc(it.get("tag", "")),
                    cid, i, esc(it.get("value", "")),
                    cid, i, esc(it.get("sub", "")),
                )
            )
        f_html = (
            '<div class="flow">'
            '<div class="flow-head"><span class="flow-title">%s 수급</span>'
            '<span class="flow-asof" data-snap="%s|flow|as_of">%s</span></div>'
            '<ul class="flow-list">%s</ul>'
            '<p class="flow-note">%s</p>'
            "%s"
            "</div>"
            % (
                esc(flow.get("market", "코스피")),
                cid, esc(flow.get("as_of", "")),
                items,
                esc(flow.get("note", "")),
            _flow_charts_html(flow),
            )
        )

    return (
        '<article class="snap-card is-%s">'
        '<div class="snap-card-head">%s'
        '<h3 class="snap-card-title">%s</h3>'
        '<p class="snap-asof" data-snap="%s|as_of">%s</p>'
        "</div>"
        '<div class="%s">%s</div>'
        "%s</article>"
        % (
            kind, stat,
            esc(card.get("title", "")),
            cid, esc(card.get("as_of", "")),
            grid_cls, q_html,
            f_html,
        )
    )


def snapshot_html(snap):
    if not snap or not snap.get("cards"):
        return ""
    cards = "".join(_snap_card_html(c) for c in snap["cards"])
    charts = "".join(chart_html(c) for c in snap.get("charts") or [])
    charts_html = '<div class="snap-charts snap-charts--grid">%s</div>' % charts if charts else ""
    return """<section class="snapshot" aria-labelledby="snap-title">
  <div class="wrap">
    <div class="snapshot-head">
      <h2 id="snap-title">시장 스냅샷</h2>
      <p>오늘 장중 흐름과 직전 거래일 마감을 위에서부터 함께 봅니다. 모든 수치에 기준 시각을 함께 적었습니다.</p>
    </div>
    %s
    <div class="snap-stack">%s</div>
    <p class="snapshot-foot">%s <span class="snap-sync">장중에는 60초마다 스냅샷 파일을 다시 확인해 숫자를 갱신합니다 · 마지막 갱신 <span data-snap-updated>%s KST</span></span></p>
  </div>
</section>
%s""" % (
        charts_html,
        cards,
        esc(snap.get("footnote", "")),
        esc(snap.get("updated", "")),
        SNAP_SYNC_SCRIPT,
    )


SNAP = load_snapshot()


# ---------------------------------------------------------------------------
# 데이터 기준·출처 투명 배지
#   와이퀀트식 — 모든 글과 홈 상·하단에 "기준일 · 출처 · 매수/매도 의견 없음"을 밝힌다.
#   글마다 본문에 실제로 언급된 1차 자료(KRX·DART·Yahoo·SEC 등)만 배지로 올린다.
# ---------------------------------------------------------------------------

SOURCE_RULES = [
    ("KRX", r"한국거래소|코스콤|\bKRX\b|거래소 집계"),
    ("DART", r"\bDART\b|전자공시"),
    ("야후 파이낸스", r"야후\s*파이낸스|\bYahoo\b"),
    ("SEC", r"\bSEC\b|\bEDGAR\b"),
    ("미 재무부", r"미\s*재무부|재무부 발표"),
    ("한국은행", r"한국은행"),
    ("통계청", r"통계청"),
    ("산업통상부", r"산업통상부|산업통상자원부"),
    ("관세청", r"관세청"),
]


def detect_sources(text):
    """본문에 실제로 적힌 1차 자료 이름만 골라낸다."""
    found = []
    for name, pattern in SOURCE_RULES:
        if re.search(pattern, text or ""):
            found.append(name)
    return found


def src_badge_html(as_of, sources, rule="매수·매도 의견 없음", cls=""):
    src = " · ".join(sources) if sources else "공개 보도·발표 원문"
    return f"""<div class="src-badge {cls}" role="note" aria-label="데이터 기준과 출처">
  <span class="src-item"><span class="src-key">기준</span>{esc(as_of)}</span>
  <span class="src-item"><span class="src-key">출처</span>{esc(src)}</span>
  <span class="src-item is-rule"><span class="src-key">원칙</span>{esc(rule)}</span>
</div>"""


def home_badge_html():
    badge = (SNAP or {}).get("badge") or {}
    as_of = badge.get("as_of") or (SNAP or {}).get("updated") or ""
    sources = badge.get("sources") or ["KRX", "DART", "야후 파이낸스"]
    rule = badge.get("rule") or "매수·매도 의견 없음"
    return src_badge_html(as_of, sources, rule)


def post_badge_html(post):
    as_of = (post.get("date") or "").strip() or "-"
    return src_badge_html(as_of, detect_sources(post.get("body_text")), cls="is-post")


# ---------------------------------------------------------------------------
# 오늘의 테마맵 · 주도주/과대낙폭 보드  (data/market_snapshot.json)
#   theme_map / leaders / oversold 필드만 갱신해 build.py를 돌리면 홈이 따라 바뀐다.
#   {
#     "theme_map": {"title", "as_of", "benchmark", "mode"("premarket"|선택), "post", "link_label",
#        # 장후(기본) 모드 — 거래대금 비중 막대
#        "themes": [{"name","share"(% 숫자),"change","dir"(up|down|flat),
#                    "trade_value","leaders","note","source","post"(slug),"anchor"(선택)}],
#        "outflow": {"title","items":[{"name","change"}],"note"},
#        # 장전(개장 전) 모드 — share 없이 flag/tone/leaders/material/check 만 쓴다.
#        #   {"name","flag"("지수 방향" 등 짧은 꼬리표),"tone"("index"|"warn"|"material"),
#        #    "leaders"(관련주),"material"(재료),"check"(체크포인트),"post"(slug),"anchor"(선택)}
#        #   side = {"title","items":[{"name","value"}],"note"} → 오른쪽 숫자 체크 칼럼
#        #   share 가 없는 테마는 자동으로 장전 모드 행으로 그린다(장후·장전 혼용 가능).
#        "side": {"title","items":[{"name","value"}],"note"}, "note"},
#     "leaders":  {"title","as_of","post","items":[{"rank","name","market","change","dir",
#                    "price","trade_value","reason","tag","post"(선택),"anchor"(선택)}],"note"},
#     "oversold": {"title","as_of","post","items":[{"rank","name","market","change","dir",
#                    "price","tag"(지수형|반납형|공시형),"reason"}],"tags","note"}
#   }
# ---------------------------------------------------------------------------


def post_index(posts):
    return {p["slug"]: p for p in posts}


def anchor_in(post, name):
    """글 안에서 이름으로 시작하는 h2/h3의 id를 찾는다(종목 섹션 바로가기)."""
    if not post or not name:
        return ""
    for hid, text in re.findall(r'<h[23] id="([^"]+)">(.*?)</h[23]>', post["body_html"]):
        if strip_tags(text).startswith(name):
            return hid
    return ""


def item_href(item, by_slug, fallback_slug=""):
    slug = item.get("post") or fallback_slug
    post = by_slug.get(slug)
    if not post:
        return ""
    hid = anchor_in(post, item.get("anchor") or item.get("name"))
    return "posts/%s.html%s" % (slug, ("#" + hid) if hid else "")


def _tm_share_row(t, by_slug, fallback_slug=""):
    """장후 모드 행 — 거래대금 비중(share) 막대."""
    share = float(t.get("share") or 0)
    dirn = t.get("dir") or "flat"
    href = item_href(t, by_slug, fallback_slug)
    tag = "a" if href else "div"
    attr = ' href="%s"' % href if href else ""
    return (
        '<%s class="tm-row is-%s"%s>'
        '<span class="tm-top">'
        '<span class="tm-name">%s</span>'
        '<span class="tm-chg is-%s">%s</span>'
        '<span class="tm-share">%s%%</span>'
        "</span>"
        '<span class="tm-bar" aria-hidden="true"><span class="tm-fill is-%s" style="width:%.2f%%"></span></span>'
        '<span class="tm-meta"><strong>%s</strong> · %s</span>'
        '<span class="tm-note">%s</span>'
        "</%s>"
        % (
            tag, dirn, attr,
            esc(t.get("name", "")),
            dirn, esc(t.get("change", "")),
            ("%g" % round(share, 1)),
            dirn, max(share, 0.8),
            esc(t.get("trade_value", "")), esc(t.get("leaders", "")),
            esc(t.get("note", "")),
            tag,
        )
    )


def _tm_focus_row(t, by_slug, fallback_slug=""):
    """장전 모드 행 — 비중 막대 대신 재료·체크포인트를 그대로 보여준다."""
    href = item_href(t, by_slug, fallback_slug)
    tag = "a" if href else "div"
    attr = ' href="%s"' % href if href else ""
    tone = t.get("tone") or "index"
    flag = (
        '<span class="tm-flag is-%s">%s</span>' % (esc(tone), esc(t["flag"]))
        if t.get("flag") else ""
    )
    parts = []
    if t.get("leaders"):
        parts.append('<span class="tm-leaders"><span class="tm-k">관련주</span>%s</span>' % esc(t["leaders"]))
    if t.get("material"):
        parts.append('<span class="tm-material"><span class="tm-k">재료</span>%s</span>' % esc(t["material"]))
    if t.get("check"):
        parts.append('<span class="tm-check"><span class="tm-k">체크</span>%s</span>' % esc(t["check"]))
    return (
        '<%s class="tm-row is-focus is-%s"%s>'
        '<span class="tm-top">'
        '<span class="tm-name">%s</span>%s'
        "</span>%s</%s>"
        % (tag, esc(tone), attr, esc(t.get("name", "")), flag, "".join(parts), tag)
    )


def _tm_side_html(side, cls="tm-out"):
    """오른쪽 칼럼 — 장후 '빠진 곳'(name/change) 또는 장전 '숫자 체크'(name/value)."""
    items = (side or {}).get("items") or []
    if not items:
        return ""
    lis = "".join(
        '<li><span class="tm-out-name">%s</span><span class="tm-out-chg">%s</span></li>'
        % (esc(i.get("name", "")), esc(i.get("change") or i.get("value") or ""))
        for i in items
    )
    note = '<p class="tm-out-note">%s</p>' % esc(side["note"]) if side.get("note") else ""
    return (
        '<div class="%s"><p class="tm-out-title">%s</p>'
        '<ul class="tm-out-list">%s</ul>%s</div>'
        % (cls, esc(side.get("title", "빠진 곳")), lis, note)
    )


def theme_map_html(snap, by_slug):
    tm = (snap or {}).get("theme_map") or {}
    themes = tm.get("themes") or []
    if not themes:
        return ""
    fallback = tm.get("post", "")
    # share 가 있으면 장후(거래대금 비중) 행, 없으면 장전(재료·체크) 행으로 그린다.
    rows = "".join(
        (_tm_share_row(t, by_slug, fallback) if t.get("share") is not None
         else _tm_focus_row(t, by_slug, fallback))
        for t in themes
    )
    side = tm.get("side") or tm.get("outflow") or {}
    side_html = _tm_side_html(side, "tm-out tm-side" if tm.get("side") else "tm-out")
    bench = tm.get("benchmark") or ""
    bench_html = '<p class="tm-bench">기준 · %s</p>' % esc(bench) if bench else ""
    foot = tm.get("note") or ""
    foot_html = '<p class="tm-foot">%s</p>' % esc(foot) if foot else ""
    # 장전 모드에서는 제목 옆에 근거 글(개장 전 점검) 바로가기를 붙인다.
    link_post = by_slug.get(fallback or "")
    link_html = ""
    if link_post:
        label = tm.get("link_label") or "근거 글 읽기"
        link_html = (
            '<a class="tm-more" href="posts/%s.html">%s <span aria-hidden="true">→</span></a>'
            % (fallback, esc(label))
        )
    card_cls = "tm-card is-focus" if any(t.get("share") is None for t in themes) else "tm-card"
    return f"""<section class="thememap" aria-labelledby="tm-title">
  <div class="wrap">
    <div class="sec-head">
      <h2 id="tm-title">{esc(tm.get("title") or "오늘의 테마맵 — 돈이 몰린 곳")}</h2>
      <p class="sec-asof">{esc(tm.get("as_of", ""))}</p>
      {link_html}
    </div>
    {bench_html}
    <div class="{card_cls}">
      <div class="tm-list">{rows}</div>
      {side_html}
    </div>
    {foot_html}
  </div>
</section>"""


def _board_item_html(item, by_slug, fallback_slug, kind):
    href = item_href(item, by_slug, fallback_slug)
    tag = "a" if href else "div"
    attr = ' href="%s"' % href if href else ""
    dirn = item.get("dir") or "flat"
    tag_html = (
        '<span class="bd-tag">%s</span>' % esc(item.get("tag")) if item.get("tag") else ""
    )
    if kind == "leader":
        extra_keys = [item.get("price", ""), ("거래대금 " + item["trade_value"]) if item.get("trade_value") else ""]
    else:
        extra_keys = [item.get("price", "")]
    extra = " · ".join(k for k in extra_keys if k)
    return (
        '<li class="bd-item">'
        '<%s class="bd-link"%s>'
        '<span class="bd-rank">%s</span>'
        '<span class="bd-name">%s%s</span>'
        '<span class="bd-chg is-%s">%s</span>'
        '<span class="bd-extra">%s</span>'
        '<span class="bd-reason">%s</span>'
        "</%s>"
        "</li>"
        % (
            tag, attr,
            esc(str(item.get("rank") or "")),
            esc(item.get("name", "")), tag_html,
            dirn, esc(item.get("change", "")),
            esc(extra), esc(item.get("reason", "")),
            tag,
        )
    )


def board_cards_html(snap, by_slug):
    leaders = (snap or {}).get("leaders") or {}
    over = (snap or {}).get("oversold") or {}
    if not (leaders.get("items") or over.get("items")):
        return ""
    cards = []
    if leaders.get("items"):
        lis = "".join(
            _board_item_html(i, by_slug, leaders.get("post", ""), "leader") for i in leaders["items"]
        )
        note = '<p class="bd-note">%s</p>' % esc(leaders.get("note", "")) if leaders.get("note") else ""
        cards.append(
            '<div class="board-card is-leaders">'
            '<div class="board-head"><h2>%s</h2><span class="board-asof">%s</span></div>'
            '<ol class="bd-list">%s</ol>%s</div>'
            % (esc(leaders.get("title") or "오늘의 주도주 TOP 5"), esc(leaders.get("as_of", "")), lis, note)
        )
    if over.get("items"):
        lis = "".join(
            _board_item_html(i, by_slug, over.get("post", ""), "oversold") for i in over["items"]
        )
        extra_notes = ""
        if over.get("tags"):
            extra_notes += '<p class="bd-note">%s</p>' % esc(over["tags"])
        if over.get("note"):
            extra_notes += '<p class="bd-note">%s</p>' % esc(over["note"])
        cards.append(
            '<div class="board-card is-oversold">'
            '<div class="board-head"><h2>%s</h2><span class="board-asof">%s</span></div>'
            '<ol class="bd-list">%s</ol>%s</div>'
            % (esc(over.get("title") or "과대낙폭 체크 TOP 3"), esc(over.get("as_of", "")), lis, extra_notes)
        )
    return "".join(cards)


# ---------------------------------------------------------------------------
# 실시간 글로벌 시세 전광판 (TradingView 공식 임베드 — 전광판 스티커 테이프)
#   무료 위젯이라 실시간에 가까운 시세가 자동으로 흐른다. 외부 스크립트 1개만 쓴다.
# ---------------------------------------------------------------------------

TICKER_SYMBOLS = [
    {"proName": "FOREXCOM:NSXUSD", "title": "나스닥100"},
    {"proName": "FOREXCOM:SPXUSD", "title": "S&P 500"},
    {"proName": "OANDA:US30USD", "title": "다우30"},
    {"proName": "AMEX:EWY", "title": "한국(EWY)"},
    {"proName": "FX_IDC:USDKRW", "title": "원/달러"},
    {"proName": "FRED:DGS10", "title": "미 10년물"},
    {"proName": "BITHUMB:BTCKRW", "title": "비트코인(원)"},
]

TICKER_CONFIG = {
    "symbols": TICKER_SYMBOLS,
    "showSymbolLogo": True,
    "isTransparent": True,
    "displayMode": "regular",
    "colorTheme": "dark",
    "locale": "kr",
}


def ticker_html():
    return """<div class="ticker" role="region" aria-label="실시간 글로벌 시세">
  <p class="sr-only">TradingView 실시간 시세 — 나스닥100, S&amp;P 500, 다우30, 한국(EWY), 원/달러, 미 10년물, 비트코인(원)</p>
  <div class="tradingview-widget-container">
    <div class="tradingview-widget-container__widget"></div>
    <script type="text/javascript" src="https://s3.tradingview.com/external-embedding/embed-widget-ticker-tape.js" async>%s</script>
  </div>
  <p class="ticker-note">TradingView 실시간 · 나스닥100·S&amp;P500·다우30은 장 마감 뒤 마지막 값 · 코스피·코스닥 지수는 위젯 미지원이라 한국은 EWY(15분 지연) · 미 10년물은 FRED 일별</p>
</div>""" % json.dumps(TICKER_CONFIG, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------------------
# LIVE 장중 속보 타임라인 — 발행 글 메타데이터만으로 자동으로 채워진다
#   장전 07:00 · 장중 09:30/11:30/13:30/15:00 · 장후 16:00 · 속보 글까지 시간순.
# ---------------------------------------------------------------------------

WEEKDAY_KO = ["월", "화", "수", "목", "금", "토", "일"]


def day_label(day):
    try:
        d = datetime.strptime(day, "%Y-%m-%d")
        return "%d월 %d일 (%s)" % (d.month, d.day, WEEKDAY_KO[d.weekday()])
    except ValueError:
        return day


def tl_line(post, limit=78):
    """타임라인 한 줄 — 제목 요약보다 숫자가 실린 첫 핵심 포인트를 우선한다."""
    first = (post.get("key_points") or "").split("||")[0].strip()
    if first:
        return one_line(first, limit)
    return post_headline(post)


def timeline_html(posts, limit=9):
    entries = []
    for post in posts:
        info = post_stamp(post)
        if not info.get("time"):
            continue
        entries.append((info["day"], info["time"], post, info))
    if not entries:
        return ""
    entries.sort(key=lambda e: (e[0], e[1], e[2]["slug"]), reverse=True)
    entries = entries[:limit]

    status = ""
    cards = (SNAP or {}).get("cards") or []
    if cards:
        kind = cards[0].get("status_kind", "closed")
        status = (
            '<span class="tl-status is-live"><span class="tl-pulse" aria-hidden="true"></span>%s</span>'
            % esc(cards[0].get("status", ""))
            if kind == "live"
            else '<span class="tl-status is-closed">%s</span>' % esc(cards[0].get("status", ""))
        )

    rows = []
    current_day = None
    for idx, (day, time, post, info) in enumerate(entries):
        if day != current_day:
            current_day = day
            rows.append('<li class="tl-day">%s</li>' % esc(day_label(day)))
        cat = CAT_BY_KEY.get(post["category"], CATEGORIES[0])
        is_new = idx == 0
        cat_html = (
            '<span class="tl-cat">%s</span>' % esc(cat["name"])
            if cat["name"] != info["label"]
            else ""
        )
        rows.append(
            '<li class="tl-item%s">'
            '<span class="tl-time">%s</span>'
            '<span class="tl-rail" aria-hidden="true"><span class="tl-dot"></span></span>'
            '<a class="tl-body" href="posts/%s.html">'
            '<span class="tl-meta">'
            '<span class="tl-kind tag-%s">%s</span>'
            '<span class="tl-cat">%s</span>'
            "%s"
            "</span>"
            '<span class="tl-title">%s</span>'
            '<span class="tl-line">%s</span>'
            "</a></li>"
            % (
                " is-new" if is_new else "",
                esc(info["time"]),
                post["slug"],
                cat["key"], esc(info["label"]),
                cat_html,
                '<span class="tl-now">최신</span>' if is_new else "",
                esc(post["title"]),
                esc(tl_line(post)),
            )
        )

    return f"""<div class="tl-card">
  <div class="tl-head">
    <h2>장중 라이브 타임라인</h2>
    {status}
  </div>
  <p class="tl-sub">장전 07:00 · 장중 09:30·11:30·13:30·15:00 · 장후 16:00 발행분이 시간순으로 쌓입니다.</p>
  <ol class="tl-list">{''.join(rows)}</ol>
  <a class="tl-more" href="category/intraday.html">장중 시황 전체 보기 <span aria-hidden="true">→</span></a>
</div>"""


def livedash_html(posts, by_slug):
    timeline = timeline_html(posts)
    board = board_cards_html(SNAP, by_slug)
    if not (timeline or board):
        return ""
    return f"""<section class="livedash" aria-label="실시간 시황 대시보드">
  <div class="wrap livedash-grid">
    <div class="ld-col is-feed">{timeline}</div>
    <div class="ld-col is-board">{board}</div>
  </div>
</section>"""


def ebook_band_html(rel=""):
    """메인 하단 전자책 배너 — 크몽 상품 페이지로 새 창 이동."""
    return f"""<section class="ebook-band" aria-labelledby="ebookTitle">
  <div class="wrap">
    <div class="ebook-card">
      <div class="ebook-copy">
        <p class="ebook-kicker">{esc(EBOOK["label"])} · 크몽</p>
        <h2 id="ebookTitle">{esc(EBOOK["headline"])}</h2>
        <p class="ebook-desc">{esc(EBOOK["blurb"])}</p>
        <p class="ebook-meta">{esc(EBOOK["meta"])}</p>
      </div>
      <div class="ebook-action">
        <a class="ebook-cta" href="{EBOOK["url"]}" target="_blank" rel="noopener">전자책 보기<span aria-hidden="true"> →</span></a>
        <span class="ebook-note">크몽에서 바로 결제·다운로드</span><a class="ebook-cta ebook-cta--sub" href="https://www.youtube.com/@bankers-eye" target="_blank" rel="noopener">트레이딩 교육 유튜브 →</a>
      </div>
    </div>
  </div>
</section>"""


def post_ebook_html():
    """글 하단 안내 박스 — 투자 유의사항 위에 한 블록."""
    return f"""<aside class="post-ebook" aria-label="전자책 안내">
  <div class="post-ebook-copy">
    <p class="post-ebook-kicker">{esc(EBOOK["label"])}</p>
    <p class="post-ebook-title">직접 키움 검색기를 만들고 싶다면?</p>
    <p class="post-ebook-desc">{esc(EBOOK["name"])} · {esc(EBOOK["price"])}</p>
  </div>
  <div class="post-ebook-actions">
    <a class="post-ebook-cta" href="{EBOOK["url"]}" target="_blank" rel="noopener">전자책 보기<span aria-hidden="true"> →</span></a>
    <a class="post-ebook-cta is-ghost" href="{YOUTUBE_URL}" target="_blank" rel="noopener">수급맥 유튜브<span aria-hidden="true"> →</span></a>
  </div>
</aside>"""


def today_timeline_html(posts):
    """홈 — 오늘 시간대별 갱신(장전·장중·장후) 타임라인."""
    if not posts:
        return ""
    day = posts[0]["date"][:10]
    todays = [p for p in posts if p["date"][:10] == day]
    todays = sorted(todays, key=lambda p: p["date"])
    if not todays:
        return ""
    items = "".join(
        '<a class="tl-item" href="posts/%s.html"><span class="tl-time">%s</span><span class="tl-title">%s</span></a>'
        % (p["slug"], esc(p["date"][11:16] or "—"), esc(p["title"]))
        for p in todays
    )
    return f"""<section class="timeline-band" aria-labelledby="tlTitle">
  <div class="wrap">
    <div class="band-head"><h2 id="tlTitle">오늘 시간대별 갱신</h2><span class="band-sub">{esc(day)} · 장전 → 장중 → 장후</span></div>
    <div class="tl-list">{items}</div>
  </div>
</section>"""


def watchlist_preview_html(posts):
    """홈 — 최신 장전 글의 오늘의 관심종목·조용한 매집 미리보기."""
    target = None
    for p in posts:
        if "premarket" in p["slug"]:
            target = p
            break
    if not target:
        return ""
    body = target.get("body_md") or ""
    def names_after(marker, cap=8):
        i = body.find(marker)
        if i < 0:
            return []
        seg = body[i:]
        # 표 시작 이후 연속된 표 행만 수집
        lines = seg.splitlines()
        rows, started = [], False
        for ln in lines:
            if ln.strip().startswith("|"):
                started = True
                rows.append(ln)
            elif started:
                break
        names = []
        for r in rows:
            m = re.match(r"\| \*\*([^*|]+)\*\*", r.strip())
            if m and m.group(1).strip() not in names:
                names.append(m.group(1).strip())
        return names[:cap]
    focus = names_after("집중관찰", 3)
    watch = names_after("오늘의 관심종목")
    quiet = names_after("조용한 매집 —", 5)
    if not watch and not quiet:
        return ""
    def chips(ns):
        return "".join('<span class="wl-chip">%s</span>' % esc(n.strip()) for n in ns)
    return f"""<section class="watchlist-band" aria-labelledby="wlTitle">
  <div class="wrap">
    <div class="band-head"><h2 id="wlTitle">오늘 관심종목</h2><a class="text-link" href="posts/{target["slug"]}.html">수급·이슈 표 전체 보기 →</a></div>
    <div class="wl-grid">
      <div class="wl-box"><h3>집중관찰</h3><div class="wl-chips">{chips(focus)}</div></div>
      <div class="wl-box"><h3>수급 × 이슈</h3><div class="wl-chips">{chips(watch)}</div></div>
      <div class="wl-box"><h3>조용한 매집</h3><div class="wl-chips">{chips(quiet)}</div></div>
    </div>
    <p class="wl-note">관찰 리스트이며 매수·매도 권유가 아닙니다. 선정 기준과 수급 숫자는 장전 글 표에 공개돼 있습니다.</p>
  </div>
</section>"""



def build_index(posts):
    card_items = []
    for idx, post_item in enumerate(posts[:10]):
        card_items.append(
            post_card(
                post_item,
                "",
                extra_class=" is-featured" if idx == 0 else "",
                is_new=(idx == 0),
            )
        )
    cards = "\n".join(card_items) or '<p class="empty">아직 발행된 글이 없습니다.</p>'
    by_slug = post_index(posts)
    snap_section = snapshot_html(SNAP)
    now_card = now_card_html(posts)
    live_section = livedash_html(posts, by_slug)
    theme_section = theme_map_html(SNAP, by_slug)
    oversold_section = oversold_strip(posts)
    home_badge = home_badge_html()
    ticker = ticker_html()
    chips = '<a class="chip is-on" href="index.html" data-cat="all">전체</a>' + "".join(
        '<a class="chip" href="category/%s.html" data-cat="%s">%s</a>' % (c["key"], c["key"], c["name"])
        for c in CATEGORIES
    )
    latest_short = fmt_date_short(posts[0]["date"]) if posts else "-"
    body = f"""{ticker}

<section class="hero">
  <div class="wrap hero-grid">
    <div class="hero-copy">
      <p class="eyebrow"><span class="eyebrow-dot" aria-hidden="true"></span>MARKET ARCHIVE · 공개 데이터 기준</p>
      <h1>시장의 숫자를,<br><span class="hero-em">같은 기준으로.</span></h1>
      <p class="lede">국내외 증시 지표와 상장사의 공시·실적을 공개 자료로 정리해 남깁니다. 해석보다 근거를, 전망보다 수치를 먼저 기록합니다.</p>
      <div class="hero-stats">
        <div class="stat"><span class="stat-k">최근 갱신</span><span class="stat-v">{latest_short}</span></div>
        <div class="stat"><span class="stat-k">발행 글</span><span class="stat-v">{len(posts)}편</span></div>
        <div class="stat"><span class="stat-k">섹션</span><span class="stat-v">{len(CATEGORIES)}개</span></div>
      </div>
      {home_badge}
    </div>
    <div class="hero-side">
      {now_card}
    </div>
  </div>
</section>

{snap_section}

{today_timeline_html(posts)}

{watchlist_preview_html(posts)}

{theme_section}

{live_section}

{oversold_section}

<section class="listing" id="reports">
  <div class="wrap listing-grid">
    <div class="listing-main">
      <div class="listing-head">
        <div>
          <h2>리서치 노트</h2>
          <p class="listing-sub">장전·장중·장후 시황부터 종목·산업·과대낙폭까지 한 곳에서</p>
        </div>
      </div>
      <div class="findbar">
        {search_html()}
        <div class="chips" role="group" aria-label="카테고리 필터">{chips}</div>
      </div>
      <p class="filter-status" id="filterStatus" aria-live="polite">최근 10편 · 전체 {len(posts)}편</p>
      <div class="post-grid" id="postGrid" data-filter-cats="true">
{cards}
      </div>
      <p class="archive-more"><a class="text-link" href="archive.html">전체 아카이브에서 모든 글 보기 →</a></p>
      <div class="empty-state" id="noResults" hidden>
        <strong>조건에 맞는 리포트가 없습니다</strong>
        검색어를 줄이거나 다른 카테고리를 골라 보세요.
      </div>
    </div>
    <aside class="listing-aside">
      <div class="aside-box">
        <h3>이 사이트가 하는 일</h3>
        <p>지수·금리·유가·환율 같은 시장 지표와 상장사의 분기 실적, 수주·계약 공시를 한 형식으로 정리합니다. 모든 수치는 발표 기관과 발표 시점을 함께 남깁니다.</p>
        <a class="text-link" href="about.html">편집 원칙 보기 →</a>
      </div>
      <div class="aside-box">
        <h3>섹션</h3>
        <ul class="aside-list">
          {"".join('<li><a href="category/%s.html"><strong>%s</strong><span>%s</span></a></li>' % (c["key"], c["name"], c["short"]) for c in CATEGORIES)}
        </ul>
      </div>
      <div class="aside-box aside-quiet">
        <h3>읽기 전에</h3>
        <p>이 사이트의 글은 정보 정리이며 투자 권유가 아닙니다. 수치의 원문은 각 글의 출처 목록에서 확인할 수 있습니다.</p>
      </div>
    </aside>
  </div>
  <div class="wrap listing-foot">
    {home_badge}
  </div>
</section>

{ebook_band_html("")}"""
    return page_html(
        "수급맥 | 공시와 공개 데이터로 정리하는 주식 리서치 아카이브",
        SITE["description"],
        body,
        "",
        "home",
        "",
        body_class="page-home",
    )


def build_archive(posts):
    """전체 글 아카이브 — 홈은 최근 10편만 보여주고, 나머지는 여기서 검색한다."""
    cards = "\n".join(post_card(p, "") for p in posts) or '<p class="empty">아직 발행된 글이 없습니다.</p>'
    chips = '<a class="chip is-on" href="archive.html">전체</a>' + "".join(
        '<a class="chip" href="category/%s.html">%s</a>' % (c["key"], c["name"])
        for c in CATEGORIES
    )
    body = f"""<section class="page-head">
  <div class="wrap">
    <p class="crumb"><a href="index.html">홈</a> <span aria-hidden="true">/</span> 전체 아카이브</p>
    <h1>전체 아카이브</h1>
    <p class="lede">발행된 모든 리서치 노트를 한 곳에서 검색할 수 있습니다.</p>
    <p class="count">글 {len(posts)}편</p>
  </div>
</section>
<section class="listing">
  <div class="wrap listing-narrow">
    <div class="findbar">
      {search_html(label="전체 아카이브 검색")}
      <div class="chips" role="group" aria-label="카테고리 필터">{chips}</div>
    </div>
    <p class="filter-status" id="filterStatus" aria-live="polite">전체 {len(posts)}편</p>
    <div class="post-grid" id="postGrid">
{cards}
    </div>
    <div class="empty-state" id="noResults" hidden>
      <strong>조건에 맞는 리포트가 없습니다</strong>
      검색어를 줄이거나 다른 카테고리를 골라 보세요.
    </div>
  </div>
</section>"""
    return page_html(
        "전체 아카이브",
        "수급맥에 발행된 모든 리서치 노트 목록입니다.",
        body,
        "",
        "",
        "archive.html",
    )


def build_category(posts, cat):
    cat_posts = [p for p in posts if p["category"] == cat["key"]]
    cards = "\n".join(post_card(p, "../") for p in cat_posts) or '<p class="empty">아직 이 섹션에 발행된 글이 없습니다.</p>'
    chips = '<a class="chip" href="../index.html">전체</a>' + "".join(
        '<a class="chip%s" href="%s.html">%s</a>'
        % (" is-on" if c["key"] == cat["key"] else "", c["key"], c["name"])
        for c in CATEGORIES
    )
    body = f"""<section class="page-head">
  <div class="wrap">
    <p class="crumb"><a href="../index.html">홈</a> <span aria-hidden="true">/</span> {cat["name"]}</p>
    <h1>{cat["name"]}</h1>
    <p class="lede">{cat["desc"]}</p>
    <p class="count">글 {len(cat_posts)}편</p>
  </div>
</section>
<section class="listing">
  <div class="wrap listing-narrow">
    <div class="findbar">
      {search_html(label=cat["name"] + " 검색")}
      <div class="chips" role="group" aria-label="카테고리 필터">{chips}</div>
    </div>
    <p class="filter-status" id="filterStatus" aria-live="polite">전체 {len(cat_posts)}편</p>
    <div class="post-grid" id="postGrid">
{cards}
    </div>
    <div class="empty-state" id="noResults" hidden>
      <strong>조건에 맞는 리포트가 없습니다</strong>
      검색어를 줄이거나 다른 카테고리를 골라 보세요.
    </div>
  </div>
</section>"""
    return page_html(
        cat["name"],
        cat["desc"],
        body,
        "../",
        cat["key"],
        "category/%s.html" % cat["key"],
    )


def toc_parts(body_html):
    """본문 h2·h3으로 목차를 만든다.

    반환값은 (데스크톱 사이드 목차, 모바일 접이식 목차). h2가 2개 미만이면 둘 다 비운다.
    현재 섹션 하이라이트는 static/app.js가 스크롤 위치로 처리한다.
    """
    heads = re.findall(r'<h([23]) id="([^"]+)">(.*?)</h\1>', body_html)
    items = [
        (level, hid, strip_tags(text))
        for level, hid, text in heads
        if hid and hid != "투자-유의사항" and strip_tags(text).strip()
    ]
    if sum(1 for level, _hid, _text in items if level == "2") < 2:
        return "", ""
    lis = []
    for level, hid, text in items:
        cls = "toc-li is-sub" if level == "3" else "toc-li"
        lis.append('<li class="%s"><a href="#%s">%s</a></li>' % (cls, hid, esc(text)))
    list_html = '<ol class="toc-list">%s</ol>' % "".join(lis)
    aside = (
        '<aside class="post-toc" aria-label="목차">'
        '<p class="toc-title">이 글의 목차</p>%s'
        '<p class="toc-foot"><span id="tocPct">0%%</span> 읽음</p>'
        "</aside>" % list_html
    )
    mobile = (
        '<details class="toc-mobile" id="tocMobile">'
        '<summary><span class="toc-mlabel">목차</span>'
        '<span class="toc-current" id="tocCurrent">이 글의 목차</span>'
        '<span class="toc-chev" aria-hidden="true"></span></summary>'
        "%s</details>" % list_html
    )
    return aside, mobile


def toc_html(body_html):
    return toc_parts(body_html)[0]


def related_html(post, posts, rel="../"):
    """글 하단 관련 리포트 — 같은 카테고리 최신순, 부족하면 최신 글에서 보충."""
    same = [p for p in posts if p["category"] == post["category"] and p["slug"] != post["slug"]]
    picks = same[:3]
    if len(picks) < 3:
        used = {p["slug"] for p in picks} | {post["slug"]}
        for p in posts:
            if len(picks) >= 3:
                break
            if p["slug"] in used:
                continue
            picks.append(p)
            used.add(p["slug"])
    if not picks:
        return ""
    cat = CAT_BY_KEY.get(post["category"], CATEGORIES[0])
    cards = "".join(
        '<a class="rel-card" href="{rel}posts/{slug}.html">'
        '<span class="tag tag-{ckey}">{cname}</span>'
        "<strong>{title}</strong>"
        '<span class="rel-meta">{date} · 약 {minutes}분</span></a>'.format(
            rel=rel,
            slug=p["slug"],
            ckey=CAT_BY_KEY.get(p["category"], CATEGORIES[0])["key"],
            cname=CAT_BY_KEY.get(p["category"], CATEGORIES[0])["name"],
            title=esc(p["title"]),
            date=fmt_date_short(p["date"]),
            minutes=reading_time(p["body_text"]),
        )
        for p in picks
    )
    return (
        '<section class="related" aria-labelledby="rel-title">'
        '<div class="related-head"><h2 id="rel-title">관련 리포트</h2>'
        '<a class="related-more" href="%scategory/%s.html">%s 더 보기 →</a></div>'
        '<div class="related-grid">%s</div></section>'
        % (rel, cat["key"], esc(cat["name"]), cards)
    )


def is_index_quiet(post):
    """검색·광고 심사 봇에서 잠시 빼 둘 글.

    하루 여러 번 올라가는 장중 시황(`category: intraday`)은 장이 끝나면 시의성이
    빠르게 떨어지고 템플릿이 반복돼 '가치가 별로 없는 콘텐츠' 판정을 받기 쉽다.
    사이트 안에서는 그대로 보이게 두되, meta robots 를 noindex,follow 로 두고
    sitemap·RSS 에서는 빼서 장전·장후·종목·산업·과대낙폭 글에 크롤링이 집중되게 한다.
    """
    return post.get("category") == "intraday"


def build_posts(posts):
    files = []
    days = series_days(posts)
    for idx, post in enumerate(posts):
        cat = CAT_BY_KEY.get(post["category"], CATEGORIES[0])
        older = posts[idx + 1] if idx + 1 < len(posts) else None
        newer = posts[idx - 1] if idx - 1 >= 0 else None
        toc, toc_mobile = toc_parts(post["body_html"])
        followup = followup_html(post, days)
        related = related_html(post, posts)

        nav = []
        if newer:
            nav.append(
                '<a class="postnav-item" href="%s.html"><span>다음 글</span><strong>%s</strong></a>'
                % (newer["slug"], esc(newer["title"]))
            )
        if older:
            nav.append(
                '<a class="postnav-item is-prev" href="%s.html"><span>이전 글</span><strong>%s</strong></a>'
                % (older["slug"], esc(older["title"]))
            )
        nav_html_block = '<nav class="postnav" aria-label="글 이동">%s</nav>' % "".join(nav) if nav else ""

        updated = (
            '<span class="dot">·</span><span>수정 %s</span>' % fmt_date_short(post["updated"])
            if post["updated"]
            else ""
        )
        body = f"""<article class="post">
  <div class="wrap post-layout">
   <div class="post-main">
    <header class="post-head">
      <p class="crumb"><a href="../index.html">홈</a> <span aria-hidden="true">/</span> <a href="../category/{cat["key"]}.html">{cat["name"]}</a></p>
      <span class="tag tag-{cat["key"]}">{cat["name"]}</span>
      <h1>{esc(post["title"])}</h1>
      <p class="post-lede">{esc(post["lede"] or post["summary"])}</p>
      <div class="post-meta">
        <time datetime="{post["date"]}">{fmt_date(post["date"])}</time>
        <span class="dot">·</span><span>약 {reading_time(post["body_text"])}분</span>
        <span class="dot">·</span><span>{esc(SITE["editor"])}</span>
        {updated}
      </div>
      {post_badge_html(post)}
    </header>
    {toc_mobile}
    {key_points_html(post)}
    {followup}
    <div class="post-body">
{post["body_html"].replace(REL_IMAGE, "../")}
    </div>
    {post_ebook_html()}
    <div class="post-disclaimer">
      <h2>투자 유의사항</h2>
      <p>{esc(DISCLAIMER)}</p>
    </div>
    {nav_html_block}
    {related}
    <p class="back-link"><a href="../index.html">← 전체 글 목록으로</a></p>
   </div>
   {toc}
  </div>
</article>"""
        html_doc = page_html(
            post["title"],
            post["summary"] or post["title"],
            body,
            "../",
            cat["key"],
            "posts/%s.html" % post["slug"],
            body_class="page-post",
            og_type="article",
            robots="noindex,follow" if is_index_quiet(post) else "index,follow",
        )
        files.append(("posts/%s.html" % post["slug"], html_doc))
    return files


def build_pages(pages):
    files = []
    for page in pages:
        toc, toc_mobile = toc_parts(page["body_html"])
        body = f"""<article class="post">
  <div class="wrap post-layout">
   <div class="post-main">
    <header class="post-head">
      <p class="crumb"><a href="index.html">홈</a> <span aria-hidden="true">/</span> {esc(page["title"])}</p>
      <h1>{esc(page["title"])}</h1>
      <p class="post-lede">{esc(page["lede"] or page["summary"])}</p>
      <div class="post-meta"><span>최종 정리 {fmt_date(page["updated"] or page["date"])}</span></div>
    </header>
    {toc_mobile}
    <div class="post-body">
{page["body_html"].replace(REL_IMAGE, "")}
    </div>
   </div>
   {toc}
  </div>
</article>"""
        files.append(
            (
                "%s.html" % page["slug"],
                page_html(page["title"], page["summary"] or page["title"], body, "", "", "%s.html" % page["slug"]),
            )
        )
    return files


def _sitemap_lastmod(value):
    """사이트맵 <lastmod>를 W3C Datetime(ISO 8601) 형식으로 정규화한다.

    프런트매터의 "YYYY-MM-DD HH:MM"을 그대로 넣으면 공백과 시간대 누락으로
    구글이 날짜를 무효로 처리하므로, "YYYY-MM-DDTHH:MM:00+09:00"으로 바꾼다.
    날짜만 있는 값과 이미 ISO 형식인 값은 그대로 둔다."""
    value = (value or "").strip()
    m = re.match(r"^(\d{4}-\d{2}-\d{2})[ ](\d{2}:\d{2})(?::(\d{2}))?$", value)
    if m:
        return "%sT%s:%s+09:00" % (m.group(1), m.group(2), m.group(3) or "00")
    return value


def build_sitemap(posts, pages):
    today = date.today().isoformat()
    urls = [("", today, "1.0"), ("archive.html", today, "0.7"), ("about.html", today, "0.6"), ("privacy.html", today, "0.4")]
    for cat in CATEGORIES:
        urls.append(("category/%s.html" % cat["key"], today, "0.7"))
    for p in posts:
        if is_index_quiet(p):
            continue
        urls.append(("posts/%s.html" % p["slug"], p["updated"] or p["date"], "0.8"))
    for p in pages:
        if p["slug"] in ("about", "privacy"):
            continue
        urls.append(("%s.html" % p["slug"], p["updated"] or p["date"], "0.5"))

    items = []
    for path, lastmod, prio in urls:
        loc = SITE["base_url"] + ("/" + path if path else "/")
        items.append(
            "  <url>\n    <loc>%s</loc>\n    <lastmod>%s</lastmod>\n    <priority>%s</priority>\n  </url>"
            % (loc, _sitemap_lastmod(lastmod), prio)
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(items)
        + "\n</urlset>\n"
    )


def build_robots():
    return (
        "User-agent: *\n"
        "Allow: /\n"
        "\n"
        "# Naver search crawler (Yeti)\n"
        "User-agent: Yeti\n"
        "Allow: /\n"
        "\n"
        "# Google search and AdSense crawlers\n"
        "User-agent: Googlebot\n"
        "Allow: /\n"
        "\n"
        "User-agent: Mediapartners-Google\n"
        "Allow: /\n"
        "\n"
        "# AI search crawlers (allowed for AI search exposure, 2026-12-22)\n"
        "User-agent: OAI-SearchBot\n"
        "Allow: /\n"
        "\n"
        "User-agent: ChatGPT-User\n"
        "Allow: /\n"
        "\n"
        "User-agent: GPTBot\n"
        "Allow: /\n"
        "\n"
        "User-agent: Claude-SearchBot\n"
        "Allow: /\n"
        "\n"
        "User-agent: Claude-User\n"
        "Allow: /\n"
        "\n"
        "User-agent: ClaudeBot\n"
        "Allow: /\n"
        "\n"
        "User-agent: PerplexityBot\n"
        "Allow: /\n"
        "\n"
        "User-agent: Perplexity-User\n"
        "Allow: /\n"
        "\n"
        "User-agent: Google-Extended\n"
        "Allow: /\n"
        "\n"
        "Sitemap: %s/sitemap.xml\n" % SITE["base_url"]
    )


def _feed_pubdate(post):
    """RSS 발행 시각 — 프런트매터/슬러그에서 실제 발행 시각을 가져온다.

    시각 정보가 전혀 없는 글만 09:00으로 둔다(과거 글 호환)."""
    stamp = post_stamp(post)
    day = stamp["day"]
    time = stamp["time"] or "09:00"
    return datetime.strptime("%s %s" % (day, time), "%Y-%m-%d %H:%M").strftime(
        "%a, %d %b %Y %H:%M:00 +0900"
    )


def build_feed(posts):
    entries = []
    feed_posts = [p for p in posts if not is_index_quiet(p)][:20]
    for p in feed_posts:
        url = "%s/posts/%s.html" % (SITE["base_url"], p["slug"])
        entries.append(
            "  <item>\n"
            "    <title>%s</title>\n"
            "    <link>%s</link>\n"
            "    <guid isPermaLink=\"true\">%s</guid>\n"
            "    <pubDate>%s</pubDate>\n"
            "    <description>%s</description>\n"
            "  </item>"
            % (
                html.escape(p["title"]),
                url,
                url,
                _feed_pubdate(p),
                html.escape(p["summary"]),
            )
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0">\n<channel>\n'
        "  <title>%s</title>\n"
        "  <link>%s/</link>\n"
        "  <description>%s</description>\n"
        "  <language>ko</language>\n"
        "%s\n"
        "</channel>\n</rss>\n"
        % (
            html.escape(SITE["name"]),
            SITE["base_url"],
            html.escape(SITE["description"]),
            "\n".join(entries),
        )
    )


def build_ads_txt():
    return "google.com, pub-4638604981559976, DIRECT, f08c47fec0942fa0\n"


def build_404():
    body = """<section class="page-head">
  <div class="wrap">
    <p class="eyebrow">404</p>
    <h1>주소를 찾을 수 없습니다</h1>
    <p class="lede">페이지가 이동되었거나 주소가 바뀌었습니다. 아래에서 다시 찾아보세요.</p>
    <p class="back-link"><a href="/index.html">← 홈으로</a></p>
  </div>
</section>"""
    return page_html(
        "페이지를 찾을 수 없습니다",
        "요청한 페이지를 찾을 수 없습니다.",
        body,
        "/",
        "",
        "404.html",
        robots="noindex,follow",
    )


def copy_assets():
    dst = os.path.join(ROOT, "static", "style.css")
    if not os.path.exists(dst):
        raise SystemExit("static/style.css 가 없습니다.")
    # assets 는 리포지토리에 그대로 두므로 복사하지 않는다.


def main():
    posts, pages = load_content()
    if not posts:
        raise SystemExit("content/ 에 글이 없습니다.")

    write(os.path.join(ROOT, "index.html"), build_index(posts))
    write(os.path.join(ROOT, "archive.html"), build_archive(posts))
    for cat in CATEGORIES:
        write(os.path.join(ROOT, "category", "%s.html" % cat["key"]), build_category(posts, cat))
    for path, doc in build_posts(posts):
        write(os.path.join(ROOT, path), doc)
    for path, doc in build_pages(pages):
        write(os.path.join(ROOT, path), doc)
    write(os.path.join(ROOT, "sitemap.xml"), build_sitemap(posts, pages))
    write(os.path.join(ROOT, "robots.txt"), build_robots())
    write(os.path.join(ROOT, "feed.xml"), build_feed(posts))
    write(os.path.join(ROOT, "404.html"), build_404())
    write(os.path.join(ROOT, "ads.txt"), build_ads_txt())
    write(os.path.join(ROOT, ".nojekyll"), "")

    print("빌드 완료: 글 %d편, 페이지 %d개" % (len(posts), len(pages)))
    for p in posts:
        print("  - posts/%s.html  (%s, %s)" % (p["slug"], p["date"], CAT_BY_KEY[p["category"]]["name"]))


if __name__ == "__main__":
    main()
