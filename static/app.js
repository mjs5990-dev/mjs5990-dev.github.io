/* ==========================================================================
   수급맥 — 화면 동작 (테마 전환 · 모바일 메뉴 · 검색/필터 · 읽기 진행률 ·
   목차 스크롤 추적 · 이미지 라이트박스 · 맨 위로)
   외부 라이브러리 없음. 모든 기능은 없어도 읽고 찾을 수 있게 만들었습니다.
   ========================================================================== */
(function () {
  'use strict';

  var root = document.documentElement;
  var header = document.getElementById('siteHeader');
  var THEME_KEY = 'sm-theme';

  /* ---------- 라이트 / 다크 테마 ---------- */

  function systemTheme() {
    return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches
      ? 'dark'
      : 'light';
  }

  function paintTheme(theme) {
    root.setAttribute('data-theme', theme);
    var meta = document.getElementById('metaTheme');
    if (meta) meta.setAttribute('content', theme === 'dark' ? '#070c15' : '#ffffff');
    var btn = document.getElementById('themeToggle');
    if (btn) {
      btn.setAttribute('aria-pressed', theme === 'dark' ? 'true' : 'false');
      btn.setAttribute('aria-label', theme === 'dark' ? '라이트 모드로 전환' : '다크 모드로 전환');
      btn.setAttribute('title', theme === 'dark' ? '라이트 모드로 전환' : '다크 모드로 전환');
    }
  }

  var theme = root.getAttribute('data-theme') || systemTheme();
  paintTheme(theme);

  var themeToggle = document.getElementById('themeToggle');
  if (themeToggle) {
    themeToggle.addEventListener('click', function () {
      theme = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      paintTheme(theme);
      try { localStorage.setItem(THEME_KEY, theme); } catch (e) {}
    });
  }

  /* ---------- 모바일 메뉴 ---------- */

  var navToggle = document.getElementById('navToggle');
  if (header && navToggle) {
    var setOpen = function (open) {
      header.classList.toggle('is-open', open);
      navToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
      navToggle.setAttribute('aria-label', open ? '메뉴 닫기' : '메뉴 열기');
    };
    navToggle.addEventListener('click', function () {
      setOpen(!header.classList.contains('is-open'));
    });
    Array.prototype.forEach.call(header.querySelectorAll('.nav a'), function (link) {
      link.addEventListener('click', function () { setOpen(false); });
    });
    document.addEventListener('click', function (e) {
      if (header.classList.contains('is-open') && !header.contains(e.target)) setOpen(false);
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') setOpen(false);
    });
    window.addEventListener('resize', function () {
      if (window.innerWidth > 900) setOpen(false);
    });
  }

  /* ---------- 검색 · 카테고리 필터 ---------- */

  var grid = document.getElementById('postGrid');
  if (grid) {
    var input = document.getElementById('postSearch');
    var clearBtn = document.getElementById('searchClear');
    var status = document.getElementById('filterStatus');
    var emptyState = document.getElementById('noResults');
    var chips = Array.prototype.slice.call(document.querySelectorAll('.chip[data-cat]'));
    var cards = Array.prototype.slice.call(grid.querySelectorAll('.card'));
    var filterCats = grid.getAttribute('data-filter-cats') === 'true';
    var state = { q: '', cat: 'all' };

    function compact(text) {
      return (text || '').toLowerCase().replace(/[\s\u00a0]+/g, '');
    }

    Array.prototype.forEach.call(cards, function (card) {
      card.__hay = (card.getAttribute('data-search') || '').toLowerCase();
      card.__compact = compact(card.__hay);
    });

    function apply() {
      var q = state.q.trim().toLowerCase();
      var qc = compact(q);
      var tokens = q.split(/\s+/).filter(Boolean);
      var shown = 0;

      cards.forEach(function (card) {
        var okCat = state.cat === 'all' || card.getAttribute('data-cat') === state.cat;
        var okQ = !q ||
          (qc && card.__compact.indexOf(qc) > -1) ||
          tokens.every(function (t) { return card.__hay.indexOf(t) > -1; });
        var ok = okCat && okQ;
        card.hidden = !ok;
        if (ok) shown += 1;
      });

      if (emptyState) emptyState.hidden = shown !== 0;
      if (status) {
        status.textContent = (q || state.cat !== 'all')
          ? '검색 결과 ' + shown + '편'
          : '전체 ' + cards.length + '편';
      }
      if (clearBtn) clearBtn.hidden = !q;
    }

    if (input) {
      input.addEventListener('input', function () {
        state.q = input.value || '';
        apply();
      });
      input.addEventListener('keydown', function (e) {
        if (e.key === 'Escape') {
          input.value = '';
          state.q = '';
          apply();
        }
      });
      document.addEventListener('keydown', function (e) {
        if (e.key !== '/' || e.metaKey || e.ctrlKey || e.altKey) return;
        var tag = (document.activeElement && document.activeElement.tagName) || '';
        if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;
        e.preventDefault();
        input.focus();
      });
    }

    if (clearBtn && input) {
      clearBtn.addEventListener('click', function () {
        input.value = '';
        state.q = '';
        apply();
        input.focus();
      });
    }

    if (filterCats) {
      chips.forEach(function (chip) {
        chip.addEventListener('click', function (e) {
          e.preventDefault();
          state.cat = chip.getAttribute('data-cat') || 'all';
          chips.forEach(function (c) { c.classList.toggle('is-on', c === chip); });
          apply();
        });
      });
    }

    apply();
  }

  /* ---------- 읽기 진행률 · 헤더 그림자 · 맨 위로 ---------- */

  var bar = document.getElementById('readBar');
  var toTop = document.getElementById('toTop');
  var tocLinks = Array.prototype.slice.call(document.querySelectorAll('.post-toc .toc-list a'));
  var tocItems = [];
  var tocPct = document.getElementById('tocPct');
  var tocCurrent = document.getElementById('tocCurrent');

  if (tocLinks.length) {
    Array.prototype.forEach.call(tocLinks, function (link, i) {
      var href = link.getAttribute('href') || '';
      var id = href.charAt(0) === '#' ? decodeURIComponent(href.slice(1)) : '';
      var el = id ? document.getElementById(id) : null;
      if (el) tocItems.push({ link: link, el: el, id: id, i: i });
      link.addEventListener('click', function () {
        var details = document.getElementById('tocMobile');
        if (details && details.open) details.open = false;
      });
    });
  }

  if (toTop) {
    toTop.addEventListener('click', function () {
      window.scrollTo({ top: 0, behavior: 'smooth' });
    });
  }

  var ticking = false;

  function onFrame() {
    ticking = false;
    var y = window.pageYOffset || document.documentElement.scrollTop || 0;
    var doc = document.documentElement;
    var max = doc.scrollHeight - window.innerHeight;
    var pct = max > 0 ? Math.min(1, Math.max(0, y / max)) : 0;

    if (header) header.classList.toggle('is-scrolled', y > 6);
    if (toTop) toTop.classList.toggle('is-visible', y > 700);
    if (bar) bar.style.transform = 'scaleX(' + pct.toFixed(4) + ')';
    if (tocPct) tocPct.textContent = Math.round(pct * 100) + '%';

    if (tocItems.length) {
      var line = 130;
      var active = null;
      for (var i = 0; i < tocItems.length; i++) {
        var top = tocItems[i].el.getBoundingClientRect().top;
        if (top - line <= 0) active = tocItems[i];
        else break;
      }
      if (!active) active = null;
      tocItems.forEach(function (item) {
        var on = active && item.id === active.id;
        item.link.classList.toggle('is-current', !!on);
        if (on) item.link.setAttribute('aria-current', 'true');
        else item.link.removeAttribute('aria-current');
      });
      if (tocCurrent) {
        var label = active
          ? active.link.textContent.replace(/\s+/g, ' ').trim()
          : '이 글의 목차';
        if (tocCurrent.textContent !== label) tocCurrent.textContent = label;
      }
    }
  }

  function onScroll() {
    if (!ticking) {
      ticking = true;
      window.requestAnimationFrame(onFrame);
    }
  }

  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', onScroll);
  onFrame();

  /* ---------- 이미지 라이트박스 ---------- */

  var lightbox = document.getElementById('lightbox');
  var lightboxImg = document.getElementById('lightboxImg');
  var lightboxClose = document.getElementById('lightboxClose');
  var lastFocus = null;

  function openLightbox(src, alt) {
    if (!lightbox || !lightboxImg || !src) return;
    lastFocus = document.activeElement;
    lightboxImg.setAttribute('src', src);
    lightboxImg.setAttribute('alt', alt || '');
    lightbox.hidden = false;
    document.body.classList.add('no-scroll');
    if (lightboxClose) lightboxClose.focus();
  }

  function closeLightbox() {
    if (!lightbox || lightbox.hidden) return;
    lightbox.hidden = true;
    lightboxImg.removeAttribute('src');
    document.body.classList.remove('no-scroll');
    if (lastFocus && lastFocus.focus) lastFocus.focus();
  }

  document.addEventListener('click', function (e) {
    var link = e.target.closest ? e.target.closest('a[data-lightbox]') : null;
    if (link) {
      e.preventDefault();
      var img = link.querySelector('img');
      openLightbox(link.getAttribute('href'), img ? img.getAttribute('alt') : '');
      return;
    }
    if (e.target === lightbox || e.target === lightboxClose) closeLightbox();
  });

  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') closeLightbox();
  });

  /* ---------- 시장 스냅샷 60초 갱신은 build.py 가 넣은 스크립트가 담당 ---------- */
})();
