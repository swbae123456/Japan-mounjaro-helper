#!/usr/bin/env python3
"""Build the English SEO pages (/en/) from the Korean source pages.

For every configured page this script:
  1. takes the Korean page (the single source of truth for markup + app logic),
  2. swaps the <head> metadata for an English block (title, description, canonical,
     hreflang, OG/Twitter, JSON-LD) and marks <html lang="en" data-page-lang="en">,
  3. rewrites relative asset paths to root-absolute ones so nothing 404s from /en/,
  4. pre-renders the page in headless Chromium at 390 px with the app in English, and
     saves the rendered DOM as the static English page — so crawlers get real English
     text and visitors see English on the first paint (no Korean flash).

Re-run after changing the Korean page:  python3 tools/build_en_pages.py
Requires: python3 with playwright (chromium installed).

This copy builds the /Japan-mounjaro-helper/en/ page; the same script ships in the
swbae123456.github.io repo for the other four pages.
"""
from __future__ import annotations

import functools
import http.server
import os
import tempfile
import json
import posixpath
import re
import socketserver
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

REPO = Path(__file__).resolve().parents[1]
ORIGIN = 'https://jpsave.com'

PAGES = [
    {
        'ko': 'index.html',
        'base': 'Japan-mounjaro-helper',
        'slug': 'en',
        'title': 'Japan Mounjaro Clinics — Prices, Import, Booking',
        'desc': ('Mounjaro prices from 11 clinics in Japan, booking routes, the 100 g ice-pack rule, '
                 'the US$800 allowance and Tsushima pickup. Information only.'),
        'og_title': 'Japan Mounjaro Clinics — 11 clinics, prices, import',
        'og_desc': ('Published self-pay prices from 11 clinics in Japan, the carry-on ice-pack rule, the '
                    'US$800 allowance and Tsushima pickup. Information only — no clinic referrals.'),
        'tw_title': 'Japan Mounjaro Clinics Compared — prices & import guide',
        'tw_desc': '11 clinics with published self-pay prices · carry-on ice-pack rule · US$800 allowance · Tsushima pickup.',
        'site_name': 'Japan Mounjaro Visit Helper',
        'app_type': 'WebApplication',
        'app_name': 'Japan Mounjaro Visit Helper',
        'app_alt': '일본 마운자로 절약 도우미',
        'app_desc': ('Self-pay prices published by 11 mounjaro clinics in Tokyo, Osaka, Fukuoka, Nagoya and '
                     'Sapporo, with consultation fees and booking routes, plus carry-on, duty-free and '
                     'Tsushima pickup preparation. Not a clinic broker, booking agent or medicine advert.'),
        'app_category': 'HealthApplication',
        'og_image': '/Japan-mounjaro-helper/img/og/mounjaro-en.png',
        'og_image_alt': 'Japan Mounjaro Clinics — 11 clinics compared, prices and import',
        'breadcrumb': [
            ('jpsave.com', 'https://jpsave.com/'),
            ('Japan mounjaro visit helper', 'https://jpsave.com/Japan-mounjaro-helper/en/'),
        ],
        'itemlist': {
            'name': 'Japan mounjaro helper — comparison topics',
            'items': [
                ('Published self-pay prices from 11 clinics, by dose', '?tab=clinics'),
                ('Japanese phrases for booking notes', '?tab=booking'),
                ('Clinic, travel and fee cost calculator', '?tab=cost'),
                ('Carry-on and ice-pack checklist', '?tab=import'),
            ],
        },
        'faq': 'jmh',
        'ready': "document.querySelectorAll('#faqList details').length > 5",
    },
]


# ---------------------------------------------------------------- helpers
def absolutize(value: str, base: str) -> str:
    """Turn a relative URL on a page at /<base>/ into a root-absolute path."""
    v = value.strip()
    if not v or v.startswith(('#', '/', 'http:', 'https:', '//', 'data:', 'mailto:', 'tel:', 'javascript:')):
        return value
    if any(t in v for t in ("' +", "+ '", "${", "<", ">", " ")):
        return value  # template / JS expression, handled separately
    root = '/' + (base + '/' if base else '')
    return posixpath.normpath(posixpath.join(root, v))


ATTR_RE = re.compile(r'(?P<pre>\b(?:href|src|data-zoom)=")(?P<val>[^"]*)(?P<post>")')
CSS_URL_RE = re.compile(r'url\((?P<q>["\']?)(?P<val>[^)"\']+)(?P=q)\)')


def rewrite_urls(html: str, base: str) -> str:
    def attr(m):
        return m.group('pre') + absolutize(m.group('val'), base) + m.group('post')

    def css(m):
        return 'url(' + m.group('q') + absolutize(m.group('val'), base) + m.group('q') + ')'

    html = ATTR_RE.sub(attr, html)
    html = CSS_URL_RE.sub(css, html)
    # relative paths built inside JS strings
    if base:
        html = html.replace('"img/', '"' + '/' + base + '/img/')
        html = html.replace("'img/", "'" + '/' + base + '/img/')
    html = html.replace("fetch('cards.json'", "fetch('/pokemon-cards/cards.json'")
    html = html.replace("fetch('./clinics.json'", "fetch('/Japan-mounjaro-helper/clinics.json'")
    html = html.replace("register('./sw.js')", "register('/Japan-mounjaro-helper/sw.js')")
    return html


def split_doc(html: str):
    m = re.search(r'<head>(.*?)</head>', html, re.S)
    if not m:
        raise SystemExit('no <head> found')
    head = m.group(1)
    rest = html[m.end():]
    bm = re.search(r'<body([^>]*)>(.*)</body>', rest, re.S)
    if not bm:
        raise SystemExit('no <body> found')
    return head, bm.group(1), bm.group(2)


def keep_head_lines(head: str):
    """Head lines worth keeping: charset, viewport, verification, theme, icons, preloads."""
    out, skip_ld, skip_router = [], False, False
    for line in head.split('\n'):
        s = line.strip()
        if skip_router:
            if '<!-- /lang-router -->' in s:
                skip_router = False
            continue
        if '<!-- lang-router' in s:
            skip_router = True
            continue
        if skip_ld:
            if '</script>' in s:
                skip_ld = False
            continue
        if s.startswith('<script type="application/ld+json">'):
            if '</script>' not in s:
                skip_ld = True
            continue
        if re.match(r'<title>', s):
            continue
        if re.match(r'<meta name="description"', s):
            continue
        if re.match(r'<link rel="canonical"', s):
            continue
        if re.match(r'<link rel="alternate" hreflang=', s):
            continue
        if re.match(r'<meta (property|name)="(og|twitter):', s):
            continue
        out.append(line)
    return out


def en_head(cfg) -> str:
    ko_url = ORIGIN + '/' + (cfg['base'] + '/' if cfg['base'] else '')
    en_url = ko_url + cfg['slug'] + '/'
    img_url = ORIGIN + cfg['og_image'] if cfg['og_image'].startswith('/') else cfg['og_image']
    ko_lines = keep_head_lines(cfg['_head'])
    # drop the router script block that sits in the Korean head
    ko_lines = [ln for ln in ko_lines if 'lang-router' not in ln]
    block = f"""<title>{cfg['title']}</title>
<meta name="description" content="{cfg['desc']}">
<link rel="canonical" href="{en_url}">
<link rel="alternate" hreflang="ko" href="{ko_url}">
<link rel="alternate" hreflang="en" href="{en_url}">
<link rel="alternate" hreflang="x-default" href="{ko_url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{cfg['site_name']}">
<meta property="og:title" content="{cfg['og_title']}">
<meta property="og:description" content="{cfg['og_desc']}">
<meta property="og:url" content="{en_url}">
<meta property="og:locale" content="en_US">
<meta property="og:locale:alternate" content="ko_KR">
<meta property="og:image" content="{img_url}">
<meta property="og:image:type" content="image/png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{cfg['og_image_alt']}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{cfg['tw_title']}">
<meta name="twitter:description" content="{cfg['tw_desc']}">
<meta name="twitter:image" content="{img_url}">
<meta name="twitter:image:alt" content="{cfg['og_image_alt']}">
<script type="application/ld+json">__LDJSON__</script>"""
    # insert the English block right after the viewport line, then the rest
    lines, inserted = [], False
    for ln in ko_lines:
        lines.append(ln)
        if not inserted and 'name="viewport"' in ln:
            lines.append(block)
            inserted = True
    if not inserted:
        lines.insert(0, block)
    return '\n'.join(lines)


def build_ldjson(cfg, en_url: str, faq) -> str:
    ko_url = ORIGIN + '/' + (cfg['base'] + '/' if cfg['base'] else '')
    graph = [{
        '@type': cfg['app_type'],
        '@id': en_url + ('#website' if cfg['app_type'] == 'WebSite' else '#webapp'),
        'url': en_url,
        'name': cfg['app_name'],
        'alternateName': cfg['app_alt'],
        'description': cfg['app_desc'],
        'inLanguage': ['en', 'ko'],
        'isAccessibleForFree': True,
    }]
    if cfg['app_type'] == 'WebSite':
        graph[0]['publisher'] = {
            '@type': 'Organization', '@id': ORIGIN + '/#org', 'name': 'jpsave.com',
            'url': ORIGIN + '/', 'logo': ORIGIN + '/jpsave-logo.png',
            'sameAs': 'https://github.com/swbae123456/Japan-mounjaro-helper',
        }
    else:
        graph[0].update({
            'applicationCategory': cfg.get('app_category', 'UtilitiesApplication'),
            'operatingSystem': 'Any (web browser)',
            'browserRequirements': 'Requires JavaScript',
            'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'KRW'},
        })
    if faq:
        graph.append({
            '@type': 'FAQPage',
            '@id': en_url + '#faq',
            'inLanguage': 'en',
            'mainEntity': [{
                '@type': 'Question',
                'name': q['q'],
                'acceptedAnswer': {'@type': 'Answer', 'text': q['a']},
            } for q in faq],
        })
    crumb = cfg.get('breadcrumb')
    if crumb:
        graph.append({
            '@type': 'BreadcrumbList',
            '@id': en_url + '#breadcrumb',
            'itemListElement': [
                {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': _ld_url(u, en_url)}
                for i, (n, u) in enumerate(crumb)
            ],
        })
    ilist = cfg.get('itemlist')
    if ilist:
        graph.append({
            '@type': 'ItemList',
            '@id': en_url + '#compare',
            'name': ilist['name'],
            'numberOfItems': len(ilist['items']),
            'itemListElement': [
                {'@type': 'ListItem', 'position': i + 1, 'name': n, 'url': _ld_url(u, en_url)}
                for i, (n, u) in enumerate(ilist['items'])
            ],
        })
    data = {'@context': 'https://schema.org', '@graph': graph}
    return json.dumps(data, ensure_ascii=False, indent=2)


def _ld_url(u: str, en_url: str) -> str:
    """Fully-qualified URL for a structured-data entry: '?tab=x' follows the page itself."""
    if u.startswith('?'):
        return en_url + u
    if u.startswith('http'):
        return u
    return ORIGIN + u


FAQ_JS = r"""
(kind) => {
  const clean = (s) => (s || '').replace(/\s+/g, ' ').trim();
  const out = [];
  if (kind === 'qa') {
    document.querySelectorAll('details').forEach((d) => {
      const q = d.querySelector('.qa-qe'), a = d.querySelector('.qa-be');
      if (q && a) out.push({ q: clean(q.textContent), a: clean(a.textContent) });
    });
  } else if (kind === 'jmh') {
    document.querySelectorAll('#faqList details').forEach((d) => {
      const s = d.querySelector('summary'), b = d.querySelector('.faq-body');
      if (!s || !b) return;
      const c = s.cloneNode(true);
      c.querySelectorAll('.idx,.chev').forEach((x) => x.remove());
      out.push({ q: clean(c.textContent), a: clean(b.textContent) });
    });
  }
  return out;
}
"""


def serve(root: Path):
    # The page lives under /Japan-mounjaro-helper/ on jpsave.com, so mount the repo at that
    # path in a throwaway directory: absolute asset paths then resolve exactly as live.
    mount = tempfile.mkdtemp(prefix='jmh-serve-')
    os.symlink(root, os.path.join(mount, 'Japan-mounjaro-helper'))
    # 인피드 실사 카드 레일의 사진은 jpsave.com/shopping/img/prep/... 루트 절대경로를 쓰고,
    # 상단 퀵 스위처 아이콘도 jpsave.com 루트의 공용 자산이다.
    # 라이브에서는 jpsave.com 루트 저장소가 응답하므로, 로컬 프리렌더에서도 같은 경로가
    # 풀리도록 형제 체크아웃(swbae123456-github-io)의 공용 폴더를 마운트에 연결한다.
    for cand in (root.parent / 'swbae123456-github-io', root.parent.parent / 'projects' / 'swbae123456-github-io'):
        if (cand / 'shopping' / 'img' / 'prep').is_dir():
            for name in ('shopping', 'img', 'pokemon-cards'):
                os.symlink(cand / name, os.path.join(mount, name))
            if (cand / 'jpsave-logo.png').exists():
                os.symlink(cand / 'jpsave-logo.png', os.path.join(mount, 'jpsave-logo.png'))
            break
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=mount)
    httpd = socketserver.ThreadingTCPServer(('127.0.0.1', 0), handler)
    httpd.daemon_threads = True
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, httpd.server_address[1]


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else None
    httpd, port = serve(REPO)
    print('serving', REPO, 'on', port)
    problems = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            for cfg in PAGES:
                if only and only not in cfg['ko']:
                    continue
                ko_path = REPO / cfg['ko']
                ko_html = ko_path.read_text(encoding='utf-8')
                head, body_attrs, _ = split_doc(ko_html)
                cfg['_head'] = head
                en_path = ko_path.parent / cfg['slug'] / 'index.html'
                en_path.parent.mkdir(parents=True, exist_ok=True)

                # stage: Korean body + English head, so the app runs in English at the real URL
                stage = ('<!DOCTYPE html>\n<html lang="en" data-page-lang="en">\n<head>\n'
                         + en_head(cfg) + '\n</head>\n<body' + body_attrs + '>'
                         + KO_BODY(ko_html) + '</body>\n</html>\n')
                en_path.write_text(rewrite_urls(stage, cfg['base']), encoding='utf-8')

                ctx = browser.new_context(viewport={'width': 390, 'height': 844},
                                          device_scale_factor=2, is_mobile=True, has_touch=True,
                                          locale='en-US', timezone_id='Asia/Seoul')
                # 광고 스크립트가 숨김 <ins>·iframe을 DOM에 주입해 정적 HTML에 남지 않도록 차단
                ctx.route(re.compile(r'googlesyndication\.com|doubleclick\.net|googletagservices\.com|googleadservices\.com'),
                          lambda route: route.abort())
                page = ctx.new_page()
                errs = []
                page.on('console', lambda m, e=errs: e.append(m.text) if m.type == 'error' else None)
                page.on('pageerror', lambda ex, e=errs: e.append('pageerror: ' + str(ex)))
                url = f'http://127.0.0.1:{port}/{cfg["base"] + "/" if cfg["base"] else ""}{cfg["slug"]}/'
                page.goto(url, wait_until='load', timeout=45000)
                page.wait_for_function(cfg['ready'], timeout=20000)
                page.wait_for_timeout(600)
                faq = page.evaluate(FAQ_JS, cfg['faq']) if cfg['faq'] else []
                # 방문자 배지 숫자는 이 순간의 스냅숏일 뿐이므로 정적 HTML에는 남기지 않는다
                page.evaluate("document.querySelectorAll('#visitBadge').forEach(function(e){e.hidden=true;});document.querySelectorAll('#visitText').forEach(function(e){e.textContent='';})")
                en_url = ORIGIN + '/' + (cfg['base'] + '/' if cfg['base'] else '') + cfg['slug'] + '/'
                body_html = page.evaluate('document.body.innerHTML')
                attrs = page.evaluate(
                    "Array.from(document.body.attributes).map(a => a.name + '=\"' + a.value + '\"').join(' ')")
                ctx.close()

                page_html = ('<!DOCTYPE html>\n<html lang="en" data-page-lang="en">\n<head>\n'
                             + en_head(cfg).replace('__LDJSON__', build_ldjson(cfg, en_url, faq))
                             + '\n</head>\n<body ' + attrs + '>' + body_html + '</body>\n</html>\n')
                page_html = rewrite_urls(page_html, cfg['base'])
                en_path.write_text(page_html, encoding='utf-8')
                size = en_path.stat().st_size
                print(f'built {en_path.relative_to(REPO)}  {size/1024:.0f} KB  faq={len(faq)}  '
                      f'console_errors={len(errs)}')
                if errs:
                    problems.append((cfg['ko'], errs[:5]))
            browser.close()
    finally:
        httpd.shutdown()

    if problems:
        print('\n!! console errors during pre-render:')
        for ko, errs in problems:
            print(' ', ko, errs)
        return 1
    print('\nOK')
    return 0


def KO_BODY(html: str) -> str:
    return re.search(r'<body([^>]*)>(.*)</body>', html, re.S).group(2)


if __name__ == '__main__':
    sys.exit(main())
