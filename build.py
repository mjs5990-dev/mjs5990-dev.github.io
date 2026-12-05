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

CATEGORIES = [
    {
        "key": "market",
        "name": "시장 동향",
        "short": "증시·금리·유가·환율 흐름 정리",
        "desc": "국내외 주요 지수, 금리, 유가, 환율을 마감 수치와 함께 정리합니다. 지표 발표 일정과 다음 이벤트를 함께 기록합니다.",
    },
    {
        "key": "intraday",
        "name": "장중 시황",
        "short": "장중 수급·특징주·테마 흐름",
        "desc": "개장 전 점검과 장중 수급·특징주·테마 흐름을 시간대별로 정리합니다. 상한가·급등 종목의 가격 구조와 거래대금, 오늘 확인할 지표를 함께 기록합니다.",
    },
    {
        "key": "stock",
        "name": "종목 리서치",
        "short": "사업 구조·실적·수주 공시 정리",
        "desc": "상장사의 사업 구조와 분기 실적, 수주·계약 공시 등 공개된 자료를 같은 기준으로 정리합니다.",
    },
    {
        "key": "macro",
        "name": "산업·매크로",
        "short": "산업 데이터와 거시 지표",
        "desc": "산업별 수출입·생산 데이터와 주요 거시 지표를 공개 통계 기준으로 정리합니다.",
    },
    {
        "key": "oversold",
        "name": "과대낙폭 분석",
        "short": "급락 종목의 낙폭 원인과 가격 구조",
        "desc": "거래일마다 크게 밀린 종목을 골라 낙폭의 원인(공시·수급·지수 동반)을 구분하고, 거래대금과 투자자별 수급, 지지·저항 가격대를 공개 데이터로 정리합니다.",
    },
]
CAT_BY_KEY = {c["key"]: c for c in CATEGORIES}

MONTHS = None


# ---------------------------------------------------------------------------
# 작은 유틸
# ---------------------------------------------------------------------------

def read(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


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

    parts = ['<div class="table-wrap"><table>', "<thead><tr>"]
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

        # 코드블록
        if s.startswith("```"):
            i += 1
            buf = []
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(esc(lines[i]))
                i += 1
            i += 1
            out.append("<pre><code>%s</code></pre>" % "\n".join(buf))
            continue

        # 이미지 (한 줄짜리 ![설명](경로) → 캡션 포함 figure)
        m = re.match(r"^!\[([^\]]*)\]\(([^)\s]+)\)$", s)
        if m:
            alt = esc(m.group(1).strip())
            src = esc(m.group(2))
            if not src.startswith(("http://", "https://", "/")):
                src = REL_IMAGE + src.lstrip("./")
            caption = "<figcaption>%s</figcaption>" % inline(alt) if alt else ""
            out.append(
                '<figure class="post-figure"><a class="post-figure-link" href="%s" '
                'target="_blank" rel="noopener"><img src="%s" alt="%s" loading="lazy"></a>%s</figure>'
                % (src, src, alt, caption)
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
    '<rect x="2" y="2" width="28" height="28" rx="7" fill="none" stroke="currentColor" stroke-width="1.6"/>'
    '<path d="M9 22V14M13.5 22V9M18 22V16M22.5 22V12" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/>'
    "</svg>"
)


def nav_html(rel, active=""):
    items = [("index.html", "홈", "home")]
    for cat in CATEGORIES:
        items.append(("category/%s.html" % cat["key"], cat["name"], cat["key"]))
    items.append(("about.html", "소개", "about"))
    out = []
    for href, label, key in items:
        cls = ' class="is-active"' if key == active else ""
        out.append('<a href="%s%s"%s>%s</a>' % (rel, href, cls, label))
    return "".join(out)


def header_html(rel, active=""):
    return f"""<header class="site-header">
  <div class="wrap header-inner">
    <a class="brand" href="{rel}index.html" aria-label="수급맥 홈">
      {LOGO_SVG}
      <span class="brand-text">
        <strong>수급맥</strong>
        <span class="brand-latin">SUGEUP MAEK</span>
      </span>
    </a>
    <nav class="nav" aria-label="주요 메뉴">{nav_html(rel, active)}</nav>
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
        <a href="{rel}privacy.html">개인정보처리방침</a>
        <a href="{rel}feed.xml">RSS</a>
        <a href="{SITE["repo"]}/issues" target="_blank" rel="noopener">정정 요청</a>
      </div>
    </div>
  </div>
  <div class="wrap footer-note">
    <p class="disclaimer">{esc(DISCLAIMER)}</p>
    <p class="copyright">© {SITE["since"]} {esc(SITE["name"])}. 자체 제작 정적 사이트 · GitHub Pages.</p>
  </div>
</footer>"""


SITE["version"] = str(int(os.path.getmtime(os.path.join(STATIC_DIR, "style.css"))))


def page_html(title, description, body, rel, active="", canonical="", extra_head="", body_class="", og_type="website"):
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
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(description)}">
<meta name="author" content="{esc(SITE["editor"])}">
<meta name="robots" content="index,follow">
<link rel="canonical" href="{canonical_url}">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{esc(SITE["name"])}">
<meta property="og:title" content="{esc(full_title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{canonical_url}">
<meta name="theme-color" content="#0e2a47">
<link rel="icon" href="{rel}assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{rel}static/style.css?v={SITE["version"]}">
<link rel="alternate" type="application/rss+xml" title="{esc(SITE["name"])}" href="{rel}feed.xml">
{extra_head}</head>
<body class="{body_class}">
<a class="skip-link" href="#main">본문으로 바로가기</a>
{header_html(rel, active)}
<main id="main">
{body}
</main>
{footer_html(rel)}
</body>
</html>
"""


def post_card(post, rel):
    cat = CAT_BY_KEY.get(post["category"], CATEGORIES[0])
    return f"""<article class="card">
  <a class="card-link" href="{rel}posts/{post["slug"]}.html">
    <div class="card-meta">
      <span class="tag tag-{cat["key"]}">{cat["name"]}</span>
      <time datetime="{post["date"]}">{fmt_date_short(post["date"])}</time>
      <span class="dot">·</span>
      <span>약 {reading_time(post["body_text"])}분</span>
    </div>
    <h2>{esc(post["title"])}</h2>
    <p class="card-summary">{esc(post["summary"])}</p>
    <span class="card-more">읽기 <span aria-hidden="true">→</span></span>
  </a>
</article>"""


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


def latest_series_post(posts):
    """가장 최근 시황 글 — 홈 '지금 읽을 글'의 주인공."""
    best = None
    for post in posts:
        info = series_info(post)
        if not info:
            continue
        if best is None or (info["day"], info["time"]) > (best[1]["day"], best[1]["time"]):
            best = (post, info)
    return best if best else (None, None)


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


def now_reading_html(posts):
    """홈 첫 화면 '지금 읽을 글' — 기준 시각·한 줄 요약·바로가기."""
    post, info = latest_series_post(posts)
    if not post:
        return ""
    stamp = "%s 기준 · %s" % (info["stamp"], info["label"])
    snap_stamp = ((SNAP or {}).get("updated") or "").strip()
    if snap_stamp and snap_stamp > info["stamp"]:
        stamp += " · 장중 스냅샷 %s 갱신" % snap_stamp[11:16]
    return f"""<section class="now-read" aria-labelledby="now-read-line">
  <div class="wrap">
    <a class="now-card" href="posts/{post["slug"]}.html">
      <span class="now-body">
        <span class="now-flag"><span class="now-dot" aria-hidden="true"></span>지금 읽을 글</span>
        <span class="now-stamp">{esc(stamp)}</span>
        <span class="now-line" id="now-read-line">{esc(post_headline(post))}</span>
      </span>
      <span class="now-cta">최신 글 읽기 <span aria-hidden="true">→</span></span>
    </a>
  </div>
</section>"""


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
            "</div>"
            % (
                esc(flow.get("market", "코스피")),
                cid, esc(flow.get("as_of", "")),
                items,
                esc(flow.get("note", "")),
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
    return """<section class="snapshot" aria-labelledby="snap-title">
  <div class="wrap">
    <div class="snapshot-head">
      <h2 id="snap-title">시장 스냅샷</h2>
      <p>오늘 장중 흐름과 직전 거래일 마감을 위에서부터 함께 봅니다. 모든 수치에 기준 시각을 함께 적었습니다.</p>
    </div>
    <div class="snap-stack">%s</div>
    <p class="snapshot-foot">%s <span class="snap-sync">장중에는 60초마다 스냅샷 파일을 다시 확인해 숫자를 갱신합니다 · 마지막 갱신 <span data-snap-updated>%s KST</span></span></p>
  </div>
</section>
%s""" % (
        cards,
        esc(snap.get("footnote", "")),
        esc(snap.get("updated", "")),
        SNAP_SYNC_SCRIPT,
    )


SNAP = load_snapshot()


def build_index(posts):
    cards = "\n".join(post_card(p, "") for p in posts) or '<p class="empty">아직 발행된 글이 없습니다.</p>'
    snap_section = snapshot_html(SNAP)
    now_section = now_reading_html(posts)
    oversold_section = oversold_strip(posts)
    chips = '<a class="chip is-on" href="index.html">전체</a>' + "".join(
        '<a class="chip" href="category/%s.html">%s</a>' % (c["key"], c["name"]) for c in CATEGORIES
    )
    body = f"""<section class="hero">
  <div class="wrap">
    <p class="eyebrow">MARKET ARCHIVE · 공개 데이터 기준</p>
    <h1>시장의 숫자를, 같은 기준으로.</h1>
    <p class="lede">국내외 증시 지표와 상장사의 공시·실적을 공개 자료로 정리해 남깁니다. 해석보다 근거를, 전망보다 수치를 먼저 기록합니다.</p>
    <p class="hero-note">최근 갱신 {fmt_date_short(posts[0]["date"]) if posts else "-"} · 발행 글 {len(posts)}편</p>
  </div>
</section>

{now_section}
{oversold_section}

{snap_section}

<section class="listing">
  <div class="wrap listing-grid">
    <div class="listing-main">
      <div class="listing-head">
        <h2>최근 리서치 노트</h2>
        <div class="chips" role="group" aria-label="카테고리 필터">{chips}</div>
      </div>
      {cards}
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
</section>"""
    return page_html(
        "수급맥 | 공시와 공개 데이터로 정리하는 주식 리서치 아카이브",
        SITE["description"],
        body,
        "",
        "home",
        "",
        body_class="page-home",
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
    <div class="chips" role="group" aria-label="카테고리 필터">{chips}</div>
    {cards}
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


def toc_html(body_html):
    """본문 h2 제목으로 목차를 만든다. 3개 미만이면 목차를 생략한다."""
    heads = re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', body_html)
    heads = [(hid, strip_tags(text)) for hid, text in heads if hid != "투자-유의사항"]
    if len(heads) < 3:
        return ""
    items = "".join('<li><a href="#%s">%s</a></li>' % (hid, esc(text)) for hid, text in heads)
    return '<aside class="post-toc" aria-label="목차"><p class="toc-title">이 글의 목차</p><ol>%s</ol></aside>' % items


def build_posts(posts):
    files = []
    days = series_days(posts)
    for idx, post in enumerate(posts):
        cat = CAT_BY_KEY.get(post["category"], CATEGORIES[0])
        older = posts[idx + 1] if idx + 1 < len(posts) else None
        newer = posts[idx - 1] if idx - 1 >= 0 else None
        toc = toc_html(post["body_html"])
        followup = followup_html(post, days)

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
    </header>
    {key_points_html(post)}
    {followup}
    <div class="post-body">
{post["body_html"].replace(REL_IMAGE, "../")}
    </div>
    <div class="post-disclaimer">
      <h2>투자 유의사항</h2>
      <p>{esc(DISCLAIMER)}</p>
    </div>
    {nav_html_block}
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
        )
        files.append(("posts/%s.html" % post["slug"], html_doc))
    return files


def build_pages(pages):
    files = []
    for page in pages:
        toc = toc_html(page["body_html"])
        body = f"""<article class="post">
  <div class="wrap post-layout">
   <div class="post-main">
    <header class="post-head">
      <p class="crumb"><a href="index.html">홈</a> <span aria-hidden="true">/</span> {esc(page["title"])}</p>
      <h1>{esc(page["title"])}</h1>
      <p class="post-lede">{esc(page["lede"] or page["summary"])}</p>
      <div class="post-meta"><span>최종 정리 {fmt_date(page["updated"] or page["date"])}</span></div>
    </header>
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


def build_sitemap(posts, pages):
    today = date.today().isoformat()
    urls = [("", today, "1.0"), ("about.html", today, "0.6"), ("privacy.html", today, "0.4")]
    for cat in CATEGORIES:
        urls.append(("category/%s.html" % cat["key"], today, "0.7"))
    for p in posts:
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
            % (loc, lastmod, prio)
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
        "Sitemap: %s/sitemap.xml\n" % SITE["base_url"]
    )


def build_feed(posts):
    entries = []
    for p in posts[:20]:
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
                datetime.strptime(date_only(p["date"]), "%Y-%m-%d").strftime("%a, %d %b %Y 09:00:00 +0900"),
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
    return page_html("페이지를 찾을 수 없습니다", "요청한 페이지를 찾을 수 없습니다.", body, "/", "", "404.html")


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
