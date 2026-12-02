# 종목노트 (Jongmok Note)

공시·뉴스·공개 데이터를 바탕으로 시장 지표와 상장사 실적을 정리하는 주식 리서치 아카이브입니다.
GitHub Pages로 배포되는 순수 정적 사이트이며, 외부 라이브러리나 빌드 도구 없이 파이썬 표준 라이브러리만으로 빌드합니다.

- 사이트: https://mjs5990-dev.github.io/
- 모든 자료는 정보 제공 목적이며 투자 자문·권유가 아닙니다.

## 구조

```
content/            글과 고정 페이지 (마크다운 + 프런트매터)
  *.md              글 (type 생략 시 post)
  pages/*.md        고정 페이지 (type: page)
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
굵게(`**`), 기울임(`*`), 인라인 코드, 링크.

## 빌드

```bash
python3 build.py
```

## 배포

`main` 브랜치에 푸시하면 GitHub Pages가 루트(`/`)에서 그대로 서비스합니다.
`.nojekyll` 파일이 포함되어 있어 Jekyll 처리를 거치지 않습니다.
