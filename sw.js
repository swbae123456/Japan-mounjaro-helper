/* 일본 마운자로 방문 도우미 — Service Worker
 * 전략: 캐시 우선 + 백그라운드 갱신(stale-while-revalidate)
 * index.html(인라인 CSS/JS) + clinics.json(기관 데이터) 구조입니다.
 * v2: 한/영(KO/EN) UI, clinics.json 프리캐시 추가.
 * v3: 7.5mg·10mg 가격순 정렬 · 비교표 용량 전환 추가.
 * v4: 예약 탭 이름 입력 예시를 일반 이름으로 교체(개인정보 흔적 제거).
 * v5: GoatCounter 방문자 통계 스크립트 추가.
 * v6: 상단 헤더 방문자 수 배지(GoatCounter 공개 카운터) 추가.
 * v7: ?lang=en·ko 공유 링크 + 비한국어 브라우저 자동 영어 전환, 클리닉 데이터 3건 정정.
 * v8: 12.5mg 가격순 정렬 · 비교표·계산기 용량 추가, 클라라 3개월 공개가 보강.
 * v9: 상단 방문자 배지를 hits.sh 실시간(오늘·누적) 배지로 교체(GoatCounter 집계 스크립트는 유지).
 * v10: 반입 탭에 쿠팡 파트너스 준비물 카드(보냉팩·아이스팩·보냉파우치, KO 전용 + 수수료 고지)와 클리닉 첫 화면 CTA 추가.
 * v11: 리뉴얼 디자인 반영 — 모바일 우선 팔레트/타이포, 상단 요약 히어로(공개가 통계),
 *      3칸 가격 타일 카드(전체 가격표는 펼치기), 5탭 하단 내비게이션. 기능·데이터는 그대로.
 * v12: 클리닉 탭 맨 위로 '출국 전 기내 반입 체크리스트·준비물' 배너 이동(히어로 위, KO 전용).
 * v13: 그 배너 문구를 두 줄(제목 + (보냉팩·아이스팩·보냉파우치) →)로 정리, 영어 헤더 제목 크기 보정.
 * v14: 그 배너 위치를 히어로 위 → 검색창 아래·기관 카드 위로 이동.
 * v15: 상단 방문자 배지를 hits.sh(새로고침마다 +1) → GoatCounter 순 방문자 수 JSON 알약으로 교체
 *      (중복 제거 · 새로고침으로 카운트가 늘지 않음). GoatCounter 집계 스크립트는 유지.
 * v16: 기술 SEO — canonical·hreflang(KO/EN)·Open Graph·Twitter Card·JSON-LD(WebApplication/FAQPage)
 *      헤드 메타 추가, robots.txt·sitemap.xml 생성. robots.txt·sitemap.xml은 서비스 워커가
 *      가로채지 않고 네트워크로 그대로 보낸다(크롤러가 원본을 받도록).
 * v17: 네이버 서치어드바이저 소유확인 메타태그(naver-site-verification)를 head에 추가.
 * v18: 2026-11-27 가격 재점검 — 모데나 12.5mg·15mg, 재팬넷 15mg 공개가 반영.
 * v19: 커스텀 도메인 jpsave.com 전환(canonical·hreflang·sitemap).
 * v20: jpsave.com 사이트끼리 상호 연결 — 상단 메타 줄 'jpsave.com 홈' 알약과
 *      본문 맨 아래(탭바 위) '포켓몬 카드 시세 레이더' 크로스링크 배너를 추가.
 * v21: 2호 사이트 이름 변경(포켓몬 카드 시세 레이더 → 포켓몬 카드샵 방문 도우미)에
 *      맞춰 크로스링크 배너 문구를 '포켓몬 카드샵 방문 도우미 · 시세 보기 →' 로 교체.
 * v22: 반입 탭에 '일본 방문 전 필수 준비(제휴)' 카드 추가 — eSIM·게이세이 스카이라이너·
 *      APA 호텔 신주쿠 가부키초 타워(3ha.in 경유, KO/EN 공통 + 수수료 고지).
 * v23: 클리닉 첫 화면에 제휴 슬림 점프 배너 추가(반입 체크리스트 배너 바로 아래, KO/EN 공통,
 *      누르면 반입 탭의 제휴 카드(#affPrepCard)로 부드럽게 이동) + 2호 사이트
 *      포켓몬 카드샵 방문 도우미의 카드숍 탭에도 같은 배너.
 * v24: 상단 고정 '퀵 스위처' 1줄 추가 — 🏠 홈·💉 마운자로·🃏 포켓몬·🥃 위스키를
 *      홈을 거치지 않고 1탭으로 이동(현재 사이트는 강조, KO/EN 문구·?lang=en 유지).
 *      상단 메타 줄의 'jpsave.com 홈' 알약은 퀵 스위처의 🏠 홈으로 옮김.
 * v25: 퀵 스위처 확대(알약 높이 24→33px·글자 12→13px·좌우 여백 확대)와
 *      두 번째 알약 이름 변경('포켓몬' → '포켓몬 카드샵', EN 'Card Shops').
 *      바 높이(--qs-h) 35→48px에 맞춰 아래 고정 헤더의 top 오프셋도 같이 올림.
 * v26: 퀵 스위처 서체를 Pretendard로 — 알약 글자 13→14.5px(영어 12.5px·한 줄 유지),
 *      알약 높이 33→36px, 바 높이(--qs-h) 48→52px, 헤더 top 오프셋 동기화.
 *      서체는 오프라인에서도 뜨도록 Pretendard 서브셋(woff2·스위처 12자)을 저장소에 직접 두고
 *      프리캐시에 추가(외부 CDN 미사용).
 * v27: 퀵 스위처에 4호 사이트 '🛒 쇼핑'(/shopping/) 추가 — 5개 알약이 390px 한 줄에 들어가도록
 * v28: 헤더 아래 '중간 큰 탭' 알약 줄(.mid-tabs) 추가 — 하단 5탭과 양방향 동기화, 활성 알약 자동 가운데 정렬
 * v29: 중간 탭 알약 좌우 여백 13px — 390px에서 5탭이 잘리지 않게
 *      알약 글자 14.5→14px(영어 12.5→11.5px·Shop), '포켓몬 카드샵'→'포켓몬'(EN Cards)로 줄임.
 *      라벨 글자(몬·쇼·핑)가 빠지지 않도록 Pretendard 서브셋 재생성.
 * v30: 제휴 카드(제휴·쿠팡)에 52px 썸네일(SVG 미니 카드·로이히 사진)과 한 줄 혜택 문구,
 *      채운 CTA 알약(혜택 보기·쿠팡에서 보기)을 넣어 눈에 띄고 탭하기 쉽게.
 * v31: 클리닉 첫 화면 제휴 슬림 배너를 점선 한 줄 → 흰 카드(모서리 14px)로 교체.
 *      미니 썸네일 3개(eSIM·스카이라이너·APA 호텔) + 두 줄 문구(출국 전 필수 3종 · 할인 예약 /
 *      eSIM · 스카이라이너 · 신주쿠 숙소) + 채운 '혜택 보기 →' 알약. 클릭 동작(반입 탭 전환·
 *      제휴 카드 스크롤)은 그대로.
 * v32: 클리닉 첫 화면 제휴 배너를 '1탭 직행 바'로 교체 — eSIM 할인·스카이라이너·신주쿠 숙소
 *      버튼 3개가 각각 3ha.in 제휴 페이지로 바로 열리고(반입 탭 전환·카드 스크롤 없음),
 *      카드 아래 한 줄 제휴 고지. 퀵 스위처 순서는 홈·쇼핑·마운자로·위스키·포켓몬,
 *      제휴 CTA(제휴·쿠팡)는 사이트 색과 구분되는 주황(#ea580c)으로 통일.
 * v33: 애드센스 심사 대비 — 하단 푸터에 '개인정보처리방침 · 면책고지'(/privacy/) 링크 추가
 *      (jpsave.com 공통 정책 페이지, KO/EN).
 * v34: 실전 팁·FAQ에 롱테일 Q&A 2건 추가(공개가에 진찰료·초진비 포함 여부,
 *      일본어 문구 생성기 활용법) + FAQPage JSON-LD를 화면 Q&A 8건과 일치하게 재생성.
 * v35: 영어 전용 주소 /Japan-mounjaro-helper/en/ 추가 — 같은 앱 셸을 영어로 미리 렌더링한
 *      정적 페이지. 서비스 워커는 /en/ 이동을 셸(index.html)로 덮어쓰지 않고 따로 캐시하며,
 *      오프라인 폴백도 영어 이동이면 en/index.html로 받는다.
 * v36: 검색·공유 유입 개선 — 영어 <title>을 60자 이내로 줄이고(구글 잘림 방지),
 *      페이지별 1200×630 소셜 카드(og:image/twitter:image, summary_large_image)로 교체,
 *      중간 탭이 화면보다 길 때만 보이는 스크롤 안내(가장자리 페이드 + 화살표),
 *      페이지 끝 '다음에 도움되는 도구' 3장 크로스 링크 추가.
 * v37: 메타 설명을 검색 스니펫 길이(영 142자·한 74자)로 줄이고, 지역 칩 줄이
 *      화면보다 길 때만 가장자리 페이드를 넣어 잘린 글자가 어색하지 않게.
 * v38: 방문자 배지가 1,000명을 넘기며 GoatCounter JSON의 얇은 공백(U+202F) 때문에
 *      parseInt가 '1'로 잘리던 문제 수정 — 숫자만 남겨 파싱.
 * v39: 영어 페이지 배지 마크업에 아이콘·숫자 자리(#visitText)가 빠져 빈 알약만 보이던 문제 수정.
 * v40: 대문 카드의 ?tab= 딥링크 진입 지원 + BreadcrumbList·ItemList 구조화 데이터.
 * v41: 도시별 가이드 페이지(/tokyo/·/osaka/·/fukuoka/, /en/ 포함) 추가와 ?region= 딥링크 —
 *      클리닉 탭 지역 칩 아래 '도시별 가이드' 링크, 주소의 region 값을 필터에 반영하고
 *      칩을 누르면 주소도 함께 바뀐다(공유·새로고침 유지).
 * v42: 2026-12-07 마운자로 가격 개정 반영 — 도쿄실크(간다·신주쿠)·모데나 가격
 *      갱신(실크 2.5mg 1개월 8,000→10,700엔 등), 모데나 신규 예약 중지·재팬넷
 *      재고 안내, 폰타나·모데나 공식 페이지 연결(구 링크 404) 수정.
 * v43: 2026-12-14 주간 점검 — 도쿄실크(간다·신주쿠) 10·12.5·15mg 인하, 재팬넷 초진
 *      진찰료 7,260엔·비거주자 수령 재개·대마도 발송 중단, 대미회 채혈 2,200엔,
 *      폰타나 공식 마운자로·한국어 페이지 404(가격 재확인 불가) 반영. 도시 페이지
 *      생성 스크립트에 애드센스 태그 포함(재생성 시 누락 방지).
 * v44: 상단 고정 퀵 스위처를 KREAM 숏컷 아이콘 타일(A안)로 개편 — 둥근 사각 타일(44px) +
 *      선명한 컬러 SVG 아이콘 5종(포켓몬은 빨강·흰색 포켓몬볼) + 아래 라벨, 5열 균등 그리드.
 *      바 높이(--qs-h) 52→78px에 맞춰 아래 고정 헤더 top 오프셋도 같이 올림.
 * v45: 하단 5탭 내비게이션을 2안(듀오톤 채움 SVG 아이콘 + 상단 그라데이션 포인트 바 +
 *      Pretendard 서브셋 fonts/pretendard-nav.woff2)으로 개편.
 * v46: 헤더 아래 중복 중간 큰 탭(.mid-tabs) 제거, 하단 탭바(.tabbar) 아이콘 24px·라벨 확대.
 * v47: 헤더 군더더기 제거 — 제목 아래 부제(#brandSub)와 왼쪽 '정보 도우미 · 알선 아님' 배지(#complianceBtn) 삭제.
 * v48: A안 통합 브랜드 리뉴얼 — 상단 바에 ¥ JP-SAVE 브랜드 헤더 + KO/EN 토글 통합,
 *      숏컷 타일을 #111 젯블랙 활성·#f4f4f6 기본 타일로 통일(마운자로 주사기·위스키
 *      글렌캐런 잔 아이콘 확정), 무채색 에디토리얼 라이트 톤(배경 #f7f7f8·카드 #fff·
 *      헤어라인 #e4e4e7·14px 라운드·블랙 활성 칩·로즈 포인트 #e11d48), 제휴 3버튼
 *      화이트+헤어라인+로즈 도트, 하단 탭바 화이트 반투명+블랙 포인트 바. 바 높이 78→118px.
 * v49: A안 화이트 톤 마감 — 히어로 요약 박스(11곳 한눈에 비교)를 #111 검정에서
 *      흰 카드(#ffffff·1px #e4e4e7·#111 글씨, 안쪽 3칸 #f4f4f6)로 변경, 헤더 아이콘 박스 제거.
 * v50: 카드 테두리 2px 샴페인 골드(#c9a24d) — 히어로 요약 카드·클리닉/예약/반입 등
 *      메인 카드(제휴 카드 제외)와 도시 페이지 클리닉 카드에 적용. 검색창·칩·탭바는 헤어라인 유지.
 * v56: 핵심 용량 가격 하이라이트·한국 대비 SAVE 계산 이동·제휴 태그·클릭 집계.
 * v57: 제휴 3버튼 말줄임 해소.
 * v58: 제휴 버튼 라벨 '철도 할인 · 숙소 특가'.
 * v59: 2026-12-21 주간 점검 — 재팬넷 초진·재진 진찰료와 영문처방전 4,790엔(합계 9,580엔)·대마도
 *      발송 재개·워크인 가능, 모데나 12/30까지 텐진본원 LINE 취소 대기 특별가, 라이트클리닉
 *      마운자로 취급 일시 중지, 도쿄실크 15mg 3개월 154,200엔 정정·연중무휴·온라인 신규 접수 중지.
 * v60: 2026-12-21 P0 정리 — 도시 가이드 JSON-LD dateModified 2026-12-21 갱신, 사이트맵
 *      lastmod·priority 정리, EN 정적 페이지에 섞여 있던 숨김 광고 DOM 잔여물 제거,
 *      EN 빌드 스크립트 광고 차단·연락처 정리.
 * v61: 2026-12-25 클리닉 목록 5번째 카드 뒤 인피드 실사 사진 카드 레일(스카이라이너·eSIM·APA 신주쿠,
 *      /shopping/img/prep/ 루트 절대경로) 추가 · 옛 제휴 박스 정리분 반영.
 * v62: 2026-12-25 크림(KREAM)식 흰 배경 누끼 실물 숏컷 바(홈·쇼핑·마운자로·위스키·포켓몬·명품·시계
 *      6칸 + 활성 탭 골드 밑줄)와 A안 폰트(Pretendard Variable + Plus Jakarta Sans CDN)로 교체.
 *      공용 누끼 아이콘 /img/nav/*.png 6장을 프리캐시에 추가.
 * v63: 2026-12-25 클리닉 첫 화면 제휴 3버튼 바(eSIM·철도·숙소)를 도쿄 최저가 항공권 1줄 실사 카드로 교체
 *      (마이리얼트립 마이링크 https://myrealt.rip/1L8OI89 · 사진 /shopping/img/prep/flight-tokyo.webp).
 * v64: 2026-12-25 클리닉 카드 11곳 상단 좌측 84×62 실사 썸네일(/Japan-mounjaro-helper/img/clinics/*.webp)
 *      + 푸터 사진 출처 1줄. 11장을 프리캐시에 추가.
 * v65: 2026-12-26 크로스링크 '다른 도우미 4곳' + 명품·패션·시계(/luxury/) 카드 추가, 홈 링크 '다섯 도구 한눈에'.
 * v66: 2026-12-26 대마도(쓰시마) 정적 가이드 갱신 — 2026-12-21 주간 점검 기준(재팬넷 발송 재개·폰타나 404),
 *      야마토 対馬比田勝営業所 영업소止め 중단(11/25~)·일본 우체국 우체국留め 칠드ゆうパック 중단(12/1~),
 *      재팬넷 tsushima 플래그 및 대마도 수령 비용 안내 추가.
 * v67: 2026-12-26 재팬넷클리닉(긴자) 옛 수수료 문구 정리 — 비용 탭 안내, 실전팁 FAQ KO/EN,
 *      KO/EN JSON-LD FAQ, 도쿄 도시 페이지 check·EN 팁의 초진·재진·영문 처방전 값을
 *      clinics.json 최신값(각 4,790엔 · 비거주자 합계 9,580엔)으로 통일.
 */
const VERSION = 'v67';
const CACHE = 'jmh-' + VERSION;

const PRECACHE = [
  './',
  './index.html',
  './en/index.html',
  './clinics.json',
  './manifest.json',
  './icon-192.png',
  './icon-512.png',
  './fonts/pretendard-qs.woff2',
  './fonts/pretendard-nav.woff2',
  '/img/nav/home.png',
  '/img/nav/shopping.png',
  '/img/nav/mounjaro.png',
  '/img/nav/whisky.png',
  '/img/nav/pokemon.png',
  '/img/nav/luxury.png',
  './img/clinics/silk_kanda.webp',
  './img/clinics/silk_shinjuku.webp',
  './img/clinics/japannet_ginza.webp',
  './img/clinics/modena_tenjin.webp',
  './img/clinics/fontana_tenjin.webp',
  './img/clinics/daibikai_shinsaibashi.webp',
  './img/clinics/tsuwabuki_suita.webp',
  './img/clinics/shinsen_shibuya.webp',
  './img/clinics/light_osaka.webp',
  './img/clinics/terrasse_nagoya.webp',
  './img/clinics/clara_sapporo.webp'
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE).then((cache) => cache.addAll(PRECACHE)).then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(
        keys.filter((key) => key !== CACHE && key.startsWith('jmh-')).map((key) => caches.delete(key))
      ))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;

  const url = new URL(req.url);
  // 외부 요청(GoatCounter 카운터 JSON·count.js·쿠팡 링크 등)은 캐시하지 않고 네트워크로 그대로 보낸다
  // — 순 방문자 수가 캐시에 가려지지 않도록
  if (url.origin !== self.location.origin) return;

  // 크롤러용 SEO 파일(robots.txt·sitemap.xml)은 가로채지 않는다
  // — 앱 셸(index.html)로 대체 응답되거나 캐시에 남지 않도록 네트워크 결과를 그대로 돌려준다
  const SEO_PATH = /\/(robots\.txt|sitemap\.xml)$/;
  if (SEO_PATH.test(url.pathname)) return;

  // 페이지 이동 요청은 항상 index.html(또는 './')로 응답
  // 영어 주소(/en/)는 별도 셸로 캐시한다 — 한국어 셸을 영어 응답으로 덮어쓰지 않도록.
  if (req.mode === 'navigate' || url.pathname.endsWith('.html') || url.pathname.endsWith('/')) {
    const isEn = /\/en\/(index\.html)?$/.test(url.pathname);
    const shellKey = isEn ? './en/index.html' : './index.html';
    event.respondWith(
      fetch(req)
        .then((res) => {
          const copy = res.clone();
          caches.open(CACHE).then((cache) => cache.put(shellKey, copy));
          return res;
        })
        .catch(() => caches.match(shellKey).then((hit) => hit || caches.match('./index.html')).then((hit) => hit || caches.match('./')))
    );
    return;
  }

  event.respondWith(
    caches.match(req).then((cached) => {
      const network = fetch(req)
        .then((res) => {
          if (res && res.ok && res.type === 'basic') {
            const copy = res.clone();
            caches.open(CACHE).then((cache) => cache.put(req, copy));
          }
          return res;
        })
        .catch(() => cached);
      return cached || network;
    })
  );
});
