#!/usr/bin/env python3
"""docs/설문결과.xlsx -> report.html (표준 라이브러리만 사용)
사용: python3 tools/make_report.py docs/설문결과.xlsx report.html"""
import sys, re, zipfile, collections, html
import xml.etree.ElementTree as ET

NS = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
T = '{%s}t' % NS['m']


def load(path):
    z = zipfile.ZipFile(path)
    ss = [''.join(t.text or '' for t in si.iter(T)) for si in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si', NS)]
    rows = []
    for r in ET.fromstring(z.read('xl/worksheets/sheet1.xml')).iter('{%s}row' % NS['m']):
        d = {}
        for c in r.findall('m:c', NS):
            col = re.match(r'[A-Z]+', c.get('r')).group()
            v = c.find('m:v', NS)
            t = c.get('t')
            d[col] = ss[int(v.text)] if t == 's' and v is not None else (''.join(x.text or '' for x in c.iter(T)) if t == 'inlineStr' else (v.text if v is not None else ''))
        rows.append(d)
    return rows


RESULT = {}


def esc(s):
    return html.escape(str(s))


# ---- 주관식 묶음 규칙 (키워드 → 주제) ----
THEMES = [
    ('걷는 시간·이동 부담 줄이기', ['걷는 시간', '많이 걷지']),
    ('아이·유모차 동반 배려', ['유모차', '아이가 어려서', '낮잠']),
    ('친구·단톡방 공유 편의', ['단톡방']),
    ('분위기 맞춤 실내 장소 (포토·카페·전시)', ['포토', '카페', '전시']),
    ('외국어(영어·중국어) 지원', ['English', '영어·중국어']),
    ('영업시간·결제·예약·가성비 정보', ['opening hours', '예약', '가성비']),
    ('혼자 여행자 배려 (1인 식사)', ['1인 식사']),
    ('크고 단순한 화면', ['글씨가 크고']),
]


def theme_of(text):
    for name, keys in THEMES:
        if any(k in text for k in keys):
            return name
    return '기타'


def main(src, out):
    rows = load(src)
    hdr, data = rows[0], rows[1:]
    N = len(data)
    COLS = 'BCDEFGHIJKLMNO'
    qs = {}
    for i, col in enumerate(COLS, 1):
        qs[i] = (hdr[col], [r.get(col, '').strip() for r in data])

    def title(i):
        return re.sub(r'^Q\d+\.\s*', '', qs[i][0])

    def count(i, multi=False, norm=None):
        c = collections.Counter()
        for v in qs[i][1]:
            for x in ([s.strip() for s in v.split(', ')] if multi else [v]):
                if x:
                    c[norm(x) if norm else x] += 1
        return c

    pct = lambda n, d=N: f'{n / d * 100:.0f}%'
    top = lambda c, k=2: c.most_common(k)

    def rating(i):
        c = count(i, norm=lambda x: x[0])
        return {k: c.get(str(k), 0) for k in range(1, 6)}

    # ---------- SVG 그래프 ----------
    TEAL, MUTED = '#0f766e', '#cbd5e1'
    PALETTE = ['#0f766e', '#2563eb', '#d97706', '#7c3aed', '#64748b', '#be185d']

    def hbar(c, order=None, hl=2, d=N):
        items = [(k, c[k]) for k in order] if order else c.most_common()
        mx = max(v for _, v in items)
        lab_w, bar_w, rh = 170, 380, 30
        h = rh * len(items) + 6
        s = [f'<svg viewBox="0 0 640 {h}" role="img" class="chart">']
        for j, (k, v) in enumerate(items):
            y = j * rh + 4
            w = bar_w * v / mx
            col = TEAL if j < hl else MUTED
            s.append(f'<text x="{lab_w - 8}" y="{y + 17}" text-anchor="end" class="lab">{esc(k)}</text>')
            s.append(f'<rect x="{lab_w}" y="{y + 3}" width="{w:.1f}" height="20" rx="3" fill="{col}"/>')
            s.append(f'<text x="{lab_w + w + 6:.1f}" y="{y + 18}" class="val">{v}명 ({pct(v, d)})</text>')
        s.append('</svg>')
        return ''.join(s)

    def column(items, hl_max=True):
        mx = max(v for _, v in items) or 1
        n = len(items)
        cw = 640 / n
        s = ['<svg viewBox="0 0 640 230" role="img" class="chart">']
        for j, (k, v) in enumerate(items):
            h = 150 * v / mx
            x = j * cw + cw * 0.2
            col = TEAL if v == mx and hl_max else MUTED
            s.append(f'<rect x="{x:.1f}" y="{185 - h:.1f}" width="{cw * 0.6:.1f}" height="{h:.1f}" rx="3" fill="{col}"/>')
            s.append(f'<text x="{x + cw * 0.3:.1f}" y="{178 - h:.1f}" text-anchor="middle" class="val">{v}명</text>')
            s.append(f'<text x="{x + cw * 0.3:.1f}" y="208" text-anchor="middle" class="lab">{esc(k)}</text>')
            s.append(f'<text x="{x + cw * 0.3:.1f}" y="224" text-anchor="middle" class="sub">{pct(v)}</text>')
        s.append('</svg>')
        return ''.join(s)

    import math

    def donut(c, order=None):
        items = [(k, c[k]) for k in order] if order else c.most_common()
        tot = sum(v for _, v in items)
        cx, cy, r, rw = 110, 110, 85, 36
        s = ['<svg viewBox="0 0 640 220" role="img" class="chart">']
        a0 = -math.pi / 2
        for j, (k, v) in enumerate(items):
            a1 = a0 + 2 * math.pi * v / tot
            large = 1 if a1 - a0 > math.pi else 0
            p = lambda rad, a: (cx + rad * math.cos(a), cy + rad * math.sin(a))
            (x0, y0), (x1, y1), (x2, y2), (x3, y3) = p(r, a0), p(r, a1 - 1e-4), p(r - rw, a1 - 1e-4), p(r - rw, a0)
            s.append(f'<path d="M{x0:.1f},{y0:.1f} A{r},{r} 0 {large} 1 {x1:.1f},{y1:.1f} L{x2:.1f},{y2:.1f} A{r - rw},{r - rw} 0 {large} 0 {x3:.1f},{y3:.1f} Z" fill="{PALETTE[j % 6]}" stroke="#fff" stroke-width="2"/>')
            ly = 30 + j * 32
            s.append(f'<rect x="250" y="{ly - 12}" width="14" height="14" rx="3" fill="{PALETTE[j % 6]}"/>')
            s.append(f'<text x="272" y="{ly}" class="lab">{esc(k)}</text>')
            s.append(f'<text x="520" y="{ly}" class="val">{v}명 ({pct(v)})</text>')
            a0 = a1
        s.append(f'<text x="{cx}" y="{cy + 6}" text-anchor="middle" class="big">{tot}명</text></svg>')
        return ''.join(s)

    sections = []

    def add(i, kind, chart, analysis, note=''):
        sections.append((i, kind, chart, analysis, note))

    # Q1 연령대
    c = count(1)
    order = ['10대', '20대', '30대', '40대', '50대 이상']
    t = top(c, 1)[0]
    young = c['20대'] + c['30대']
    add(1, '막대', column([(k, c[k]) for k in order]),
        f'{t[0]}가 {t[1]}명({pct(t[1])})으로 가장 많고, 20~30대가 {young}명({pct(young)})으로 응답자의 대부분을 차지했습니다. '
        f'50대 이상도 {c["50대 이상"]}명({pct(c["50대 이상"])})이 참여해 연령대가 한쪽으로만 쏠리지는 않았습니다.')

    # Q2
    c = count(2)
    order = ['없음', '없지만 6개월 내 계획 있음', '1회', '2회 이상']
    yes = c['1회'] + c['2회 이상']
    add(2, '원형', donut(c, order),
        f'최근 2년 내 제주 여행 경험이 있는 응답자는 {yes}명({pct(yes)})이고, 그중 2회 이상이 {c["2회 이상"]}명으로 가장 큰 비중입니다. '
        f'경험이 없어도 6개월 내 계획이 있는 응답자가 {c["없지만 6개월 내 계획 있음"]}명 있어, 예비 이용자까지 어느 정도 포함됩니다.')

    # Q3
    c = count(3)
    t = top(c, 2)
    add(3, '막대', hbar(c),
        f'{t[0][0]}({t[0][1]}명, {pct(t[0][1])})와 {t[1][0]}·친구({t[1][1]}명)가 상위를 차지했습니다. '
        f'가족 여행은 아이 동반 {c["가족(아이 동반)"]}명과 어른만 {c["가족(어른만)"]}명을 합쳐 {c["가족(아이 동반)"] + c["가족(어른만)"]}명({pct(c["가족(아이 동반)"] + c["가족(어른만)"])})입니다. '
        '동행 유형에 따라 필요한 코스가 달라 보여 유형별 추천 기준이 필요해 보입니다.')

    # Q4
    c = count(4)
    chg = c['한 번'] + c['여러 번']
    add(4, '원형', donut(c, ['여러 번', '한 번', '없음']),
        f'여행 중 날씨 때문에 계획을 바꾼 적이 있는 응답자가 {chg}명({pct(chg)})으로, 열 명 중 일곱 명 이상이 겪은 문제입니다. '
        f'여러 번 바꾼 응답자도 {c["여러 번"]}명({pct(c["여러 번"])})에 달해 비 오는 날 대안 코스에 대한 수요가 분명합니다.')

    # Q5 (바꾼 적 있는 사람만)
    c5 = collections.Counter()
    base = 0
    for a, b in zip(qs[4][1], qs[5][1]):
        if a != '없음':
            base += 1
            for x in b.split(', '):
                if x:
                    c5[x] += 1
    t = top(c5, 2)
    add(5, '막대', hbar(c5, d=base),
        f'계획을 바꾼 {base}명 기준으로 {t[0][0]}가 {t[0][1]}명({pct(t[0][1], base)})으로 가장 많고, 다음은 {t[1][0]}({t[1][1]}명)입니다. '
        f'비가 가장 흔한 원인이지만 강풍·안개 등 비 외의 날씨도 함께 언급돼 폭넓은 날씨 대응이 필요합니다.',
        f'계획을 바꾼 적 있는 {base}명만 집계 (복수 선택 가능, 비율은 {base}명 기준)')

    # Q6
    c = count(6, True)
    t = top(c, 3)
    add(6, '막대', hbar(c),
        f'불편한 점은 {t[0][0]}({t[0][1]}명), {t[1][0]}({t[1][1]}명), {t[2][0]}({t[2][1]}명) 순으로 많았지만 항목 간 차이가 크지 않습니다. '
        '정보 탐색·동선·혼잡 등 여러 불편이 고르게 나타나 한 가지만 해결해서는 부족하다는 뜻입니다.',
        '복수 선택(최대 2개), 비율은 응답자 50명 기준')

    # Q7
    c = count(7, True)
    t = top(c, 3)
    add(7, '막대', hbar(c, hl=3),
        f'{t[0][0]}({t[0][1]}명), {t[1][0]}({t[1][1]}명), {t[2][0]}({t[2][1]}명)이 상위 3개입니다. '
        '실내에서 오래 머물 수 있는 문화·체험 공간과 카페 수요가 크고, 온천·스파 같은 목적지형은 상대적으로 적습니다.',
        '복수 선택, 비율은 응답자 50명 기준')

    # Q8
    c = count(8)
    order = ['같은 지역만', '인접 지역까지', '상관없음']
    near = c['같은 지역만'] + c['인접 지역까지']
    add(8, '원형', donut(c, order),
        f'{near}명({pct(near)})이 같은 지역 또는 인접 지역 안에서 이동하길 원했고, 멀리 가도 상관없다는 응답은 {c["상관없음"]}명({pct(c["상관없음"])})에 그쳤습니다. '
        '비 오는 날 코스는 한 권역 안에서 짧은 이동으로 묶는 것이 좋겠습니다.')

    # Q9
    c = count(9, True)
    t = top(c, 3)
    add(9, '막대', hbar(c),
        f'{t[0][0]}({t[0][1]}명)이 가장 많이 쓰였고 {t[1][0]}({t[1][1]}명), {t[2][0]}({t[2][1]}명)가 뒤를 이었습니다. '
        f'AI 챗봇도 {c["AI 챗봇"]}명({pct(c["AI 챗봇"])})이 이미 활용하고 있어 새로운 탐색 수단으로 받아들여질 여지가 있습니다.',
        '복수 선택, 비율은 응답자 50명 기준')

    # Q10
    r = rating(10)
    avg = sum(k * v for k, v in r.items()) / N
    good = r[4] + r[5]
    add(10, '막대', column([(f'{k}점', r[k]) for k in range(1, 6)]),
        f'평균 {avg:.1f}점이며 4점 이상이 {good}명({pct(good)})입니다. '
        f'가장 많은 점수는 4점({r[4]}명)이고 1점은 없었으며 2점도 {r[2]}명에 그쳐 대체로 쓸 만하다는 평가입니다. 다만 만점인 5점은 {r[5]}명({pct(r[5])})뿐이라 개선 여지가 남아 있습니다.')

    # Q11
    c = count(11)
    t = top(c, 2)
    add(11, '막대', hbar(c),
        f'{t[0][0]}({t[0][1]}명, {pct(t[0][1])})이 가장 마음에 든 점으로 꼽혔고, 다음은 {t[1][0]}({t[1][1]}명)입니다. '
        '바로 실행할 수 있게 짜인 구성과 연결 기능에 대한 호응이 크고, 텍스트 복사와 지역 색 표시는 상대적으로 낮았습니다.')

    # Q12
    c = count(12)
    t = top(c, 2)
    add(12, '원형', donut(c),
        f'받고 싶은 방식은 {t[0][0]}({t[0][1]}명, {pct(t[0][1])}), {t[1][0]}({t[1][1]}명) 순입니다. '
        f'공유·저장 방식(카카오톡 공유 + 이미지 저장)이 합쳐 {c["카카오톡 공유"] + c["이미지 저장"]}명({pct(c["카카오톡 공유"] + c["이미지 저장"])})으로, 화면에서 보는 것만큼 가져가서 쓰려는 수요도 큽니다.')

    # Q13
    r = rating(13)
    avg = sum(k * v for k, v in r.items()) / N
    good = r[4] + r[5]
    add(13, '막대', column([(f'{k}점', r[k]) for k in range(1, 6)]),
        f'평균 {avg:.1f}점이고 4점 이상이 {good}명({pct(good)})으로 이용 의향이 높습니다. '
        f'꼭 쓸 것이라는 5점이 {r[5]}명({pct(r[5])})으로 코스 유용도(Q10)의 5점보다 훨씬 많아, 코스 품질이 조금 부족해도 서비스 자체에 대한 기대가 큽니다.')

    # Q14 주관식
    texts = [t for t in qs[14][1] if t]
    th = collections.Counter(theme_of(t) for t in texts)
    ex = collections.defaultdict(collections.Counter)
    for t in texts:
        ex[theme_of(t)][t] += 1
    blank = N - len(texts)
    total_theme = len(texts)
    items = th.most_common()
    mx = items[0][1]
    h14 = ['<div class="themes">']
    for name, n in items:
        quotes = ''.join(f'<li>“{esc(q)}” <span class="n">×{k}</span></li>' if k > 1 else f'<li>“{esc(q)}”</li>' for q, k in ex[name].most_common())
        h14.append(f'<div class="theme"><div class="thead"><b>{esc(name)}</b><span class="tn">{n}건 ({pct(n, total_theme)})</span></div>'
                   f'<div class="tbar"><i style="width:{n / mx * 100:.0f}%"></i></div><ul>{quotes}</ul></div>')
    h14.append('</div>')
    t = items
    add(14, '묶음', ''.join(h14),
        f'작성한 {total_theme}명({pct(total_theme)}) 의견을 비슷한 내용끼리 묶었고, {t[0][0]}({t[0][1]}건)과 {t[1][0]}({t[1][1]}건)가 가장 많았습니다. '
        '동행 유형(커플·아이 동반·친구·외국인)에 맞춘 요구가 많아 추천 조건을 고를 수 있게 하는 방향이 유력합니다.',
        f'미작성(선택 문항) {blank}명 제외 · 같은 문장은 ×횟수로 표시')

    # ---------- 핵심 인사이트 5가지 (근거 숫자는 모두 응답에서 계산) ----------
    def who(i, pred):
        return sum(1 for v in qs[i][1] if pred(v))

    c6, c7, c8, c12 = count(6, True), count(7, True), count(8), count(12)
    n_near = c8['같은 지역만'] + c8['인접 지역까지']
    n_indoor = who(7, lambda v: any(k in v for k in ('카페', '박물관', '체험')))
    n_info = who(6, lambda v: any(k in v for k in ('갈 곳 찾기', '영업시간', '이동 동선')))
    n_share = c12['카카오톡 공유'] + c12['이미지 저장']
    use = [int(v[0]) for v in qs[10][1]]
    inten = [int(v[0]) for v in qs[13][1]]
    n_use4 = sum(u >= 4 for u in use)
    n_int4 = sum(i >= 4 for i in inten)
    n_gap = sum(1 for u, i in zip(use, inten) if i >= 4 and u <= 3)
    c11 = count(11)
    INSIGHTS = [
        ('비 오는 날 코스는 한 권역 안에서 짧은 이동으로 묶는다',
         f'{n_near}명({pct(n_near)})이 같은 지역({c8["같은 지역만"]}명) 또는 인접 지역({c8["인접 지역까지"]}명)까지만 이동하겠다고 답했고, 불편한 점으로 이동 중 비 맞음 {c6["이동 중 비 맞음"]}명·이동 동선 짜기 {c6["이동 동선 짜기"]}명이 꼽혔습니다.',
         '코스를 한 권역 안에서 짜고, 장소 사이 이동 시간과 비를 맞는 구간을 카드마다 표시합니다.'),
        ('실내에서 오래 머무는 장소(카페·전시·체험)를 기본 구성으로 쓴다',
         f'카페·티하우스 {c7["카페·티하우스"]}명, 박물관·미술관 {c7["박물관·미술관"]}명, 체험·공방 {c7["체험·공방"]}명으로, 셋 중 하나라도 고른 응답자가 {n_indoor}명({pct(n_indoor)})입니다.',
         '시간대별 코스의 기본 블록을 카페·전시·체험으로 채우고, 온천·스파·쇼핑은 선택 옵션으로 둡니다.'),
        ('불편의 핵심은 정보 탐색이므로 영업시간·동선을 자동으로 반영한다',
         f'갈 곳 찾기 {c6["갈 곳 찾기"]}명, 영업시간·휴무 확인 {c6["영업시간·휴무 확인"]}명, 이동 동선 짜기 {c6["이동 동선 짜기"]}명 중 하나 이상을 고른 응답자가 {n_info}명({pct(n_info)})입니다.',
         '영업 중 여부와 휴무일을 코스 생성 때 걸러 내고, 장소 카드에 영업시간을 함께 보여 줍니다.'),
        ('결과는 카카오톡 공유·이미지 저장으로 가져가게 한다',
         f'받고 싶은 방식으로 카카오톡 공유 {c12["카카오톡 공유"]}명과 이미지 저장 {c12["이미지 저장"]}명을 합쳐 {n_share}명({pct(n_share)})이 꼽았고, 마음에 든 점 2위가 카카오맵 링크({c11["카카오맵 링크"]}명)였습니다.',
         '결과 화면에 카카오톡 공유와 이미지 저장 버튼을 두고, 장소마다 카카오맵 링크를 붙입니다.'),
        ('이용 의향은 높지만 코스 품질이 병목이니 동행 유형별로 맞춘다',
         f'이용 의향 4점 이상은 {n_int4}명({pct(n_int4)})인데 코스 유용도 4점 이상은 {n_use4}명({pct(n_use4)})에 그치고, 의향이 높은 {n_int4}명 중 {n_gap}명({pct(n_gap, n_int4)})은 유용도를 3점 이하로 줬습니다.',
         '시작할 때 동행 유형(커플·아이 동반·친구 등)을 묻고, 걷는 시간과 아이 동반 배려처럼 유형별 요구를 반영해 코스를 다시 만듭니다.'),
    ]
    insight_html = ''.join(
        f'<li><div class="it"><span class="in">{k}</span>{esc(t)}</div>'
        f'<p class="ie"><b>근거</b> {esc(e)}</p><p class="ia"><b>앱 반영</b> {esc(a)}</p></li>'
        for k, (t, e, a) in enumerate(INSIGHTS, 1))
    insight_html = (f'<section class="card insights" id="insights"><h2>핵심 인사이트 5가지</h2>'
                    f'<p class="note">응답 {N}명 기준 · 표본이 작고 가상 데이터라 방향을 잡는 참고용입니다.</p><ol>{insight_html}</ol></section>')

    # ---------- 대표 그룹 (동행 유형 Q3 기준) ----------
    GROUPS = [
        ('동선 짧은 데이트를 찾는 커플', ['커플']),
        ('혼자 탐색하는 여행자', ['혼자']),
        ('단톡방에 공유하는 친구들', ['친구']),
        ('이동 부담이 큰 가족', ['가족(아이 동반)', '가족(어른만)']),
    ]

    def tops(vals, multi=False, k=2):
        c = collections.Counter()
        for v in vals:
            for x in ([y.strip() for y in v.split(', ')] if multi else [v]):
                if x:
                    c[x] += 1
        if not c:
            return [], 0
        mx = max(c.values())
        lead = [x for x, v in c.items() if v == mx]          # 동률이면 모두
        return (lead if len(lead) > 1 else [x for x, _ in c.most_common(k)] if k > 1 and False else lead), mx

    group_html = []
    group_data = []
    for gname, members in GROUPS:
        idx = [j for j, v in enumerate(qs[3][1]) if v in members]
        gn = len(idx)
        col = lambda q: [qs[q][1][j] for j in idx]
        ages = collections.Counter(col(1))
        age_txt = ', '.join(f'{a} {pct(n, gn)}' for a, n in ages.most_common(2))
        mix = ' · '.join(f'{m} {sum(1 for v in col(3) if v == m)}명' for m in members)
        r8 = collections.Counter(col(8))
        move = ', '.join(f'{a} {pct(n, gn)}' for a, n in r8.most_common(2))
        how = ', '.join(f'{a} {n}명' for a, n in collections.Counter(x for v in col(9) for x in v.split(', ') if x).most_common(2))
        pain, pn = tops(col(6), True)
        pain_txt = f'{" · ".join(pain)} ({pn}명)'
        themes_g = collections.Counter(theme_of(t) for t in col(14) if t)
        out_lead, on = tops(col(12))
        if themes_g and themes_g.most_common(1)[0][1] >= 3:
            tn, tc = themes_g.most_common(1)[0]
            want = f'{tn} (자유 의견 {tc}건)'
        else:
            tied = [t for t, v in themes_g.items() if v == max(themes_g.values())] if themes_g else []
            want = (f'자유 의견이 갈려 뚜렷한 1위 없음 ({" · ".join(tied)} 각 {max(themes_g.values())}건)' if tied else '자유 의견 없음')
        want += f' · 결과는 {" · ".join(out_lead)} ({on}명)'
        avg13 = sum(int(v[0]) for v in col(13)) / gn
        avg10 = sum(int(v[0]) for v in col(10)) / gn
        quote = collections.Counter(t for t in col(14) if t).most_common(1)
        exp_top = collections.Counter(col(2)).most_common(1)[0][0]
        seek_top = [x for x, _ in collections.Counter(y for v in col(7) for y in v.split(', ') if y).most_common(2)]
        group_data.append(dict(
            name=gname, n=gn, pct=pct(gn),
            rows=[('동행', mix), ('연령', age_txt), ('이동 범위', move), ('정보 찾는 방법', how),
                  ('가장 큰 불편', pain_txt), ('가장 원하는 기능', want),
                  ('평가', f'코스 유용도 평균 {avg10:.1f}점 · 이용 의향 평균 {avg13:.1f}점')],
            quote=quote[0][0] if quote else '', exp=exp_top, seek=seek_top, pain=pain, how_top=how, move_top=r8.most_common(1)[0][0],
            want=want, age_top=ages.most_common(1)[0][0]))
        group_html.append(
            f'<div class="grp"><div class="gh"><b>{esc(gname)}</b><span class="gp">{gn}명 · {pct(gn)}</span></div>'
            f'<div class="gbar"><i style="width:{gn / N * 100:.0f}%"></i></div>'
            f'<dl><dt>동행</dt><dd>{esc(mix)}</dd>'
            f'<dt>연령</dt><dd>{esc(age_txt)}</dd>'
            f'<dt>이동 범위</dt><dd>{esc(move)}</dd>'
            f'<dt>정보 찾는 방법</dt><dd>{esc(how)}</dd>'
            f'<dt>가장 큰 불편</dt><dd>{esc(pain_txt)}</dd>'
            f'<dt>가장 원하는 기능</dt><dd>{esc(want)}</dd>'
            f'<dt>평가</dt><dd>코스 유용도 평균 {avg10:.1f}점 · 이용 의향 평균 {avg13:.1f}점</dd></dl></div>')
    group_html = (f'<section class="card" id="groups"><h2>응답자 대표 그룹 {len(GROUPS)}개</h2>'
                  f'<p class="note">동행 유형(Q3)이 비슷한 응답자끼리 묶었습니다. 가족은 아이 동반과 어른만을 합쳤습니다. '
                  f'설문에 이동 수단 문항이 없어 이동 수단 대신 이동 가능 범위(Q8)와 정보 찾는 방법(Q9)을 보여 줍니다. '
                  f'그룹당 5~15명이라 경향만 참고하세요.</p><div class="grps">{"".join(group_html)}</div></section>')

    # ---------- HTML ----------
    ids = [(i, title(i)) for i in range(1, 15)]
    cards = []
    for i, kind, chart, analysis, note in sections:
        cards.append(f'''<section class="card" id="q{i}">
<h2><span class="qn">Q{i}</span>{esc(title(i))}</h2>
<div class="tag">{kind if kind == '묶음' else kind + ' 그래프'}{' · 주관식 답변 묶음' if kind == '묶음' else ''}</div>
{chart}
{f'<p class="note">{esc(note)}</p>' if note else ''}
<p class="analysis"><b>분석</b> {esc(analysis)}</p>
</section>''')
    page = f'''<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>비가 오는 제주엔 설문 리포트</title>
<style>
:root{{--bg:#f4f7f7;--card:#fff;--ink:#1e293b;--sub:#64748b;--line:#e2e8f0;--teal:#0f766e}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Noto Sans KR",sans-serif;line-height:1.65}}
header{{background:linear-gradient(135deg,#0f766e,#155e75);color:#fff;padding:44px 20px 36px}}
.wrap{{max-width:760px;margin:0 auto;padding:0 16px}}
header h1{{margin:0 0 6px;font-size:28px}}
header p{{margin:0;opacity:.9}}
.stats{{display:flex;gap:12px;margin-top:20px;flex-wrap:wrap}}
.stat{{background:rgba(255,255,255,.15);border-radius:10px;padding:10px 16px}}
.stat b{{display:block;font-size:22px}}
.warn{{background:#fef3c7;border:1px solid #f59e0b;color:#78350f;border-radius:10px;padding:12px 16px;margin:20px 0;font-size:14px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:22px 22px 18px;margin:18px 0}}
.card h2{{font-size:17px;margin:0 0 4px;line-height:1.5}}
.qn{{display:inline-block;background:var(--teal);color:#fff;border-radius:6px;padding:0 8px;margin-right:8px;font-size:14px}}
.tag{{font-size:12px;color:var(--sub);margin-bottom:8px}}
.chart{{width:100%;height:auto;display:block}}
.lab{{font-size:13px;fill:var(--ink)}} .val{{font-size:13px;fill:var(--sub)}} .sub{{font-size:11px;fill:var(--sub)}} .big{{font-size:20px;font-weight:700;fill:var(--ink)}}
.note{{font-size:12.5px;color:var(--sub);margin:4px 0 0}}
.analysis{{margin:12px 0 0;padding:12px 14px;background:#f0fdfa;border-left:4px solid var(--teal);border-radius:6px;font-size:14.5px}}
.analysis b{{color:var(--teal);margin-right:6px}}
.theme{{border:1px solid var(--line);border-radius:10px;padding:10px 14px;margin:10px 0}}
.thead{{display:flex;justify-content:space-between;gap:8px}}
.tn{{color:var(--teal);font-weight:600;white-space:nowrap}}
.tbar{{height:8px;background:var(--line);border-radius:4px;margin:6px 0}} .tbar i{{display:block;height:100%;background:var(--teal);border-radius:4px}}
.theme ul{{margin:6px 0 0;padding-left:18px;font-size:13.5px;color:#334155}} .n{{color:var(--sub)}}
.insights{{border-color:var(--teal);border-width:2px}}
.insights h2{{margin:0 0 4px;font-size:19px}}
.insights ol{{list-style:none;margin:10px 0 0;padding:0}}
.insights li{{padding:14px 0;border-top:1px solid var(--line)}}
.it{{font-weight:700;font-size:15.5px}}
.in{{display:inline-block;background:var(--teal);color:#fff;border-radius:50%;width:24px;height:24px;line-height:24px;text-align:center;margin-right:8px;font-size:13px}}
.ie,.ia{{margin:6px 0 0 32px;font-size:14px}}
.ie b,.ia b{{display:inline-block;min-width:56px;color:var(--teal)}}
.ia{{background:#f0fdfa;border-radius:6px;padding:6px 10px}}
.grps{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px;margin-top:10px}}
.grp{{border:1px solid var(--line);border-radius:12px;padding:14px 16px}}
.gh{{display:flex;justify-content:space-between;gap:8px;align-items:baseline}}
.gh b{{font-size:16px}}.gp{{color:var(--teal);font-weight:700;white-space:nowrap}}
.gbar{{height:8px;background:var(--line);border-radius:4px;margin:8px 0 10px}}.gbar i{{display:block;height:100%;background:var(--teal);border-radius:4px}}
.grp dl{{margin:0;font-size:13.5px}}.grp dt{{color:var(--sub);font-size:12px;margin-top:8px}}.grp dd{{margin:0}}
.hbtns{{float:right;display:flex;gap:8px;flex-wrap:wrap;justify-content:flex-end;max-width:100%}}
.pdf-btn{{display:inline-block;text-decoration:none;background:#fff;color:var(--teal);border:0;border-radius:8px;padding:8px 14px;font-size:14px;font-weight:700;cursor:pointer;font-family:inherit}}
.pdf-btn:hover{{background:#f0fdfa}}
@media(max-width:720px){{.hbtns{{float:none;justify-content:flex-start;margin-bottom:10px}}}}
@page{{size:A4;margin:12mm}}
@media print{{
.hbtns,.pdf-btn{{display:none!important}}
*{{-webkit-print-color-adjust:exact;print-color-adjust:exact}}
body{{background:#fff}}
header{{padding:20px 0 16px}}
.card{{break-inside:avoid;page-break-inside:avoid;margin:12px 0}}
.insights,#groups,#q14{{break-inside:auto;page-break-inside:auto}}
.insights li,.grp,.th{{break-inside:avoid;page-break-inside:avoid}}
h2,h3{{break-after:avoid;page-break-after:avoid}}
.chart{{break-inside:avoid}}
}}
footer{{color:var(--sub);font-size:12.5px;text-align:center;padding:20px 0 40px}}
</style></head><body>
<header><div class="wrap">
<div class="hbtns"><a class="pdf-btn" href="report.docx" download>Word로 받기</a><a class="pdf-btn" href="report.xlsx" download>Excel로 받기</a><button type="button" class="pdf-btn" onclick="window.print()">PDF로 저장</button></div>
<h1>비가 오는 제주엔 설문 리포트</h1>
<p>비 오는 날 제주 여행 코스 추천 서비스에 대한 설문 결과</p>
<div class="stats"><div class="stat"><b>{N}명</b>응답자</div><div class="stat"><b>{len(ids)}문항</b>객관식 13 · 주관식 1</div></div>
</div></header>
<div class="wrap">
<div class="warn"><b>시험용 가상 데이터입니다.</b> 이 리포트는 Apps Script로 만든 가상 응답 50건을 바탕으로 한 화면 확인용이며, 실제 설문 결과로 사용하거나 보고하지 마세요.</div>
{insight_html}
{group_html}
{''.join(cards)}
<footer>docs/설문결과.xlsx 기준 · 비율은 응답자 {N}명 기준이며 반올림하여 합계가 100%와 다를 수 있습니다.</footer>
</div></body></html>'''
    RESULT.update(N=N, insights=INSIGHTS, groups=group_data, title=title,
                  analysis={i: a for i, _, _, a, _ in sections}, notes={i: n for i, _, _, _, n in sections},
                  themes=[(k, v) for k, v in th.most_common()], theme_examples={k: v.most_common() for k, v in ex.items()},
                  written=len(texts))
    open(out, 'w', encoding='utf-8').write(page)
    print('written', out, len(page), 'bytes; themes:', dict(th))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
