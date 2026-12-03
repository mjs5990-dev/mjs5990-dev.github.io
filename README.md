# 수급맥 (Sugeup Maek)

공시·뉴스·공개 데이터를 바탕으로 시장 지표와 상장사 실적을 정리하는 주식 리서치 아카이브입니다.
GitHub Pages로 배포되는 순수 정적 사이트이며, 외부 라이브러리나 빌드 도구 없이 파이썬 표준 라이브러리만으로 빌드합니다.

- 사이트: https://mjs5990-dev.github.io/
- 모든 자료는 정보 제공 목적이며 투자 자문·권유가 아닙니다.

## 구조

```
content/            글과 고정 페이지 (마크다운 + 프런트매터)
  *.md              글 (type 생략 시 post)
  pages/*.md        고정 페이지 (type: page)
data/market_snapshot.json  메인 상단 시장 스냅샷 (오늘 + 직전 거래일)
static/style.css    사이트 스타일시트 (외부 의존성 없음)
assets/             파비콘 등 정적 자산
build.py            빌드 스크립트
```

빌드 결과로 `index.html`, `posts/*.html`, `category/*.html`, `about.html`, `privacy.html`,
`404.html`, `sitemap.xml`, `robots.txt`, `feed.xml`, `.nojekyll`이 생성됩니다.

## 글 추가하기

`content/` 아래에 마크다운 파일을 하나 만들고 프런트매터를 채운 뒤 빌드하면 됩니다.

```markdown
---
title: "글 제목"
slug: 2026-12-04-example      # 생략하면 파일명 사용
date: 2026-12-04
category: market               # market | stock | macro
summary: "목록과 검색 결과에 노출되는 한두 문장 요약"
lede: "본문 상단에 표시되는 도입 문장 (선택)"
updated: 2026-12-05            # 수정한 경우 (선택)
---
```

지원하는 마크다운: 제목(`#`~`####`), 문단, 목록, 인용, 표, 구분선, 코드블록,
굵게(`**`), 기울임(`*`), 인라인 코드, 링크. 본문의 굵은 글씨는 빨간색으로 표시됩니다.

### 핵심 포인트 박스 (선택)

프런트매터에 `key_points`를 넣으면 제목 아래에 빨간 테두리의 요약 박스가 붙습니다.
항목은 `||`로 구분하고, 숫자는 `**`로 감싸면 빨간 굵은 글씨가 됩니다.

```yaml
key_points: "코스피 **5,465(+2.17%)** — 장중 고점 5,497.88 || 기관 **+7,531억** 순매수"
```

## 메인 시장 스냅샷 갱신

메인 상단의 스냅샷 카드 두 장(오늘 / 직전 거래일 마감)은 `data/market_snapshot.json`
하나로 관리합니다. 발행할 때 이 파일의 숫자와 `as_of`, `updated`만 고치고 빌드하면 됩니다.

- `cards[0]` — 오늘 스냅샷 (`status_kind: live`면 빨간 ‘장중’ 배지)
- `cards[1]` — 직전 거래일 마감 스냅샷
- `quotes[]` — `{name, value, change, dir(up|down|flat), note, key}` · `key: true`면 값이 빨간색
- `flow.items[]` — `{who, value, dir(buy|sell), tag, sub}` · 순매수는 빨강, 순매도는 파랑

배포된 페이지는 60초마다 이 JSON을 다시 읽어, 빌드 없이 JSON만 갱신해도 열려 있는
화면의 숫자가 바뀝니다(서버 시각 기준 캐시 방지 쿼리 사용).

## 빌드

```bash
python3 build.py
```

## 배포

`main` 브랜치에 푸시하면 GitHub Pages가 루트(`/`)에서 그대로 서비스합니다.
`.nojekyll` 파일이 포함되어 있어 Jekyll 처리를 거치지 않습니다.
