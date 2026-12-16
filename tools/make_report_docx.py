#!/usr/bin/env python3
"""docs/설문결과.xlsx -> report.docx (인사이트·대표 그룹·페르소나·문항별 분석, 그래프 대신 표. 표준 라이브러리만 사용)
사용: python3 tools/make_report_docx.py docs/설문결과.xlsx report.docx"""
import sys, os, re, zipfile, collections
from xml.sax.saxutils import escape as xe

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_report as mr
from make_report_xlsx import ORD, MULTI, SHORT

TEAL = '0F766E'
W = 9638  # A4 본문 폭(dxa): 11906 - 좌우 여백 1134*2


def run(text, b=False, i=False, color=None, sz=None):
    pr = ''
    if b: pr += '<w:b/>'
    if i: pr += '<w:i/>'
    if color: pr += f'<w:color w:val="{color}"/>'
    if sz: pr += f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>'
    return f'<w:r>{"<w:rPr>" + pr + "</w:rPr>" if pr else ""}<w:t xml:space="preserve">{xe(text)}</w:t></w:r>'


def para(content, style=None, keep=False, after=None, jc=None):
    """content: 문자열 또는 run XML 조각."""
    if not content.startswith('<w:r'):
        content = run(content)
    pr = ''
    if style: pr += f'<w:pStyle w:val="{style}"/>'
    if keep: pr += '<w:keepNext/>'
    if after is not None: pr += f'<w:spacing w:after="{after}"/>'
    if jc: pr += f'<w:jc w:val="{jc}"/>'
    return f'<w:p>{"<w:pPr>" + pr + "</w:pPr>" if pr else ""}{content}</w:p>'


def cell(text, w, head=False, shade=None, bold=False, jc=None):
    tcpr = f'<w:tcW w:w="{w}" w:type="dxa"/>'
    if head: tcpr += f'<w:shd w:val="clear" w:color="auto" w:fill="{TEAL}"/>'
    elif shade: tcpr += f'<w:shd w:val="clear" w:color="auto" w:fill="{shade}"/>'
    paras = ''.join(para(run(t, b=head or bold, color='FFFFFF' if head else None), jc=jc, after=0)
                    for t in str(text).split('\n'))
    return f'<w:tc><w:tcPr>{tcpr}</w:tcPr>{paras}</w:tc>'


def table(rows, widths, header=True, first_col_bold=False, num_cols=()):
    """rows: 문자열 리스트의 리스트. widths 합은 W. num_cols: 오른쪽 정렬할 열 번호."""
    grid = ''.join(f'<w:gridCol w:w="{w}"/>' for w in widths)
    out = [f'<w:tbl><w:tblPr><w:tblW w:w="{sum(widths)}" w:type="dxa"/>'
           '<w:tblBorders>' + ''.join(f'<w:{e} w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
                                      for e in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV')) + '</w:tblBorders>'
           '<w:tblLayout w:type="fixed"/><w:tblCellMar><w:top w:w="60" w:type="dxa"/><w:left w:w="100" w:type="dxa"/>'
           '<w:bottom w:w="60" w:type="dxa"/><w:right w:w="100" w:type="dxa"/></w:tblCellMar></w:tblPr>'
           f'<w:tblGrid>{grid}</w:tblGrid>']
    for r, row in enumerate(rows):
        head = header and r == 0
        trpr = '<w:trPr><w:cantSplit/>' + ('<w:tblHeader/>' if head else '') + '</w:trPr>'
        cells = ''.join(cell(t, widths[c], head=head, shade='F0FDFA' if (first_col_bold and c == 0 and not head) else None,
                             bold=first_col_bold and c == 0, jc='right' if (c in num_cols and not head) else ('center' if head else None))
                        for c, t in enumerate(row))
        out.append(f'<w:tr>{trpr}{cells}</w:tr>')
    out.append('</w:tbl>')
    return ''.join(out) + para('', after=120)


STYLES = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:eastAsia="Malgun Gothic" w:cs="Arial"/><w:sz w:val="21"/><w:szCs w:val="21"/><w:lang w:val="ko-KR" w:eastAsia="ko-KR"/></w:rPr></w:rPrDefault>
<w:pPrDefault><w:pPr><w:spacing w:after="100" w:line="300" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>
<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:after="60"/></w:pPr><w:rPr><w:b/><w:color w:val="{TEAL}"/><w:sz w:val="44"/><w:szCs w:val="44"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:pageBreakBefore/><w:spacing w:before="0" w:after="160"/><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:b/><w:color w:val="{TEAL}"/><w:sz w:val="32"/><w:szCs w:val="32"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="240" w:after="100"/><w:outlineLvl w:val="1"/></w:pPr><w:rPr><w:b/><w:sz w:val="26"/><w:szCs w:val="26"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Note"><w:name w:val="Note"/><w:basedOn w:val="Normal"/><w:rPr><w:i/><w:color w:val="64748B"/><w:sz w:val="19"/><w:szCs w:val="19"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Warn"><w:name w:val="Warn"/><w:basedOn w:val="Normal"/><w:pPr><w:pBdr><w:top w:val="single" w:sz="6" w:space="4" w:color="F59E0B"/><w:left w:val="single" w:sz="6" w:space="4" w:color="F59E0B"/><w:bottom w:val="single" w:sz="6" w:space="4" w:color="F59E0B"/><w:right w:val="single" w:sz="6" w:space="4" w:color="F59E0B"/></w:pBdr><w:shd w:val="clear" w:color="auto" w:fill="FEF3C7"/></w:pPr><w:rPr><w:color w:val="78350F"/></w:rPr></w:style>
</w:styles>'''


def build(src, out):
    import io, contextlib
    with contextlib.redirect_stdout(io.StringIO()):
        mr.main(src, os.devnull)          # 집계·분석 문장을 report.html 과 똑같이 계산
    R = mr.RESULT
    N = R['N']
    rows = mr.load(src)
    hdr, data = rows[0], rows[1:]
    COLS = 'BCDEFGHIJKLMNO'
    col = {i: [r.get(c, '').strip() for r in data] for i, c in enumerate(COLS, 1)}
    label = lambda x: x[:x.index(' (')] if ' (' in x else x

    body = [para('비가 오는 제주엔 설문 리포트', 'Title'),
            para(run('비 오는 날 제주 여행 코스 추천 서비스에 대한 설문 결과 · 응답자 %d명 · 14문항' % N, color='64748B')),
            para(run('시험용 가상 데이터입니다. ', b=True) + run('Apps Script로 만든 가상 응답 50건을 바탕으로 한 화면 확인용이며, 실제 설문 결과로 사용하거나 보고하지 마세요.'), 'Warn')]

    # ---- 1. 인사이트 ----
    body.append(para('1. 핵심 인사이트 5가지', 'Heading1'))
    body.append(para('응답 %d명 기준 · 표본이 작고 가상 데이터라 방향을 잡는 참고용입니다.' % N, 'Note'))
    body.append(table([['#', '인사이트', '근거 (숫자)', '앱 반영']] +
                      [[str(k), t, e, a] for k, (t, e, a) in enumerate(R['insights'], 1)],
                      [500, 2300, 3700, 3138]))

    # ---- 2. 대표 그룹 ----
    body.append(para('2. 응답자 대표 그룹 %d개' % len(R['groups']), 'Heading1'))
    body.append(para('동행 유형(Q3)이 비슷한 응답자끼리 묶었습니다. 가족은 아이 동반과 어른만을 합쳤습니다. 설문에 이동 수단 문항이 없어 '
                     '이동 수단 대신 이동 가능 범위(Q8)와 정보 찾는 방법(Q9)을 보여 줍니다. 그룹당 5~15명이라 경향만 참고하세요.', 'Note'))
    body.append(table([['그룹', '인원', '비율']] + [[g['name'], f'{g["n"]}명', g['pct']] for g in R['groups']],
                      [5638, 2000, 2000], num_cols=(1, 2)))
    for g in R['groups']:
        body.append(para(f'{g["name"]} ({g["n"]}명 · {g["pct"]})', 'Heading2'))
        body.append(table([['항목', '내용']] + [list(r) for r in g['rows']], [2200, 7438], first_col_bold=True))

    # ---- 3. 페르소나 ----
    body.append(para('3. 페르소나 %d명' % len(R['groups']), 'Heading1'))
    body.append(para('대표 그룹의 응답 경향을 한 사람으로 풀어 쓴 가상의 인물입니다. 이름과 직업은 설명을 위해 붙인 것이며 실제 응답자가 아닙니다.', 'Note'))
    PERSONA = {
        0: ('수빈', '20대 후반, 연인과 제주 여행', '걷는 시간이 짧고 분위기 좋은 실내 데이트를 짜고 싶은 사람'),
        1: ('도현', '30대, 혼자 제주 여행', '조용히 쉬면서 혼자 즐길 곳을 직접 찾아보는 사람'),
        2: ('하린', '20대, 친구들과 제주 여행', '단톡방에서 바로 같이 보고 정할 코스가 필요한 사람'),
        3: ('지훈', '30대 후반, 아이와 가족 여행', '비 오는 날에도 아이와 이동 부담 없이 다닐 곳이 필요한 사람'),
    }
    APP = {0: '동선이 짧은 데이트 코스를 만들고 카카오톡 공유를 기본으로 둔다',
           1: '혼자 이용하기 좋은 곳(1인 식사·조용한 카페) 표시와 웹 화면 중심의 결과를 둔다',
           2: '단톡방에 바로 공유되는 링크와 이미지 저장을 기본으로 둔다',
           3: '유모차 이동·아이 일정을 고려한 한 권역 코스와 비를 덜 맞는 이동 표시를 둔다'}
    for k, g in enumerate(R['groups']):
        nm, who, one = PERSONA[k]
        body.append(para(f'{nm} · {who}', 'Heading2'))
        body.append(para(run(one, i=True)))
        body.append(table([
            ['항목', '내용'],
            ['기본 정보', f'{g["rows"][0][1]} 중심 · 연령 {g["rows"][1][1]} · 최근 2년 제주 여행 {g["exp"]}'],
            ['여행 스타일', f'이동은 {g["move_top"]} · 정보는 {g["how_top"]}에서 찾음 · 비 오는 날 {" · ".join(g["seek"])}을(를) 주로 찾아봄'],
            ['비 오는 날 불편', ' · '.join(g['pain'])],
            ['서비스에 바라는 것', g['want']],
            ['한마디', f'“{g["quote"]}”' if g['quote'] else '(자유 의견 없음)'],
            ['앱 반영', APP[k]],
            ['대표 그룹 비율', f'{g["n"]}명 ({g["pct"]})'],
        ], [2200, 7438], first_col_bold=True))

    # ---- 4. 문항별 분석 ----
    body.append(para('4. 문항별 분석 결과', 'Heading1'))
    body.append(para('비율은 응답자 %d명 기준(Q5는 계획을 바꾼 적 있는 응답자 기준)이며 반올림하여 합계가 100%%와 다를 수 있습니다. 복수 선택 문항은 합이 100%%를 넘을 수 있습니다.' % N, 'Note'))
    for i in range(1, 14):
        vals = col[i]
        if i == 5:
            vals = [v for v, a in zip(vals, col[4]) if a != '없음']
        c = collections.Counter()
        for v in vals:
            for x in ([s.strip() for s in v.split(', ')] if i in MULTI else [v]):
                if x:
                    c[label(x)] += 1
        base = len(vals)
        items = [(l, c.get(l, 0)) for l in ORD[i]] if i in ORD else c.most_common()
        body.append(para(f'Q{i}. {R["title"](i)}', 'Heading2'))
        note = R['notes'].get(i)
        if note:
            body.append(para(note, 'Note', keep=True))
        body.append(table([['선택지', '응답자 수', '비율']] + [[l, f'{n}명', f'{round(n / base * 100)}%'] for l, n in items]
                          + [['기준 응답자 수', f'{base}명', '']], [5638, 2000, 2000], num_cols=(1, 2)))
        body.append(para(run('분석 ', b=True, color=TEAL) + run(R['analysis'][i])))
    body.append(para('Q14. %s' % R['title'](14), 'Heading2'))
    body.append(para('작성한 %d명의 의견을 비슷한 내용끼리 묶었습니다. 미작성 %d명(선택 문항)은 제외했습니다.' % (R['written'], N - R['written']), 'Note', keep=True))
    trows = [['주제', '건수', '비율', '답변 예시']]
    for name, n in R['themes']:
        ex = '\n'.join(f'“{t}”' + (f' ×{v}' if v > 1 else '') for t, v in R['theme_examples'][name])
        trows.append([name, f'{n}건', f'{round(n / R["written"] * 100)}%', ex])
    body.append(table(trows, [2300, 900, 900, 5538], num_cols=(1, 2)))
    body.append(para(run('분석 ', b=True, color=TEAL) + run(R['analysis'][14])))

    sect = ('<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" '
            'w:header="567" w:footer="567" w:gutter="0"/></w:sectPr>')
    # 첫 장의 제목 다음 Heading1 이 모두 새 쪽에서 시작하지만, 첫 Heading1 은 표지 바로 아래에 붙여 둔다
    document = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
                + ''.join(body).replace('<w:pStyle w:val="Heading1"/>', '<w:pStyle w:val="Heading1"/><w:pageBreakBefore w:val="0"/>', 1)
                + sect + '</w:body></w:document>')
    files = {
        '[Content_Types].xml': '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>',
        '_rels/.rels': '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>',
        'word/_rels/document.xml.rels': '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>',
        'word/styles.xml': STYLES,
        'word/document.xml': document,
    }
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', files.pop('[Content_Types].xml'))
        for k, v in files.items():
            z.writestr(k, v)
    print('written', out)


if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
