#!/usr/bin/env python3
"""Build the city guide pages for the Japan Mounjaro helper.

Generates, from clinics.json (the single data source):

    /tokyo/  /osaka/  /fukuoka/            (Korean)
    /en/tokyo/  /en/osaka/  /en/fukuoka/   (English)

Each page lists only that city's clinics with the published one-month prices,
consultation fees, booking route and language support, plus city-specific
checks and FAQ. The pages are static: re-run this script after clinics.json
changes, then commit the generated folders.

    python3 tools/make_city_pages.py
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ORIGIN = 'https://jpsave.com/Japan-mounjaro-helper'
SITE = '일본 마운자로 절약 도우미'
SITE_EN = 'Japan Mounjaro Visit Helper'
OG_KO = ORIGIN + '/img/og/mounjaro-ko.png'
OG_EN = ORIGIN + '/img/og/mounjaro-en.png'

DATA = json.loads((REPO / 'clinics.json').read_text('utf-8'))
CLINICS = DATA['clinics']
VERIFIED = DATA.get('verified', '2026-11')
DOSES = ['2.5', '5', '7.5', '10', '12.5', '15']

SHORT = {
    'silk_kanda': ('실크 간다', 'Silk Kanda'),
    'silk_shinjuku': ('실크 신주쿠', 'Silk Shinjuku'),
    'japannet_ginza': ('재팬넷 긴자', 'JapanNet Ginza'),
    'shinsen_shibuya': ('시부야 신센', 'Shibuya Shinsen'),
    'daibikai_shinsaibashi': ('대미회 심사이바시', 'Daibikai Shinsaibashi'),
    'tsuwabuki_suita': ('츠와부키 스이타', 'Tsuwabuki Suita'),
    'light_osaka': ('라이트 우메다', 'Light Umeda'),
    'modena_tenjin': ('모데나 텐진', 'Modena Tenjin'),
    'fontana_tenjin': ('폰타나 텐진', 'Fontana Tenjin'),
    'terrasse_nagoya': ('테라세 나고야', 'Terrasse Nagoya'),
    'clara_sapporo': ('클라라 삿포로', 'Clara Sapporo'),
}

LANG_LABEL = {
    'full': ('한국어 진료', 'Korean consultation'),
    'staff': ('한국어 상담 스태프', 'Korean-speaking staff'),
    'info': ('한국어 안내 페이지', 'Korean info page'),
    'none': ('한국어 표기 확인 안 됨', 'No Korean confirmed'),
}

CITIES = {
    'tokyo': {
        'ko': '도쿄', 'en': 'Tokyo', 'ja': '도쿄',
        'stat3_ko': ('한국어 진료·상담', '1곳'), 'stat3_en': ('Korean consult', '1'),
        'kicker_ko': '간다 · 신주쿠 · 긴자 · 시부야',
        'kicker_en': 'Kanda · Shinjuku · Ginza · Shibuya',
        'checks_ko': [
            '도쿄실크클리닉(간다·신주쿠)은 전날 20:00(JST) 이후 취소·변경이나 15분 이상 지각에 5,500엔이 붙습니다.',
            '재팬넷클리닉은 일본 주소가 확인되지 않으면 영문 처방전(4,790엔)이 필수라, 비거주자는 초진료(4,790엔)와 합쳐 9,580엔이 약값과 별도로 듭니다.',
            '시부야 신센은 진찰료를 공식 페이지에 표기하지 않고 초회 카운셀링 뒤에 제안합니다.',
            '15mg은 도쿄실크클리닉 신주쿠점만 취급합니다(간다점은 취급 없음).',
        ],
        'checks_en': [
            'Tokyo Silk Clinic (Kanda and Shinjuku) charges ¥5,500 for a cancellation or change after 20:00 JST the day before, or for arriving more than 15 minutes late.',
            'JapanNet Clinic requires an English prescription (¥4,790) when a Japanese address cannot be verified, so a non-resident pays ¥9,580 on top of the drug cost, including the first-visit fee.',
            'Shibuya Shinsen does not list a consultation fee on its official page; a proposal follows the first counselling.',
            'Only the Shinjuku branch of Tokyo Silk Clinic stocks 15 mg (Kanda does not).',
        ],
        'faq3_ko': ('도쿄에서 이 클리닉들은 예약이 필요한가요?',
                    '네, 이 페이지의 4곳 모두 예약을 받고 방문하는 방식입니다. 도쿄실크클리닉 두 곳은 키레이패스 온라인 예약만 받고(신주쿠점은 전화 예약 불가), 재팬넷클리닉은 예약 우선이지만 예약 없이 방문도 가능하다고 안내합니다. 시부야 신센은 24시간 웹 예약입니다. 취소 규정과 지각 기준은 예약 전에 공식 페이지에서 확인하세요.'),
        'faq3_en': ('Do these Tokyo clinics take walk-ins?',
                    'All four take bookings before the visit. The two Tokyo Silk Clinic branches are booked online through KireiPass only (Shinjuku does not take phone bookings); JapanNet Clinic prefers a booking but says walk-ins are accepted; Shibuya Shinsen takes web bookings around the clock. Check the cancellation and lateness rules on the official page before you book.'),
    },
    'osaka': {
        'ko': '오사카', 'en': 'Osaka', 'ja': '오사카',
        'stat3_ko': ('일요일 진료', '2곳'), 'stat3_en': ('Open Sundays', '2'),
        'note_extra_ko': '대미회 심사이바시의 7.5mg·10mg은 온라인 진료 가격만 공개되어 있어, 내원 가격 자리에는 ‘—’로 두었습니다.',
        'note_extra_en': 'Daibikai Shinsaibashi publishes online-consultation prices only for 7.5 mg and 10 mg, so those in-clinic cells show “—”.',
        'kicker_ko': '심사이바시 · 우메다 · 스이타',
        'kicker_en': 'Shinsaibashi · Umeda · Suita',
        'checks_ko': [
            '대미회클리닉은 7.5mg·10mg의 내원 가격을 공개하지 않고 온라인 진료 금액만 표기합니다(4개 54,000엔 / 66,000엔).',
            '라이트클리닉 오사카는 진찰료 무료로 안내하지만, 같은 페이지에 ‘약제 처방만 받는 경우 복약 상담료 11,000엔(InBody 포함)’ 표기가 있습니다.',
            '스이타역앞 츠와부키는 BMI 23 미만·20세 미만은 처방하지 않는다고 안내합니다.',
            '마운자로 처방 단위가 다릅니다 — 라이트는 4주(4펜), 츠와부키는 4펜, 대미회는 1펜 단위 구매도 가능합니다.',
        ],
        'checks_en': [
            'Daibikai lists online-consultation prices only for 7.5 mg and 10 mg (4 pens ¥54,000 / ¥66,000) and publishes no in-clinic price for them.',
            'Light Clinic Osaka says the consultation is free, but the same page also lists a ¥11,000 medication consultation fee (InBody included) when only medicine is prescribed.',
            'Tsuwabuki, in front of Suita Station, does not prescribe below a BMI of 23 or under 20 years old.',
            'Prescription units differ — Light prescribes in 4-week (4-pen) units, Tsuwabuki in 4-pen units, and Daibikai also sells single pens.',
        ],
        'faq3_ko': ('오사카에서 일요일에 진료하는 곳이 있나요?',
                    '대미회클리닉 심사이바시본원은 일·공휴일 11:00~20:00에 진료하고, 라이트클리닉 오사카는 토·일·공휴일에도 10:00~19:00에 진료합니다. 스이타역앞 츠와부키는 일·공휴일 휴진입니다. 공휴일 진료 여부는 바뀔 수 있으니 방문 전에 공식 페이지에서 확인하세요.'),
        'faq3_en': ('Which Osaka clinics open on Sundays?',
                    'Daibikai Clinic Shinsaibashi is open 11:00–20:00 on Sundays and public holidays, and Light Clinic Osaka is open 10:00–19:00 on Saturdays, Sundays and holidays. Tsuwabuki, by Suita Station, is closed on Sundays and holidays. Holiday hours can change, so check the official page before you go.'),
    },
    'fukuoka': {
        'ko': '후쿠오카', 'en': 'Fukuoka', 'ja': '후쿠오카',
        'stat3_ko': ('한국어 안내', '2곳'), 'stat3_en': ('Korean support', '2'),
        'kicker_ko': '텐진',
        'kicker_en': 'Tenjin',
        'checks_ko': [
            '모데나클리닉 텐진본원은 마운자로 예약을 공식 LINE으로만 받습니다(WEB·전화·메일 예약 불가).',
            '모데나는 1회 진료당 원칙 3개월분까지이고, 보냉백은 3펜 이상 무료·1~2펜 220엔입니다.',
            '폰타나클리닉은 온라인 진료 후 배송을 고르면 약값에 2,500엔(일본 국내 배송비 + 일·영 처방전)이 붙습니다.',
            '폰타나의 대마도 배송은 대마도 방문 약 1주일 전까지 온라인 진료를 마치라고 안내하며, 숙소의 냉장 보관·대리 수령 여부는 직접 확인해야 합니다.',
        ],
        'checks_en': [
            'Modena Clinic Tenjin takes Mounjaro bookings only through its official LINE account (no web, phone or email booking).',
            'Modena prescribes up to three months per visit as a rule; a cold bag is free for 3+ pens and ¥220 for 1–2 pens.',
            "Fontana Clinic adds ¥2,500 to the drug cost for online consultation with delivery (domestic shipping plus a Japanese/English prescription).",
            'For Tsushima delivery Fontana asks you to finish the online consultation about a week before you arrive; check yourself whether your lodging can refrigerate and receive the parcel.',
        ],
        'faq3_ko': ('후쿠오카에서 대마도로 배송받을 수 있나요?',
                    '폰타나클리닉 텐진은 공식 한국어 페이지에서 대마도(쓰시마) 숙소나 야마토 운수 영업소로 냉장 배송(보통 2~3일)을 안내하고, 대마도 방문 약 1주일 전까지 온라인 진료를 마치라고 안내했습니다. 다만 2026-12-21 재확인 시 공식 한국어·마운자로 페이지가 404라 방문 전 전화로 마운자로 취급·가격을 확인해야 합니다. 숙소의 냉장 보관·대리 수령 가능 여부도 직접 확인하세요(클리닉은 보증하지 않음). 모데나클리닉은 대마도 배송을 안내하지 않습니다.'),
        'faq3_en': ('Can a Fukuoka clinic deliver to Tsushima?',
                    "Fontana Clinic Tenjin described chilled delivery (usually 2–3 days) to a Tsushima hotel or a Yamato Transport office on its official Korean page, and asked patients to finish the online consultation about a week before reaching the island. Re-checked on 21 Dec 2026, the official Korean and Mounjaro pages return 404, so confirm Mounjaro handling and price by phone before visiting. Check yourself whether your lodging can refrigerate and receive the parcel; the clinic does not guarantee pickup or storage. Modena Clinic does not describe Tsushima delivery."),
    },
}


def esc(value) -> str:
    return html.escape(str(value), quote=True)


def yen(n) -> str:
    return '¥' + format(int(n), ',')


def m1(clinic, dose):
    tier = clinic.get('tiers', {}).get(dose)
    if not tier:
        return None
    return tier.get('m1')


def city_clinics(slug):
    rows = [c for c in CLINICS if c['regionKey'] == slug]
    rows.sort(key=lambda c: (m1(c, '2.5') is None, m1(c, '2.5') or 0))
    return rows


def price_min(rows, dose):
    values = [m1(c, dose) for c in rows if m1(c, dose) is not None]
    return min(values) if values else None


def price_range(rows, dose):
    values = [m1(c, dose) for c in rows if m1(c, dose) is not None]
    if not values:
        return None
    lo, hi = min(values), max(values)
    names = ' · '.join(SHORT[c['id']][0] for c in rows if m1(c, dose) == lo)
    return lo, hi, names


def korean_rows(rows, levels):
    return [c for c in rows if c['lang']['ko']['level'] in levels]


def faq_price(rows, lang):
    lo2 = price_range(rows, '2.5')
    lo5 = price_range(rows, '5')
    if lang == 'ko':
        q = '이 도시에서 2.5mg 공개가가 가장 낮은 곳은 어디인가요?'
        a = (f"이 도시 {len(rows)}곳 중 1개월(4펜) 공개가 기준으로 2.5mg은 {lo2[2]} {yen(lo2[0])}"
             + (f", 5mg은 {lo5[2]} {yen(lo5[0])}" if lo5 else '')
             + f"입니다. 세금 포함 공개가이고 진찰료·영문 증명서는 별도입니다({VERIFIED} 확인). "
               "가격과 재고는 바뀔 수 있으니 예약 전에 클리닉 공식 페이지에서 확인하세요.")
    else:
        q = 'Where is the lowest published 2.5 mg price in this city?'
        a = (f"Of the {len(rows)} clinics here, the lowest published one-month (4-pen) 2.5 mg price is "
             f"{yen(lo2[0])} at {lo2[2]}"
             + (f", and 5 mg is {yen(lo5[0])} at {lo5[2]}" if lo5 else '')
             + f". Prices are tax-included published prices; consultation and certificates are separate "
               f"(checked {VERIFIED}). Prices and stock change, so confirm on the clinic's official page before booking.")
    return q, a


def faq_lang(rows, lang):
    full = [SHORT[c['id']][1 if lang == 'en' else 0] for c in korean_rows(rows, {'full', 'staff'})]
    info = [SHORT[c['id']][1 if lang == 'en' else 0] for c in korean_rows(rows, {'info'})]
    none = [SHORT[c['id']][1 if lang == 'en' else 0] for c in korean_rows(rows, {'none'})]
    if lang == 'ko':
        q = '이 도시에서 한국어로 진료받을 수 있는 곳이 있나요?'
        parts = []
        if full:
            parts.append('한국어 진료·상담이 확인된 곳은 ' + ' · '.join(full) + '입니다')
        if info:
            parts.append('한국어 안내 페이지나 한국어 문의가 있는 곳은 ' + ' · '.join(info) + '이고, 진료 자체는 일본어·영어로 진행됩니다')
        if none:
            parts.append('공식 페이지에 한국어 표기가 확인되지 않은 곳은 ' + ' · '.join(none) + '입니다')
        a = '. '.join(parts) + '. 예약과 진료 언어는 바뀔 수 있으니 예약할 때 한 번 더 확인하는 편이 안전합니다.'
    else:
        q = 'Can I be seen in Korean at these clinics?'
        parts = []
        if full:
            parts.append('Korean consultation or Korean-speaking staff were confirmed at ' + ', '.join(full))
        if info:
            parts.append('a Korean information page or Korean inquiries exist at ' + ', '.join(info) + ', though the consultation itself runs in Japanese or English')
        if none:
            parts.append('no Korean was confirmed on the official page for ' + ', '.join(none))
        a = '; '.join(parts) + '. Booking and consultation languages can change, so confirm once more when you book.'
    return q, a


def faq_dose(rows, lang):
    high = [c for c in rows if m1(c, '7.5') is not None]
    names = ' · '.join(SHORT[c['id']][1 if lang == 'en' else 0] for c in high)
    if lang == 'ko':
        q = '7.5mg 이상을 취급하는 곳은 어디인가요?'
        a = (f"공개 가격표에 7.5mg 이상이 올라온 곳은 {len(high)}곳으로 {names}입니다. "
             "10mg·12.5mg·15mg은 클리닉마다 취급 여부가 달라, 없는 용량은 공개가도 비어 있습니다. "
             "처방 가능한 최고 용량은 의사 판단이므로 예약 시 확인하세요.")
    else:
        q = 'Which clinics list 7.5 mg or higher?'
        a = (f"{len(high)} of them list 7.5 mg or above: {names}. "
             "10 mg, 12.5 mg and 15 mg differ by clinic, and a dose not stocked has no published price either. "
             "The highest dose you can be prescribed is the doctor's decision, so confirm when booking.")
    return q, a


CSS = """
@font-face{font-family:'PretendardQS';src:url('/Japan-mounjaro-helper/fonts/pretendard-qs.woff2') format('woff2');font-weight:45 920;font-style:normal;font-display:swap}
:root{
  --bg:#f7f7f8;--card:#fff;--ink:#111111;--ink-2:#3f3f46;--muted:#71717a;
  --line:#e4e4e7;--line-2:#f4f4f5;--brand:#111111;--brand-2:#111111;--brand-soft:#f4f4f5;--mint:#f4f4f5;
  --amber:#3f3f46;--radius:14px;--shadow:0 1px 2px rgba(17,17,17,.04);
  --font:'Pretendard Variable',Pretendard,'Plus Jakarta Sans',system-ui,sans-serif;
  --num:'Plus Jakarta Sans','Pretendard Variable',Pretendard,system-ui,sans-serif;
}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{margin:0;padding:0}
body{font-family:var(--font);background:var(--bg);color:var(--ink);font-size:16px;line-height:1.55;letter-spacing:-.01em;-webkit-font-smoothing:antialiased}
a{color:var(--brand-2);text-decoration:none}
.shell{max-width:520px;margin:0 auto;min-height:100vh;background:var(--bg);padding-bottom:34px}
@media(min-width:600px){body{background:#ececee}.shell{box-shadow:0 0 0 1px rgba(17,17,17,.05),0 18px 60px rgba(17,17,17,.12)}}
  /* 상단 고정 브랜드 헤더 + 크림식 누끼 숏컷 바 — A안 모던 에디토리얼 라이트 */
.qs-bar{
  position:sticky;top:0;z-index:34;
  background:#ffffff;
  border-bottom:1px solid #ebebee;
  padding:calc(10px + env(safe-area-inset-top)) 0 0;
  font-family:var(--font);
  -webkit-font-smoothing:antialiased;
}
.brand-top{display:flex;align-items:center;justify-content:space-between;gap:10px;max-width:480px;margin:0 auto 6px;padding:0 16px}
.brand-top .brand-home{display:inline-flex;align-items:center;gap:7px;min-width:0;text-decoration:none;color:#111111}
.brand-top .brand-logo{width:28px;height:28px;border-radius:50%%;object-fit:contain;display:block;flex:0 0 auto}.brand-stamp{display:inline-grid;place-items:center;width:22px;height:22px;border-radius:6px;background:#e11d48;color:#ffffff;font-size:13px;font-weight:900;line-height:1;letter-spacing:0;flex:0 0 auto}
.brand-top .brand-word{font-family:var(--num);font-size:17px;font-weight:800;letter-spacing:-.04em;color:#111111;line-height:1;white-space:nowrap}
.brand-top .brand-home:focus-visible{outline:2px solid #111111;outline-offset:2px;border-radius:6px}
.qs-row{
  display:flex;align-items:flex-start;gap:0;max-width:480px;margin:0 auto;padding:0 2px 9px;
}
.qs-pill{
  flex:1 1 0;min-width:0;display:flex;flex-direction:column;align-items:center;gap:0;
  padding:0;border:0;background:none;text-decoration:none;position:relative;
  font-family:inherit;font-size:11.5px;font-weight:500;line-height:14px;
  letter-spacing:-.3px;color:#666666;white-space:nowrap;
  -webkit-tap-highlight-color:transparent;transition:color .15s;
}
.qs-ico{
  width:52px;height:52px;flex:0 0 auto;display:flex;align-items:center;justify-content:center;
  background:transparent;border:0;border-radius:0;
  transition:transform .12s;
}
.qs-ico img{display:block;width:100%%;height:100%%;object-fit:contain;background:#ffffff;border-radius:0}
.qs-lblwrap{display:inline-flex;align-items:flex-start;gap:2px;max-width:100%%;min-width:0;margin-top:1px}
.qs-lbl{display:block;max-width:100%%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.qs-dot{flex:0 0 auto;width:6px;height:6px;border-radius:50%%;background:#e0354b;margin-top:2px}
.qs-mark{display:block;width:16px;height:3px;border-radius:2px;background:transparent;margin-top:3px}
.qs-pill:active .qs-ico{transform:scale(.94)}
.qs-pill:focus-visible{outline:2px solid #111111;outline-offset:2px;border-radius:6px}
.qs-pill.is-active{color:#111111;font-weight:800}
.qs-pill.is-active .qs-mark{background:#c9a24d}
html[lang="en"] .brand h1{font-size:15.5px;letter-spacing:-.035em}
.head{padding:13px 16px 10px;background:rgba(255,255,255,.97);border-bottom:1px solid var(--line)}
.brand{display:flex;align-items:center;gap:11px}
.logo{width:40px;height:40px;border-radius:13px;flex:0 0 auto;background:var(--brand);display:flex;align-items:center;justify-content:center;color:#fff;box-shadow:0 3px 10px rgba(17,17,17,.22)}
.brand-text{flex:1 1 auto;min-width:0}
.brand h1{margin:0;font-size:16px;line-height:1.24;letter-spacing:-.03em;font-weight:800}
.brand p{margin:2px 0 0;font-size:11px;color:var(--muted);letter-spacing:-.015em;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.lang-switch{flex:0 0 auto;display:flex;gap:2px;background:#f4f4f6;border:1px solid #ececef;padding:3px;border-radius:999px}
.lang-btn{border:0;font-family:var(--num);font-size:11px;font-weight:800;color:#71717a;padding:5px 10px;border-radius:999px;min-width:34px;text-align:center;line-height:1.1;text-decoration:none}
.lang-btn.is-active{background:#111111;color:#ffffff}
.meta-row{display:flex;align-items:center;gap:6px;margin-top:8px;flex-wrap:wrap}
.pill{display:inline-flex;align-items:center;gap:5px;border:1px solid #e4e4e7;background:var(--brand-soft);color:var(--brand-2);font-size:10.5px;font-weight:700;line-height:1;padding:6px 9px;border-radius:999px}
.verified{font-size:10px;color:var(--muted);font-weight:600;margin-left:auto;white-space:nowrap}
.crumb{display:flex;flex-wrap:wrap;align-items:center;gap:4px;padding:9px 16px 0;font-size:11px;color:var(--muted)}
.crumb a{color:var(--brand-2);font-weight:600}
.crumb i{font-style:normal;color:#a1a1aa}
main{padding:10px 14px 0}
.hero{background:#111111;border-radius:var(--radius);padding:12px 15px 11px;color:#fff;box-shadow:0 10px 26px rgba(17,17,17,.16)}
.hero-pill{display:inline-flex;align-items:center;background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.14);color:#ffffff;font-size:11px;font-weight:700;padding:5px 11px;border-radius:999px;line-height:1.1}
.hero h2{margin:7px 0 0;font-size:20.5px;line-height:1.26;letter-spacing:-.045em;font-weight:800;color:#fff}
.hero-sub{margin:4px 0 0;font-size:12px;line-height:1.42;color:rgba(255,255,255,.72);letter-spacing:-.015em}
.hero-stats{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;margin-top:9px}
.stat{background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.12);border-radius:12px;padding:7px 8px 8px;min-width:0}
.stat span{display:block;font-size:10.5px;font-weight:600;color:#a1a1aa;line-height:1.3}
.stat strong{display:block;margin-top:3px;font-size:15px;font-weight:800;letter-spacing:-.03em;color:#fff;line-height:1.2;font-variant-numeric:tabular-nums;font-family:var(--num)}
.lead{margin:12px 2px 0;font-size:13px;line-height:1.72;color:var(--ink-2);letter-spacing:-.015em}
.lead b{color:var(--ink)}
.points{margin:8px 2px 0;font-size:11.5px;font-weight:700;color:var(--muted);letter-spacing:-.01em;line-height:1.45}
h3.sec{margin:22px 2px 8px;font-size:16.5px;letter-spacing:-.035em;font-weight:800;display:flex;align-items:center;gap:7px}
h3.sec.first{margin-top:14px}
h3.sec small{font-size:11px;font-weight:700;color:var(--muted);letter-spacing:-.01em}
.tbl-outer{position:relative}
.tbl-outer::after{content:"";position:absolute;top:1px;right:1px;bottom:1px;width:26px;border-radius:0 15px 15px 0;
  background:linear-gradient(to right,rgba(255,255,255,0),#fff 62%);pointer-events:none;
  opacity:0;transition:opacity .18s}
.tbl-outer.can-more::after{opacity:1}
.tbl-wrap{overflow-x:auto;background:#fff;border:1px solid var(--line);border-radius:14px;box-shadow:var(--shadow);-webkit-overflow-scrolling:touch}
table.cmp{width:100%;border-collapse:collapse;font-size:11.5px;font-variant-numeric:tabular-nums;font-family:var(--num)}
table.cmp th,table.cmp td{padding:8px 7px;border-bottom:1px solid var(--line-2);text-align:right;white-space:nowrap}
table.cmp thead th{font-size:10px;color:var(--muted);font-weight:700;background:#fafafa;position:sticky;top:0}
table.cmp th:first-child,table.cmp td:first-child{text-align:left;position:sticky;left:0;background:#fff;font-weight:700;color:var(--ink);min-width:104px;box-shadow:1px 0 0 var(--line-2)}
table.cmp thead th:first-child{background:#fafafa;z-index:2}
table.cmp tbody tr:last-child th,table.cmp tbody tr:last-child td{border-bottom:0}
table.cmp td.min{font-weight:800;color:var(--brand-2)}
table.cmp td.na{color:#a1a1aa}
.tbl-note{margin:7px 3px 0;font-size:10.5px;color:var(--muted);line-height:1.6}
.stripe{display:flex;flex-wrap:wrap;gap:6px;margin:10px 2px 0}
.chip-static{display:inline-flex;align-items:center;gap:5px;background:#fff;border:1px solid var(--line);border-radius:999px;padding:6px 10px;font-size:11px;font-weight:700;color:var(--ink-2)}
.clinic{background:#fff;border:1px solid var(--line);border-radius:14px;box-shadow:var(--shadow);padding:13px 13px 12px;margin-top:10px}
.c-top{display:flex;align-items:flex-start;gap:9px}
.c-no{flex:0 0 auto;width:22px;height:22px;border-radius:8px;background:var(--mint);color:var(--brand-2);font-size:11px;font-weight:800;display:flex;align-items:center;justify-content:center;margin-top:2px}
.c-name{flex:1 1 auto;min-width:0}
.c-name b{display:block;font-size:14.5px;letter-spacing:-.03em;font-weight:800;line-height:1.35}
.c-name span{display:block;margin-top:1px;font-size:11px;color:var(--muted);letter-spacing:-.01em}
.tags{display:flex;flex-wrap:wrap;gap:5px;margin-top:8px}
.tag{font-size:10px;font-weight:700;padding:4px 8px;border-radius:999px;border:1px solid var(--line);background:#fafafa;color:var(--muted)}
.tag.area{background:var(--brand-soft);border-color:#e4e4e7;color:var(--brand-2)}
.tag.lv-full,.tag.lv-staff{background:#eef7ee;border-color:#cfe8cf;color:#2f6b35}
.tag.lv-info{background:#f4f4f5;border-color:#e4e4e7;color:var(--amber)}
dl.kv{margin:9px 0 0;display:grid;gap:5px}
dl.kv div{display:grid;grid-template-columns:52px 1fr;gap:7px;font-size:12px;line-height:1.6}
dl.kv dt{color:var(--muted);font-weight:700;font-size:10.5px;padding-top:1px}
dl.kv dd{margin:0;color:var(--ink-2);letter-spacing:-.015em}
details.more{margin-top:9px;border-top:1px dashed var(--line);padding-top:8px}
details.more summary{list-style:none;cursor:pointer;font-size:11.5px;font-weight:700;color:var(--brand-2);display:flex;align-items:center;gap:6px}
details.more summary::-webkit-details-marker{display:none}
details.more summary::after{content:'+';margin-left:auto;font-size:14px;color:var(--brand);line-height:1}
details.more[open] summary::after{content:'–'}
details.more ul{margin:8px 0 0;padding-left:16px;font-size:11.5px;color:var(--ink-2);line-height:1.65}
details.more li{margin-top:4px}
details.more .addr{margin:8px 0 0;font-size:10.5px;color:var(--muted);line-height:1.6}
.c-actions{display:grid;grid-template-columns:1fr 1fr;gap:7px;margin-top:10px}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:5px;height:38px;border-radius:11px;font-size:12.5px;font-weight:700;letter-spacing:-.02em;border:1px solid var(--line);background:#fff;color:var(--ink-2)}
.btn.primary{background:var(--brand);border-color:var(--brand);color:#fff;box-shadow:0 4px 12px rgba(17,17,17,.2)}
.btn svg{width:13px;height:13px;flex:0 0 auto}
.applink{display:block;margin-top:7px;text-align:center;font-size:11px;font-weight:700;color:var(--brand-2)}
.checks{background:#fff;border:1px solid var(--line);border-radius:14px;padding:12px 14px;box-shadow:var(--shadow)}
.checks ul{margin:0;padding-left:17px;font-size:12.5px;line-height:1.7;color:var(--ink-2)}
.checks li{margin-top:7px}
.checks li:first-child{margin-top:0}
.faq{display:grid;gap:8px}
.faq details{background:#fff;border:1px solid var(--line);border-radius:14px;box-shadow:var(--shadow);overflow:hidden}
.faq summary{list-style:none;cursor:pointer;padding:12px 13px;font-size:12.5px;font-weight:700;line-height:1.5;color:var(--ink);display:flex;gap:8px;align-items:flex-start}
.faq summary::-webkit-details-marker{display:none}
.faq summary::after{content:'+';margin-left:auto;color:var(--brand);font-size:15px;font-weight:600;line-height:1.2}
.faq details[open] summary::after{content:'–'}
.faq .a{padding:0 13px 13px;font-size:12px;line-height:1.7;color:var(--ink-2)}
.faq .a b{color:var(--ink)}
.cta-box{margin-top:20px;background:#111111;border-radius:var(--radius);padding:16px;color:#fff;box-shadow:0 10px 26px rgba(17,17,17,.16)}
.cta-box b{display:block;font-size:15px;letter-spacing:-.03em;line-height:1.4}
.cta-box p{margin:4px 0 0;font-size:11.5px;color:rgba(255,255,255,.72);line-height:1.6}
.cta-box a{display:flex;align-items:center;justify-content:center;gap:6px;margin-top:11px;height:42px;border-radius:12px;background:#fff;color:var(--brand-2);font-size:13px;font-weight:800}
.citynav{margin-top:18px}
.citynav .row{display:flex;flex-wrap:wrap;gap:7px}
.citynav a{display:inline-flex;align-items:center;gap:6px;background:#fff;border:1px solid var(--line);border-radius:999px;padding:8px 12px;font-size:12px;font-weight:700;color:var(--ink-2)}
.citynav a.is-on{background:#111111;border-color:#111111;color:#fff}
.citynav em{font-style:normal;font-size:10.5px;color:var(--muted);font-weight:600}
.foot{margin:22px 4px 0;font-size:10.5px;color:var(--muted);line-height:1.7}
.foot a{color:var(--brand-2);font-weight:700}
.cta-box a svg{width:15px;height:15px;flex:0 0 auto}
/* 같은 도시 다른 도구 카드 */
.xtool{margin-top:18px}
.xt-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.xt-card{display:block;background:#fff;border:1px solid var(--line);border-radius:14px;padding:11px 12px;box-shadow:0 1px 2px rgba(17,17,17,.04),0 8px 22px rgba(17,17,17,.06);text-decoration:none;color:var(--ink)}
.xt-card .xt-ico{display:block;font-size:17px;line-height:1.2}
.xt-card b{display:block;margin-top:3px;font-size:12.5px;letter-spacing:-.02em;color:var(--ink)}
.xt-card em{display:block;margin-top:2px;font-style:normal;font-size:10.5px;line-height:1.45;color:var(--muted);font-weight:600}
.xt-card:focus-visible{outline:2px solid var(--brand);outline-offset:2px}
.xt-all{display:flex;align-items:center;justify-content:center;gap:6px;margin-top:8px;padding:9px 12px;border-radius:12px;border:1px dashed var(--line);background:#fff;font-size:11.5px;font-weight:800;color:var(--brand-2);letter-spacing:-.02em}
.xt-all:focus-visible{outline:2px solid var(--brand);outline-offset:2px}
:focus-visible{outline:2px solid var(--brand);outline-offset:2px}
/* 카드 2px 샴페인 골드 테두리 (#c9a24d) */
.clinic{border:2px solid #c9a24d;box-shadow:0 2px 12px rgba(201,162,77,.16)}
"""

SVG_PIN = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
           'stroke-linejoin="round"><path d="M12 21s7-5.6 7-11a7 7 0 1 0-14 0c0 5.4 7 11 7 11z"/>'
           '<circle cx="12" cy="10" r="2.4"/></svg>')
SVG_CAL = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
           'stroke-linejoin="round"><rect x="3.5" y="5" width="17" height="16" rx="3"/>'
           '<path d="M8 3.5v3M16 3.5v3M3.5 10h17"/></svg>')
SVG_ARROW = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" '
             'stroke-linejoin="round"><path d="M5 12h13M13 6l6 6-6 6"/></svg>')

QS_ICON = {
    '🏠': '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path fill="#fb923c" d="M3 10.5 12 3l9 7.5V20a1.5 1.5 0 0 1-1.5 1.5H14v-6h-4v6H4.5A1.5 1.5 0 0 1 3 20v-9.5z"/><path fill="#fed7aa" d="M10 15.5h4v6h-4z"/></svg>',
    '🛒': '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path fill="#60a5fa" d="M5 8h14l-1.2 12.2A1.5 1.5 0 0 1 16.3 21.5H7.7a1.5 1.5 0 0 1-1.5-1.3L5 8z"/><path fill="none" stroke="#3b82f6" stroke-width="2" stroke-linecap="round" d="M9 8V6a3 3 0 0 1 6 0v2"/></svg>',
    '💉': '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true" focusable="false"><path d="m14.2 5.2 4.6 4.6-7.6 7.6a1.5 1.5 0 0 1-1.06.44H6.5v-3.64c0-.4.16-.78.44-1.06l7.26-7.94Z" fill="#10b981"/><path d="m16.5 3 4.5 4.5M18.8 5.2l-1.8 1.8M6.5 17.5 3 21" stroke="#047857" stroke-width="1.9" stroke-linecap="round"/><path d="m11 9.5 2 2m-4.2.7 2 2" stroke="#ecfdf5" stroke-width="1.6" stroke-linecap="round"/></svg>',
    '🥃': '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true" focusable="false"><path d="M9 4.5h6l.8 5.2c.3 2-.8 4-2.8 4.6v3.7h2.5v1.5h-7V18H11v-3.7c-2-.6-3.1-2.6-2.8-4.6L9 4.5Z" fill="#fef3c7" stroke="#92400e" stroke-width="1.5" stroke-linejoin="round"/><path d="M8.4 10.5c0 1.8 1.4 3.3 3.6 3.3s3.6-1.5 3.6-3.3H8.4Z" fill="#f59e0b"/></svg>',
    '🃏': '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><circle cx="12" cy="12" r="9.5" fill="#ffffff" stroke="#1e293b" stroke-width="1.5"/><path d="M2.5 12a9.5 9.5 0 0 1 19 0z" fill="#ef4444" stroke="#1e293b" stroke-width="1.5"/><path d="M2.5 12h19" stroke="#1e293b" stroke-width="2"/><circle cx="12" cy="12" r="3" fill="#ffffff" stroke="#1e293b" stroke-width="1.8"/><circle cx="12" cy="12" r="1.2" fill="#cbd5e1"/></svg>',
    '🗂️': '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><rect x="3.5" y="4" width="17" height="16" rx="3" fill="#ffffff"/><path fill="none" stroke="#111111" stroke-width="1.5" stroke-linecap="round" d="M7.5 8.5h9M7.5 12h9M7.5 15.5h5.5"/></svg>',
}

QS_ICON_ON = {
    '🛒': '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path fill="#ffffff" d="M5 8h14l-1.2 12.2A1.5 1.5 0 0 1 16.3 21.5H7.7a1.5 1.5 0 0 1-1.5-1.3L5 8z"/><path fill="none" stroke="#c7c7cf" stroke-width="2" stroke-linecap="round" d="M9 8V6a3 3 0 0 1 6 0v2"/></svg>',
    '💉': '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true" focusable="false"><path d="m14.2 5.2 4.6 4.6-7.6 7.6a1.5 1.5 0 0 1-1.06.44H6.5v-3.64c0-.4.16-.78.44-1.06l7.26-7.94Z" fill="#10b981"/><path d="m16.5 3 4.5 4.5M18.8 5.2l-1.8 1.8M6.5 17.5 3 21" stroke="#6ee7b7" stroke-width="1.9" stroke-linecap="round"/><path d="m11 9.5 2 2m-4.2.7 2 2" stroke="#ffffff" stroke-width="1.6" stroke-linecap="round"/></svg>',
    '🥃': '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true" focusable="false"><path d="M9 4.5h6l.8 5.2c.3 2-.8 4-2.8 4.6v3.7h2.5v1.5h-7V18H11v-3.7c-2-.6-3.1-2.6-2.8-4.6L9 4.5Z" fill="#fef3c7" stroke="#fde68a" stroke-width="1.5" stroke-linejoin="round"/><path d="M8.4 10.5c0 1.8 1.4 3.3 3.6 3.3s3.6-1.5 3.6-3.3H8.4Z" fill="#f59e0b"/></svg>',
    '🃏': '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><circle cx="12" cy="12" r="9.5" fill="#ffffff" stroke="#1e293b" stroke-width="1.5"/><path d="M2.5 12a9.5 9.5 0 0 1 19 0z" fill="#ef4444" stroke="#1e293b" stroke-width="1.5"/><path d="M2.5 12h19" stroke="#1e293b" stroke-width="2"/><circle cx="12" cy="12" r="3" fill="#ffffff" stroke="#1e293b" stroke-width="1.8"/><circle cx="12" cy="12" r="1.2" fill="#cbd5e1"/></svg>',
    '🗂️': '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><rect x="3.5" y="4" width="17" height="16" rx="3" fill="#ffffff"/><path fill="none" stroke="#111111" stroke-width="1.5" stroke-linecap="round" d="M7.5 8.5h9M7.5 12h9M7.5 15.5h5.5"/></svg>',
}

QS_ITEMS = {
    'ko': [('https://jpsave.com/', 'home', '홈', ''), ('https://jpsave.com/shopping/', 'shopping', '쇼핑', ''),
           ('https://jpsave.com/Japan-mounjaro-helper/', 'mounjaro', '마운자로', 'on'),
           ('https://jpsave.com/whisky/', 'whisky', '위스키', ''), ('https://jpsave.com/pokemon-cards/', 'pokemon', '포켓몬', ''),
           ('https://jpsave.com/luxury/', 'luxury', '명품·시계', '')],
    'en': [('https://jpsave.com/en/', 'home', 'Home', ''), ('https://jpsave.com/shopping/en/', 'shopping', 'Shopping', ''),
           ('https://jpsave.com/Japan-mounjaro-helper/en/', 'mounjaro', 'Mounjaro', 'on'),
           ('https://jpsave.com/whisky/en/', 'whisky', 'Whisky', ''), ('https://jpsave.com/pokemon-cards/en/', 'pokemon', 'Pokémon', ''),
           ('https://jpsave.com/luxury/en/', 'luxury', 'Luxury', '')],
}


def qs_bar(lang, ko_url, en_url):
    pills = []
    for href, ico, label, state in QS_ITEMS[lang]:
        on = state == 'on'
        cls = 'qs-pill is-active' if on else 'qs-pill'
        aria = ' aria-current="page"' if on else ''
        img = ('<span class="qs-ico" aria-hidden="true"><img src="/img/nav/%s.png" alt="" width="52" height="52" '
               'decoding="async"></span>' % ico)
        dot = '<i class="qs-dot" aria-hidden="true"></i>' if ico == 'luxury' else ''
        lbl = '<span class="qs-lblwrap"><span class="qs-lbl">%s</span>%s</span><i class="qs-mark" aria-hidden="true"></i>' % (label, dot)
        inner = img + lbl
        pills.append(f'<a class="{cls}" href="{href}"{aria}>{inner}</a>' if not on
                     else f'<span class="{cls}"{aria}>{inner}</span>')
    aria = 'jpsave.com 사이트 이동' if lang == 'ko' else 'jpsave.com site switcher'
    home = '/en/' if lang == 'en' else '/'
    aria_home = 'Home' if lang == 'en' else '홈'
    ko_cls = 'lang-btn is-active' if lang == 'ko' else 'lang-btn'
    en_cls = 'lang-btn is-active' if lang == 'en' else 'lang-btn'
    switch = (f'<div class="lang-switch" role="group" aria-label="Language">'
              f'<a class="{ko_cls}" href="{ko_url}" hreflang="ko">한국어</a>'
              f'<a class="{en_cls}" href="{en_url}" hreflang="en">EN</a></div>')
    brand_top = (f'<div class="brand-top"><a class="brand-home" href="{home}" aria-label="JP-SAVE {aria_home}">'
                 '<img class="brand-logo" src="/jpsave-logo.png" alt="JP-SAVE" width="28" height="28"><span class="brand-word">JP-SAVE</span></a>'
                 f'{switch}</div>')
    return (f'<nav class="qs-bar" aria-label="{aria}">{brand_top}'
            f'<div class="qs-row">{"".join(pills)}</div></nav>')


def lang_router(slug):
    """Non-Korean browsers go to the English city page; crawlers and ?lang=ko stay."""
    return """<script>
(function(){
  try{
    var ua=(navigator.userAgent||'');
    if(navigator.webdriver||/(bot|crawler|spider|crawl|slurp|googlebot|bingbot|yandex|baiduspider|duckduckbot|naver|yeti|gptbot|chatgpt|perplexitybot|claudebot|anthropic|applebot|bytespider|petalbot|semrush|ahrefs|mj12bot)/i.test(ua))return;
    var p=new URLSearchParams(location.search),q=(p.get('lang')||'').toString().toLowerCase();
    if(q.indexOf('ko')===0)return;
    if(q.indexOf('en')!==0){
      var m=null;try{m=localStorage.getItem('jpsave_lang_manual');}catch(e){}
      if(m==='ko')return;
      var ls=(navigator.languages&&navigator.languages.length)?navigator.languages:[navigator.language||''];
      for(var i=0;i<ls.length;i++){if(String(ls[i]||'').toLowerCase().indexOf('ko')===0)return;}
    }
    location.replace('/Japan-mounjaro-helper/en/SLUG/'+(q.indexOf('en')===0?'?lang=en':''));
  }catch(e){}
})();
</script>""".replace('SLUG', slug)


XT_TOOLS = [
    ('shopping', '\U0001F6D2', '쇼핑', 'Shop', '매장 · 인기템 가격 · 면세', 'shops, prices, tax-free'),
    ('jmh', '\U0001F489', '마운자로', 'Mounjaro', '클리닉 공개가 · 진찰료', 'clinic prices, fees'),
    ('whisky', '\U0001F943', '위스키', 'Whisky', '리쿼샵 · 2L·US$400', 'shops, 2 L / US$400'),
    ('pokemon-cards', '\U0001F0CF', '포켓몬', 'Cards', '카드숍 · PSA 시세', 'card shops, PSA prices'),
]


def cross_tool(slug, lang):
    """Same city, other tools — the link ring between the four city guides."""
    city = CITIES[slug]
    cards = []
    for key, ico, ko, en, sub_ko, sub_en in XT_TOOLS:
        if key == 'jmh':
            continue
        if lang == 'en':
            href = '/' + key + '/en/' + slug + '/'
            label = city['en'] + ' ' + en
            sub = sub_en
        else:
            href = '/' + key + '/' + slug + '/'
            label = city['ko'] + ' ' + ko
            sub = sub_ko
        cards.append(f'<a class="xt-card" href="{href}"><span class="xt-ico" aria-hidden="true">{ico}</span>'
                     f'<b>{esc(label)}</b><em>{esc(sub)}</em></a>')
    title = '같은 도시의 다른 도구' if lang == 'ko' else 'Same city, other tools'
    head = f"{city['ko']} 하나로 보기" if lang == 'ko' else f"Plan {city['en']} in one place"
    more = ('가이드 전체 보기 · 24페이지' if lang == 'ko' else 'All city guides · 24 pages')
    all_href = '/guides/en/' if lang == 'en' else '/guides/'
    more_aria = '가이드 전체 보기' if lang == 'ko' else 'All city guides'
    return (f'<nav class="xtool" aria-label="{esc(title)}">\n'
            f'  <h3 class="sec">{esc(title)} <small>· {esc(head)}</small></h3>\n'
            f'  <div class="xt-grid">{"".join(cards)}</div>\n'
            f'  <a class="xt-all" href="{all_href}" aria-label="{esc(more_aria)}">{esc(more)} →</a>\n'
            f'</nav>\n')


def json_ld(slug, lang, rows, meta, faqs):
    ko_url = f'{ORIGIN}/{slug}/'
    en_url = f'{ORIGIN}/en/{slug}/'
    city = CITIES[slug]
    breadcrumb = {
        '@type': 'BreadcrumbList',
        'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'jpsave.com', 'item': 'https://jpsave.com/'},
            {'@type': 'ListItem', 'position': 2, 'name': SITE if lang == 'ko' else SITE_EN, 'item': ORIGIN + '/en/' if lang == 'en' else ORIGIN + '/'},
            {'@type': 'ListItem', 'position': 3, 'name': city[lang], 'item': ko_url if lang == 'ko' else en_url},
        ],
    }
    items = []
    for i, c in enumerate(rows, 1):
        items.append({
            '@type': 'ListItem', 'position': i,
            'name': c['name'][lang] + ' — ' + (yen(m1(c, '2.5')) + ' / 1 month 2.5 mg' if lang == 'en' else yen(m1(c, '2.5')) + ' / 1개월 2.5mg'),
            'url': c['officialUrl'],
        })
    itemlist = {'@type': 'ItemList', 'name': meta['itemlist_name'], 'itemListElement': items}
    faq = {'@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faqs]}
    web = {
        '@type': 'WebPage',
        '@id': (ko_url if lang == 'ko' else en_url) + '#page',
        'url': ko_url if lang == 'ko' else en_url,
        'name': meta['title'],
        'description': meta['desc'],
        'inLanguage': 'ko' if lang == 'ko' else 'en',
        'dateModified': '2026-12-21',
        'isPartOf': {'@type': 'WebSite', 'name': SITE if lang == 'ko' else SITE_EN, 'url': ORIGIN + '/'},
        'publisher': {'@type': 'Organization', 'name': 'jpsave.com', 'url': 'https://jpsave.com/'},
        'about': {'@type': 'Thing', 'name': 'Mounjaro (tirzepatide) self-pay clinics in Japan'},
    }
    return json.dumps({'@context': 'https://schema.org', '@graph': [breadcrumb, web, itemlist, faq]},
                      ensure_ascii=False)


def clinic_card(c, i, lang, slug):
    name = c['name'][lang]
    short = SHORT[c['id']][0 if lang == 'ko' else 1]
    level = c['lang']['ko']['level']
    level_label = LANG_LABEL[level][0 if lang == 'ko' else 1]
    consult = c['consultNote'][lang] or c['cert'][lang]
    notes = c['notes'][lang]
    note_items = ''.join('<li>' + esc(n) + '</li>' for n in notes)
    phone = c.get('phone') or '—'
    phone_row = ''
    if phone and phone != '—':
        note = (c.get('phoneNote') or {}).get(lang, '')
        extra = (' · ' + esc(note)) if note else ''
        phone_row = f'<div><dt>{"전화" if lang == "ko" else "Phone"}</dt><dd>{esc(phone)}{extra}</dd></div>'
    app_href = '/Japan-mounjaro-helper/' + ('en/?' if lang == 'en' else '?') + 'region=' + slug + '&tab=clinics'
    map_label = '지도' if lang == 'ko' else 'Map'
    book_label = '예약' if lang == 'ko' else 'Book'
    app_label = ('앱에서 가격·진찰료 계산하기' if lang == 'ko' else 'Open in the app: prices & calculator')
    more_label = (f'확인할 점 {len(notes)}가지' if lang == 'ko' else f'{len(notes)} things to check')
    return f"""
    <article class="clinic">
      <div class="c-top"><span class="c-no">{i}</span>
        <div class="c-name"><b>{esc(name)}</b><span>{esc(c['nameJa'])}</span></div>
      </div>
      <div class="tags">
        <span class="tag area">{esc(c['area'][lang])}</span>
        <span class="tag lv-{level}">{esc(level_label)}</span>
        <span class="tag">{esc(c['bookingLabel'][lang])}</span>
      </div>
      <dl class="kv">
        <div><dt>{'역' if lang == 'ko' else 'Station'}</dt><dd>{esc(c['station'][lang])}</dd></div>
        <div><dt>{'진료시간' if lang == 'ko' else 'Hours'}</dt><dd>{esc(c['hours'][lang])}</dd></div>
        <div><dt>{'진찰료' if lang == 'ko' else 'Consult'}</dt><dd>{esc(consult)}</dd></div>
        {phone_row}
      </dl>
      <details class="more"><summary>{esc(more_label)}</summary>
        <ul>{note_items}</ul>
        <p class="addr">{esc(c['address'])}</p>
      </details>
      <div class="c-actions">
        <a class="btn primary" href="{esc(c['bookingUrl'])}" target="_blank" rel="noopener">{SVG_CAL}{esc(book_label)}</a>
        <a class="btn" href="{esc(c['mapsUrl'])}" target="_blank" rel="noopener">{SVG_PIN}{esc(map_label)}</a>
      </div>
      <a class="applink" href="{app_href}">{esc(app_label)} →</a>
    </article>"""


def build_city(slug, lang):
    city = CITIES[slug]
    rows = city_clinics(slug)
    n = len(rows)
    lo2 = price_range(rows, '2.5')
    lo5 = price_range(rows, '5')
    korean = korean_rows(rows, {'full', 'staff'})
    if lang == 'ko':
        title = f"{city['ko']} 마운자로 클리닉 {n}곳 공개가 비교 — 진찰료·예약 경로"
        desc = (f"{city['ko']} 마운자로 클리닉 {n}곳의 1개월(4펜) 공개가·진찰료·예약 경로를 한 표로. "
                f"2.5mg {yen(lo2[0])}~. 공식 공개가만 정리한 정보 도우미(알선 아님).")
        og_title = f"{city['ko']} 마운자로 클리닉 {n}곳 — 공개가·진찰료·예약 비교"
        og_desc = f"{city['ko']} 클리닉 {n}곳의 공개가(1개월 4펜)·진찰료·예약 경로·한국어 안내. 2.5mg {yen(lo2[0])}~."
        tw_title = f"{city['ko']} 마운자로 클리닉 {n}곳 비교 — 가격·예약"
        tw_desc = '공식 공개가만 · 진찰료·예약 경로·한국어 안내 · 정보 도우미(알선 아님)'
        site_name = SITE
        h1 = f"{city['ko']} 마운자로 클리닉"
        h1_sub = f"{n}곳 · 공개가·진찰료·예약"
        hero_h2 = f"{city['ko']} 마운자로 클리닉 {n}곳, 공개가 한 표로"
        hero_pill = f"{VERIFIED} 최신 확인"
        stat_labels = ('2.5mg 최저', '5mg 최저', city['stat3_ko'][0])
        stat3 = city['stat3_ko'][1]
        table_title = '공개가 비교표'
        table_sub = '1개월(4펜)·세금 포함'
        dose_head = ['2.5mg', '5mg', '7.5mg', '10mg', '12.5mg', '15mg']
        table_note = (f'각 클리닉 공식 페이지에 공개된 1개월(4펜)·세금 포함 가격입니다. '
                      f'<b>굵은 값</b>은 이 도시 {n}곳 중 가장 낮은 공개가(단순 가격 비교, 추천 아님)이며 '
                      f'‘—’는 공개 가격표에 해당 용량이 없다는 뜻입니다. 진찰료·영문 증명서는 별도입니다.')
        checks_title = '예약 전에 먼저 확인할 것'
        clinic_title = '클리닉별 예약·진찰료'
        clinic_sub = f'{n}곳 · 2.5mg 낮은순'
        faq_title = '자주 묻는 질문'
        other = [('all', '전체 11곳', '/Japan-mounjaro-helper/'), ('nav', '', '')]
        cta_b = '앱에서 11곳 전체 가격·계산기 보기'
        cta_p = '용량별 가격표, 진찰료·증명서·여행 경비 계산기, 기내 반입 체크리스트까지 한 앱에 있습니다.'
        cta_a = '전체 비교 열기'
        nav_title = '다른 도시 보기'
        foot = (f'정보 도우미 · {VERIFIED} 확인 기준<br>의료기관 알선·예약 대행·의약품 광고가 아니며, '
                f'처방 여부와 용량은 현지 의사 판단에 따릅니다.')
        foot_link = '개인정보처리방침 · 면책고지'
        foot_extra = ' <a href="/about/">소개</a> · <a href="/terms/">이용약관</a> · '
        crumb_home = 'jpsave.com'
        crumb_app = SITE
        lang_other_href = f'/Japan-mounjaro-helper/en/{slug}/'
        bottom_cta = '전체 11곳 비교·계산기'
        region_summary = sorted({c['bookingLabel'][lang] for c in rows}) + [f"한국어 진료·상담 {len(korean)}곳"]
    else:
        title = f"{city['en']} Mounjaro clinics: {n} prices, fees, booking routes"
        desc = (f"Published one-month (4-pen) Mounjaro prices at {n} {city['en']} clinics, with consultation "
                f"fees, booking routes and Korean-language support. From {yen(lo2[0])}.")
        og_title = f"{city['en']} Mounjaro clinics — {n} prices compared"
        og_desc = f"Published self-pay prices, consultation fees and booking routes at {n} clinics in {city['en']}."
        tw_title = f"{city['en']} Mounjaro clinics — prices & booking"
        tw_desc = 'Published prices only · consultation fees · booking routes · information only'
        site_name = SITE_EN
        h1 = f"{city['en']} Mounjaro clinics"
        h1_sub = f"{n} clinics · prices & booking"
        hero_h2 = f"{n} Mounjaro clinics in {city['en']} — one price table"
        hero_pill = f"Checked {VERIFIED}"
        stat_labels = ('2.5 mg from', '5 mg from', city['stat3_en'][0])
        stat3 = city['stat3_en'][1]
        table_title = 'Published prices'
        table_sub = '1 month (4 pens), tax incl.'
        dose_head = ['2.5mg', '5mg', '7.5mg', '10mg', '12.5mg', '15mg']
        table_note = (f"One-month (4-pen), tax-included prices published on each clinic's own page. "
                      f"<b>Bold</b> is the lowest published price among the {n} clinics in this city (a simple price "
                      f"comparison, not a recommendation); “—” means the published table has no such dose. "
                      f"Consultation fees and certificates are separate.")
        checks_title = 'Check before booking'
        clinic_title = 'Each clinic: booking and fees'
        clinic_sub = f'{n} clinics · 2.5 mg price order'
        faq_title = 'Frequently asked'
        other = [('all', 'All 11 clinics', '/Japan-mounjaro-helper/en/')]
        cta_b = 'All 11 clinics, prices and calculator in the app'
        cta_p = 'Dose-by-dose price tables, a cost calculator with consultation and certificates, and the carry-on checklist all live in one app.'
        cta_a = 'Open the full comparison'
        nav_title = 'Other cities'
        foot = (f'Informational helper · checked {VERIFIED}<br>Not medical brokerage, booking agency or prescription '
                f'drug advertising. Prescription eligibility and dosage are decided solely by the doctor who sees you.')
        foot_link = 'Privacy policy & disclaimer'
        foot_extra = ' <a href="/about/">About</a> · <a href="/terms/">Terms of use</a> · '
        crumb_home = 'jpsave.com'
        crumb_app = SITE_EN
        lang_other_href = f'/Japan-mounjaro-helper/{slug}/'
        bottom_cta = 'All 11 clinics & calculator'
        region_summary = sorted({c['bookingLabel'][lang] for c in rows}) + [f"Korean consult: {len(korean)}"]

    checks = city['checks_ko' if lang == 'ko' else 'checks_en']
    faqs = [faq_price(rows, lang), faq_lang(rows, lang), (city['faq3_ko'] if lang == 'ko' else city['faq3_en']), faq_dose(rows, lang)]

    meta = {'title': title, 'desc': desc,
            'itemlist_name': (f"{city['ko']} 마운자로 클리닉 공개가" if lang == 'ko' else f"{city['en']} Mounjaro clinics with published prices")}

    rows_html = []
    min_by_dose = {d: price_min(rows, d) for d in DOSES}
    for idx, c in enumerate(rows, 1):
        cells = []
        for d in DOSES:
            v = m1(c, d)
            if v is None:
                cells.append('<td class="na">—</td>')
            else:
                cls = ' class="min"' if v == min_by_dose[d] else ''
                cells.append(f'<td{cls}>{yen(v)}</td>')
        rows_html.append(f'<tr><th scope="row">{esc(SHORT[c["id"]][0 if lang == "ko" else 1])}</th>'
                         + ''.join(cells) + '</tr>')
    head_cells = ''.join(f'<th scope="col">{h}</th>' for h in dose_head)

    cards = ''.join(clinic_card(c, i, lang, slug) for i, c in enumerate(rows, 1))
    faq_html = ''.join(
        f'<details><summary>{esc(q)}</summary><p class="a">{esc(a)}</p></details>' for q, a in faqs)
    checks_html = ''.join('<li>' + esc(x) + '</li>' for x in checks)

    nav_items = []
    for s, label_ko, href_ko in [('tokyo', '도쿄', '/Japan-mounjaro-helper/tokyo/'),
                                 ('osaka', '오사카', '/Japan-mounjaro-helper/osaka/'),
                                 ('fukuoka', '후쿠오카', '/Japan-mounjaro-helper/fukuoka/')]:
        cnt = len(city_clinics(s))
        if lang == 'en':
            href = '/Japan-mounjaro-helper/en/' + s + '/'
            label = CITIES[s]['en']
            cnt_txt = f'{cnt} clinics'
        else:
            href = href_ko
            label = CITIES[s]['ko']
            cnt_txt = f'{cnt}곳'
        cls = ' class="is-on"' if s == slug else ''
        nav_items.append(f'<a{cls} href="{href}">{label}<em>{cnt_txt}</em></a>')
    nav_items.append(f'<a href="{other[0][2]}">{other[0][1]} <em>{"" if lang == "en" else "11곳"}</em></a>')

    canonical = f'{ORIGIN}/en/{slug}/' if lang == 'en' else f'{ORIGIN}/{slug}/'
    ko_url = f'{ORIGIN}/{slug}/'
    en_url = f'{ORIGIN}/en/{slug}/'
    lang_attr = 'lang="en" data-page-lang="en"' if lang == 'en' else 'lang="ko" data-page-lang="ko"'
    router = '' if lang == 'en' else lang_router(slug)
    og_image = OG_EN if lang == 'en' else OG_KO
    icon = '/Japan-mounjaro-helper/icon-192.png'
    switch_ko_cls = 'lang-btn' if lang == 'en' else 'lang-btn is-active'
    switch_en_cls = 'lang-btn is-active' if lang == 'en' else 'lang-btn'
    ld = json_ld(slug, lang, rows, meta, faqs)
    xtool = cross_tool(slug, lang)

    stat1 = yen(lo2[0]) + '~'
    stat2 = (yen(lo5[0]) + '~') if lo5 else ('—' if lang == 'ko' else '—')

    return f"""<!DOCTYPE html>
<html {lang_attr}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap">
{router}
<meta name="theme-color" content="#ffffff">
<meta name="color-scheme" content="light">
<meta name="robots" content="index,follow,max-image-preview:large">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{canonical}">
<link rel="alternate" hreflang="ko" href="{ko_url}">
<link rel="alternate" hreflang="en" href="{en_url}">
<link rel="alternate" hreflang="x-default" href="{ko_url}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="{esc(site_name)}">
<meta property="og:title" content="{esc(og_title)}">
<meta property="og:description" content="{esc(og_desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:locale" content="{'en_US' if lang == 'en' else 'ko_KR'}">
<meta property="og:image" content="{og_image}">
<meta property="og:image:type" content="image/png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(og_title)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(tw_title)}">
<meta name="twitter:description" content="{esc(tw_desc)}">
<meta name="twitter:image" content="{og_image}">
<link rel="icon" type="image/png" sizes="192x192" href="{icon}">
<link rel="apple-touch-icon" sizes="192x192" href="{icon}">
<link rel="preload" as="font" type="font/woff2" href="/Japan-mounjaro-helper/fonts/pretendard-qs.woff2" crossorigin>
<script type="application/ld+json">{ld}</script>
<style>{CSS}</style>
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-2489401647123304" crossorigin="anonymous"></script>
</head>
<body>
<div class="shell">
{qs_bar(lang, ko_url, en_url)}
<header class="head">
  <div class="brand">
    <div class="logo" aria-hidden="true"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3.4" y="3.4" width="17.2" height="17.2" rx="5"/><path d="M12 8.2v7.6M8.2 12h7.6"/></svg></div>
    <div class="brand-text">
      <h1>{esc(h1)}</h1>
      <p>{esc(h1_sub)}</p>
    </div>
  </div>
  <div class="meta-row">
    <span class="pill">🛡 {esc('정보 도우미 · 알선 아님' if lang == 'ko' else 'Information only · not a broker')}</span>
    <span class="verified">{esc(hero_pill)}</span>
  </div>
</header>
<nav class="crumb" aria-label="Breadcrumb">
  <a href="/">{crumb_home}</a><i>›</i>
  <a href="{('/Japan-mounjaro-helper/en/' if lang == 'en' else '/Japan-mounjaro-helper/')}">{esc(crumb_app)}</a><i>›</i>
  <span>{esc(city[lang])}</span>
</nav>
<main>
  <section class="hero">
    <span class="hero-pill">{esc(hero_pill)}</span>
    <h2>{esc(hero_h2)}</h2>
    <p class="hero-sub">{esc(city['kicker_ko' if lang == 'ko' else 'kicker_en'])} · {n}{'곳' if lang == 'ko' else ' clinics'}</p>
    <div class="hero-stats">
      <div class="stat"><span>{esc(stat_labels[0])}</span><strong>{stat1}</strong></div>
      <div class="stat"><span>{esc(stat_labels[1])}</span><strong>{stat2}</strong></div>
      <div class="stat"><span>{esc(stat_labels[2])}</span><strong>{stat3}</strong></div>
    </div>
  </section>
  <p class="points">{esc('1개월(4펜) · 세금 포함 공개가 · 지도' if lang == 'ko' else 'One-month (4-pen) · tax included · map')}</p>

  <h3 class="sec first">{esc(table_title)} <small>{esc(table_sub)}</small></h3>
  <div class="tbl-outer"><div class="tbl-wrap">
    <table class="cmp">
      <thead><tr><th scope="col">{esc('클리닉' if lang == 'ko' else 'Clinic')}</th>{head_cells}</tr></thead>
      <tbody>{''.join(rows_html)}</tbody>
    </table>
  </div></div>
  <p class="tbl-note">{table_note}{(' ' + esc(city['note_extra_ko'])) if lang == 'ko' and city.get('note_extra_ko') else (' ' + esc(city['note_extra_en'])) if lang == 'en' and city.get('note_extra_en') else ''}</p>
  <p class="tbl-note">{esc('표를 좌우로 넘기면 12.5mg·15mg까지 볼 수 있습니다.' if lang == 'ko' else 'Swipe the table to see 12.5 mg and 15 mg.')}</p>
  <div class="stripe">{''.join('<span class="chip-static">' + esc(x) + '</span>' for x in region_summary)}</div>

  <h3 class="sec">{esc(checks_title)} <small>{esc('예약·비용' if lang == 'ko' else 'booking & cost')}</small></h3>
  <div class="checks"><ul>{checks_html}</ul></div>

  <h3 class="sec">{esc(clinic_title)} <small>{esc(clinic_sub)}</small></h3>
  {cards}

  <h3 class="sec">{esc(faq_title)} <small>FAQ</small></h3>
  <div class="faq">{faq_html}</div>

  <div class="cta-box">
    <b>{esc(cta_b)}</b>
    <p>{esc(cta_p)}</p>
    <a href="{('/Japan-mounjaro-helper/en/' if lang == 'en' else '/Japan-mounjaro-helper/')}?region={slug}&amp;tab=clinics">{esc(cta_a)} {SVG_ARROW}</a>
  </div>

  <nav class="citynav" aria-label="{esc(nav_title)}">
    <h3 class="sec" style="margin-top:0">{esc(nav_title)}</h3>
    <div class="row">{''.join(nav_items)}</div>
  </nav>

{xtool}  <p class="foot">{foot}<br>{foot_extra}<a href="/privacy/">{esc(foot_link)}</a> · <a href="/guides/{'en/' if lang == 'en' else ''}">{'Guides' if lang == 'en' else '가이드'}</a></p>
</main>
</div>
<script>
/* 가격표가 화면보다 넓을 때만 오른쪽 가장자리를 흐려 '옆으로 넘길 수 있음'을 알린다 */
(function () {{
  var wraps = document.querySelectorAll('.tbl-outer');
  for (var i = 0; i < wraps.length; i++) {{
    (function (w) {{
      var sc = w.querySelector('.tbl-wrap');
      if (!sc) return;
      function upd() {{
        var more = sc.scrollWidth - sc.clientWidth - sc.scrollLeft;
        w.classList.toggle('can-more', more > 2);
      }}
      sc.addEventListener('scroll', upd, {{ passive: true }});
      window.addEventListener('resize', upd);
      upd();
    }})(wraps[i]);
  }}
}})();
</script>
</body>
</html>
"""


def main():
    out = []
    for slug in CITIES:
        ko_path = REPO / slug / 'index.html'
        en_path = REPO / 'en' / slug / 'index.html'
        ko_path.parent.mkdir(parents=True, exist_ok=True)
        en_path.parent.mkdir(parents=True, exist_ok=True)
        ko_path.write_text(build_city(slug, 'ko'), 'utf-8')
        en_path.write_text(build_city(slug, 'en'), 'utf-8')
        out.append(str(ko_path.relative_to(REPO)))
        out.append(str(en_path.relative_to(REPO)))
    print('wrote', len(out), 'pages')
    for p in out:
        print(' ', p)


if __name__ == '__main__':
    main()
