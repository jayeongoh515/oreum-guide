#!/usr/bin/env python3
"""docs/설문결과.xlsx -> report.xlsx (문항별 시트 + 표와 연결된 차트, 표준 라이브러리만 사용)
사용: python3 tools/make_report_xlsx.py docs/설문결과.xlsx report.xlsx
시트마다 [집계 표 + 차트]가 있고, 차트는 표의 셀을 참조하므로 숫자를 고치면 차트도 바뀝니다."""
import sys, re, zipfile, collections, os
from xml.sax.saxutils import escape as xe

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_report as mr

ORD = {
    1: ['10대', '20대', '30대', '40대', '50대 이상'],
    2: ['2회 이상', '1회', '없지만 6개월 내 계획 있음', '없음'],
    4: ['여러 번', '한 번', '없음'],
    8: ['같은 지역만', '인접 지역까지', '상관없음'],
    10: ['1점', '2점', '3점', '4점', '5점'],
    13: ['1점', '2점', '3점', '4점', '5점'],
}
KIND = {1: 'col', 2: 'donut', 3: 'bar', 4: 'donut', 5: 'bar', 6: 'bar', 7: 'bar', 8: 'donut', 9: 'bar',
        10: 'col', 11: 'bar', 12: 'donut', 13: 'col', 14: 'bar'}
MULTI = {5, 6, 7, 9}
SHORT = {1: '연령대', 2: '여행 경험', 3: '동행', 4: '날씨로 계획 변경', 5: '그때 날씨', 6: '불편한 점', 7: '찾아보는 것',
         8: '최대 이동시간', 9: '정보 찾는 방법', 10: '코스 유용도', 11: '마음에 든 점', 12: '결과 받는 방식',
         13: '이용 의향', 14: '자유 의견'}

# 스타일 번호 (styles.xml 의 cellXfs 순서)
S_TITLE, S_HEAD, S_NOTE, S_BOLD, S_TXT, S_INT, S_PCT, S_EDIT, S_BASE, S_WRAP = 1, 2, 3, 4, 5, 6, 7, 8, 9, 10


def col_letter(i):  # 0 -> A
    return chr(ord('A') + i)


class Sheet:
    def __init__(self, name):
        self.name, self.cells, self.widths = name, {}, {}
        self.chart = None

    def put(self, ref, v, style=0, formula=None):
        self.cells[ref] = (v, style, formula)

    def xml(self, has_drawing):
        rows = collections.defaultdict(list)
        for ref, c in self.cells.items():
            m = re.match(r'([A-Z]+)(\d+)', ref)
            rows[int(m.group(2))].append((m.group(1), ref, c))
        out = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
               '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
               'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">',
               '<sheetViews><sheetView workbookViewId="0" showGridLines="0"/></sheetViews>',
               '<sheetFormatPr defaultRowHeight="18"/>']
        if self.widths:
            out.append('<cols>' + ''.join(f'<col min="{k + 1}" max="{k + 1}" width="{w}" customWidth="1"/>'
                                          for k, w in sorted(self.widths.items())) + '</cols>')
        out.append('<sheetData>')
        for r in sorted(rows):
            out.append(f'<row r="{r}">')
            for _, ref, (v, st, f) in sorted(rows[r], key=lambda x: (len(x[0]), x[0])):
                if f is not None:
                    out.append(f'<c r="{ref}" s="{st}"><f>{xe(f)}</f><v>{v}</v></c>')
                elif isinstance(v, (int, float)):
                    out.append(f'<c r="{ref}" s="{st}"><v>{v}</v></c>')
                else:
                    out.append(f'<c r="{ref}" s="{st}" t="inlineStr"><is><t xml:space="preserve">{xe(str(v))}</t></is></c>')
            out.append('</row>')
        out.append('</sheetData>')
        if has_drawing:
            out.append('<drawing r:id="rId1"/>')
        out.append('</worksheet>')
        return ''.join(out)


def q(name):
    return "'" + name.replace("'", "''") + "'"


def chart_xml(kind, sheet, title, r1, r2, cats, vals, head=None):
    """kind: bar|col|donut. 계열 이름은 B4, 항목은 A{r1}:A{r2}, 값은 B{r1}:B{r2} 를 참조."""
    sn = q(sheet)
    cat = (f'<c:cat><c:strRef><c:f>{sn}!$A${r1}:$A${r2}</c:f><c:strCache><c:ptCount val="{len(cats)}"/>'
           + ''.join(f'<c:pt idx="{i}"><c:v>{xe(c)}</c:v></c:pt>' for i, c in enumerate(cats))
           + '</c:strCache></c:strRef></c:cat>')
    val = (f'<c:val><c:numRef><c:f>{sn}!$B${r1}:$B${r2}</c:f><c:numCache><c:formatCode>General</c:formatCode>'
           f'<c:ptCount val="{len(vals)}"/>' + ''.join(f'<c:pt idx="{i}"><c:v>{v}</c:v></c:pt>' for i, v in enumerate(vals))
           + '</c:numCache></c:numRef></c:val>')
    tx = (f'<c:tx><c:strRef><c:f>{sn}!$B$4</c:f><c:strCache><c:ptCount val="1"/><c:pt idx="0"><c:v>'
          f'{xe(head or HEAD_N)}</c:v></c:pt></c:strCache></c:strRef></c:tx>')
    flags = '<c:showLegendKey val="0"/><c:showVal val="{v}"/><c:showCatName val="0"/><c:showSerName val="0"/><c:showPercent val="{p}"/><c:showBubbleSize val="0"/>'
    ttl = (f'<c:title><c:tx><c:rich><a:bodyPr/><a:p><a:pPr><a:defRPr sz="1200" b="1"/></a:pPr><a:r>'
           f'<a:rPr lang="ko-KR" sz="1200" b="1"/><a:t>{xe(title)}</a:t></a:r></a:p></c:rich></c:tx><c:overlay val="0"/></c:title>'
           '<c:autoTitleDeleted val="0"/>')
    teal = '<c:spPr><a:solidFill><a:srgbClr val="0F766E"/></a:solidFill></c:spPr>'
    if kind == 'donut':
        plot = ('<c:doughnutChart><c:varyColors val="1"/><c:ser><c:idx val="0"/><c:order val="0"/>' + tx +
                '<c:dLbls><c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>' + flags.format(v=0, p=1) + '<c:showLeaderLines val="0"/></c:dLbls>'
                + cat + val + '</c:ser><c:firstSliceAng val="0"/><c:holeSize val="55"/></c:doughnutChart>')
        legend = '<c:legend><c:legendPos val="r"/><c:overlay val="0"/></c:legend>'
    else:
        horiz = kind == 'bar'
        plot = (f'<c:barChart><c:barDir val="{"bar" if horiz else "col"}"/><c:grouping val="clustered"/><c:varyColors val="0"/>'
                f'<c:ser><c:idx val="0"/><c:order val="0"/>{tx}{teal}<c:invertIfNegative val="0"/>'
                '<c:dLbls><c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>' + flags.format(v=1, p=0) + '</c:dLbls>'
                + cat + val + '</c:ser><c:gapWidth val="60"/><c:axId val="111"/><c:axId val="112"/></c:barChart>'
                f'<c:catAx><c:axId val="111"/><c:scaling><c:orientation val="{"maxMin" if horiz else "minMax"}"/></c:scaling>'
                f'<c:delete val="0"/><c:axPos val="{"l" if horiz else "b"}"/><c:numFmt formatCode="General" sourceLinked="0"/>'
                '<c:majorTickMark val="none"/><c:minorTickMark val="none"/><c:tickLblPos val="nextTo"/><c:crossAx val="112"/>'
                '<c:crosses val="autoZero"/><c:auto val="1"/><c:lblAlgn val="ctr"/><c:lblOffset val="100"/><c:noMultiLvlLbl val="0"/></c:catAx>'
                f'<c:valAx><c:axId val="112"/><c:scaling><c:orientation val="minMax"/></c:scaling><c:delete val="{1 if horiz else 0}"/>'
                f'<c:axPos val="{"b" if horiz else "l"}"/>' + ('' if horiz else '<c:majorGridlines/>') +
                '<c:numFmt formatCode="General" sourceLinked="0"/><c:majorTickMark val="none"/><c:minorTickMark val="none"/>'
                '<c:tickLblPos val="nextTo"/><c:crossAx val="111"/><c:crosses val="autoZero"/><c:crossBetween val="between"/></c:valAx>')
        legend = ''
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<c:chartSpace xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" '
            'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<c:roundedCorners val="0"/><c:chart>' + ttl + '<c:plotArea><c:layout/>' + plot + '</c:plotArea>' + legend +
            '<c:plotVisOnly val="1"/><c:dispBlanksAs val="gap"/></c:chart></c:chartSpace>')


HEAD_N = '응답자 수'

STYLES = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
<numFmts count="1"><numFmt numFmtId="164" formatCode="0.0%"/></numFmts>
<fonts count="5">
<font><sz val="11"/><name val="Arial"/></font>
<font><b/><sz val="14"/><name val="Arial"/></font>
<font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Arial"/></font>
<font><i/><sz val="10"/><color rgb="FF64748B"/><name val="Arial"/></font>
<font><b/><sz val="11"/><name val="Arial"/></font>
</fonts>
<fills count="4"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FF0F766E"/><bgColor indexed="64"/></patternFill></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FFFFF9C4"/><bgColor indexed="64"/></patternFill></fill></fills>
<borders count="2"><border><left/><right/><top/><bottom/><diagonal/></border>
<border><left style="thin"><color rgb="FFCBD5E1"/></left><right style="thin"><color rgb="FFCBD5E1"/></right><top style="thin"><color rgb="FFCBD5E1"/></top><bottom style="thin"><color rgb="FFCBD5E1"/></bottom><diagonal/></border></borders>
<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
<cellXfs count="11">
<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>
<xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyFont="1"/>
<xf numFmtId="0" fontId="2" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="center"/></xf>
<xf numFmtId="0" fontId="3" fillId="0" borderId="0" xfId="0" applyFont="1"/>
<xf numFmtId="0" fontId="4" fillId="0" borderId="0" xfId="0" applyFont="1"/>
<xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1"/>
<xf numFmtId="1" fontId="0" fillId="0" borderId="1" xfId="0" applyNumberFormat="1" applyBorder="1"/>
<xf numFmtId="164" fontId="0" fillId="0" borderId="1" xfId="0" applyNumberFormat="1" applyBorder="1"/>
<xf numFmtId="1" fontId="0" fillId="3" borderId="1" xfId="0" applyNumberFormat="1" applyFill="1" applyBorder="1"/>
<xf numFmtId="1" fontId="4" fillId="3" borderId="1" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1"/>
<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf>
</cellXfs>
<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>
</styleSheet>'''


def build(src, out):
    rows = mr.load(src)
    hdr, data = rows[0], rows[1:]
    N = len(data)
    COLS = 'BCDEFGHIJKLMNO'
    col = {i: [r.get(c, '').strip() for r in data] for i, c in enumerate(COLS, 1)}
    title = {i: re.sub(r'^Q\d+\.\s*', '', hdr[c]) for i, c in enumerate(COLS, 1)}

    sheets, charts = [], []

    # ----- 안내 시트 -----
    info = Sheet('안내')
    info.widths = {0: 100}
    info.put('A1', '비가 오는 제주엔 설문 - 문항별 집계', S_TITLE)
    lines = [
        ('※ 시험용 가상 데이터입니다. Apps Script로 만든 가상 응답 50건이며 실제 설문 결과가 아닙니다. 실제 결과처럼 사용하거나 보고하지 마세요.', S_BOLD),
        ('', 0),
        ('사용 방법', S_BOLD),
        ('· 문항마다 시트가 있고, 시트 왼쪽에 집계 표, 오른쪽에 그 표와 연결된 차트가 있습니다.', S_WRAP),
        ('· 노란 칸(응답자 수)의 숫자를 고치면 같은 줄의 비율과 차트가 바로 바뀝니다. 비율은 수식입니다.', S_WRAP),
        ('· 단일 선택 문항의 기준(비율의 분모)은 응답자 수의 합계로 자동 계산됩니다.', S_WRAP),
        ('· 복수 선택 문항(Q5~Q7, Q9)의 기준은 응답자 수이며 노란 칸이라 직접 고칠 수 있습니다. 한 사람이 여러 개를 고를 수 있어 응답자 수의 합이 기준보다 클 수 있습니다.', S_WRAP),
        ('· Q5는 날씨 때문에 계획을 바꾼 적 있는 응답자만 집계했습니다.', S_WRAP),
        ('· Q14(자유 의견)는 비슷한 내용끼리 묶은 주제별 건수이며, 묶음별 답변 예시가 표 아래에 있습니다.', S_WRAP),
        ('', 0),
        ('시트 목록', S_BOLD),
    ]
    for k, (t, st) in enumerate(lines):
        info.put(f'A{k + 2}', t, st)
    r = len(lines) + 2
    # 각 시트 이름은 아래에서 확정되므로 나중에 채운다
    info_list_row = r
    sheets.append(info)

    def count(i):
        c = collections.Counter()
        vals = col[i]
        if i == 5:
            vals = [v for v, a in zip(vals, col[4]) if a != '없음']
        for v in vals:
            for x in ([s.strip() for s in v.split(', ')] if i in MULTI else [v]):
                if x:
                    c[mr_label(x)] += 1
        return c, len(vals)

    def mr_label(x):  # '5점 (매우)' -> '5점'
        return x[:x.index(' (')] if ' (' in x else x

    for i in range(1, 14):
        name = f'Q{i} {SHORT[i]}'
        sh = Sheet(name)
        sh.widths = {0: 30, 1: 14, 2: 10, 3: 3}
        c, base = count(i)
        items = [(l, c.get(l, 0)) for l in ORD[i]] if i in ORD else c.most_common()
        sh.put('A1', f'Q{i}. {title[i]}', S_TITLE)
        note = {5: '날씨 때문에 계획을 바꾼 적 있는 응답자만 집계 (복수 선택)', 6: '복수 선택(최대 2개)', 7: '복수 선택', 9: '복수 선택'}.get(i, '단일 선택')
        sh.put('A2', note + ' · 노란 칸을 고치면 비율과 차트가 바뀝니다', S_NOTE)
        sh.put('A4', '선택지', S_HEAD); sh.put('B4', HEAD_N, S_HEAD); sh.put('C4', '비율', S_HEAD)
        r1 = 5
        r2 = r1 + len(items) - 1
        base_row = r2 + 1
        for k, (l, n) in enumerate(items):
            rr = r1 + k
            sh.put(f'A{rr}', l, S_TXT)
            sh.put(f'B{rr}', n, S_EDIT)
            sh.put(f'C{rr}', round(n / base, 6) if base else 0, S_PCT, formula=f'IF($B${base_row}=0,0,B{rr}/$B${base_row})')
        if i in MULTI:
            sh.put(f'A{base_row}', '기준 응답자 수 (비율의 분모)', S_BOLD)
            sh.put(f'B{base_row}', base, S_BASE)
        else:
            sh.put(f'A{base_row}', '합계 (비율의 분모)', S_BOLD)
            sh.put(f'B{base_row}', sum(n for _, n in items), S_BASE, formula=f'SUM(B{r1}:B{r2})')
        sh.chart = (KIND[i], f'Q{i}. {title[i]}', r1, r2, [l for l, _ in items], [n for _, n in items])
        sheets.append(sh)

    # ----- Q14 -----
    name = f'Q14 {SHORT[14]}'
    sh = Sheet(name)
    sh.widths = {0: 36, 1: 60, 2: 10, 3: 3}
    texts = [t for t in col[14] if t]
    g = collections.defaultdict(collections.Counter)
    for t in texts:
        g[mr.theme_of(t)][t] += 1
    th = sorted(((k, sum(v.values())) for k, v in g.items()), key=lambda x: -x[1])
    sh.put('A1', f'Q14. {title[14]}', S_TITLE)
    sh.put('A2', f'비슷한 내용끼리 묶은 주제별 건수 (작성한 {len(texts)}명, 미작성 {N - len(texts)}명 제외) · 노란 칸을 고치면 비율과 차트가 바뀝니다', S_NOTE)
    sh.put('A4', '주제', S_HEAD); sh.put('B4', '건수', S_HEAD); sh.put('C4', '비율', S_HEAD)
    sh.widths = {0: 40, 1: 12, 2: 10, 3: 3}
    r1 = 5; r2 = r1 + len(th) - 1; base_row = r2 + 1
    for k, (t, n) in enumerate(th):
        rr = r1 + k
        sh.put(f'A{rr}', t, S_TXT); sh.put(f'B{rr}', n, S_EDIT)
        sh.put(f'C{rr}', round(n / len(texts), 6), S_PCT, formula=f'IF($B${base_row}=0,0,B{rr}/$B${base_row})')
    sh.put(f'A{base_row}', '합계 (비율의 분모)', S_BOLD)
    sh.put(f'B{base_row}', len(texts), S_BASE, formula=f'SUM(B{r1}:B{r2})')
    ex_row = base_row + 3
    sh.put(f'A{ex_row - 1}', '묶음별 답변 예시', S_BOLD)
    sh.put(f'A{ex_row}', '주제', S_HEAD); sh.put(f'B{ex_row}', '답변', S_HEAD); sh.put(f'C{ex_row}', '횟수', S_HEAD)
    rr = ex_row + 1
    for t, _ in th:
        for text, n in g[t].most_common():
            sh.put(f'A{rr}', t, S_TXT); sh.put(f'B{rr}', text, S_TXT); sh.put(f'C{rr}', n, S_INT)
            rr += 1
    sh.widths = {0: 40, 1: 70, 2: 10, 3: 3}
    sh.chart = ('bar', f'Q14. {title[14]} (주제별 건수)', r1, r2, [t for t, _ in th], [n for _, n in th])
    sheets.append(sh)

    # 안내 시트의 시트 목록
    for k, sh in enumerate(sheets[1:]):
        info.put(f'A{info_list_row + k}', f'· {sh.name}', S_WRAP)

    # ---------- 패키징 ----------
    ct = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
          '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
          '<Default Extension="xml" ContentType="application/xml"/>',
          '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>',
          '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>']
    wb = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
          '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
          'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><bookViews><workbookView/></bookViews><sheets>']
    wbr = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
           '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">']
    files = {}
    n_chart = 0
    for k, sh in enumerate(sheets, 1):
        has = sh.chart is not None
        ct.append(f'<Override PartName="/xl/worksheets/sheet{k}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>')
        wb.append(f'<sheet name="{xe(sh.name)}" sheetId="{k}" r:id="rId{k}"/>')
        wbr.append(f'<Relationship Id="rId{k}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{k}.xml"/>')
        files[f'xl/worksheets/sheet{k}.xml'] = sh.xml(has)
        if has:
            n_chart += 1
            n = n_chart
            kind, ttl, r1, r2, cats, vals = sh.chart
            files[f'xl/charts/chart{n}.xml'] = chart_xml(kind, sh.name, ttl, r1, r2, cats, vals, '건수' if sh.name.startswith('Q14') else None)
            files[f'xl/worksheets/_rels/sheet{k}.xml.rels'] = (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                f'<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/drawing" Target="../drawings/drawing{n}.xml"/></Relationships>')
            files[f'xl/drawings/_rels/drawing{n}.xml.rels'] = (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                f'<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/chart" Target="../charts/chart{n}.xml"/></Relationships>')
            files[f'xl/drawings/drawing{n}.xml'] = (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<xdr:wsDr xmlns:xdr="http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing" '
                'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
                'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
                'xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart">'
                '<xdr:twoCellAnchor><xdr:from><xdr:col>4</xdr:col><xdr:colOff>0</xdr:colOff><xdr:row>2</xdr:row><xdr:rowOff>0</xdr:rowOff></xdr:from>'
                '<xdr:to><xdr:col>13</xdr:col><xdr:colOff>0</xdr:colOff><xdr:row>22</xdr:row><xdr:rowOff>0</xdr:rowOff></xdr:to>'
                f'<xdr:graphicFrame macro=""><xdr:nvGraphicFramePr><xdr:cNvPr id="2" name="차트 {n}"/><xdr:cNvGraphicFramePr/></xdr:nvGraphicFramePr>'
                '<xdr:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/></xdr:xfrm><a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/chart">'
                f'<c:chart r:id="rId1"/></a:graphicData></a:graphic></xdr:graphicFrame><xdr:clientData/></xdr:twoCellAnchor></xdr:wsDr>')
            ct.append(f'<Override PartName="/xl/drawings/drawing{n}.xml" ContentType="application/vnd.openxmlformats-officedocument.drawing+xml"/>')
            ct.append(f'<Override PartName="/xl/charts/chart{n}.xml" ContentType="application/vnd.openxmlformats-officedocument.drawingml.chart+xml"/>')
    wbr.append(f'<Relationship Id="rId{len(sheets) + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>')
    wb.append('</sheets></workbook>')
    ct.append('</Types>')
    files['[Content_Types].xml'] = ''.join(ct)
    files['_rels/.rels'] = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
    files['xl/workbook.xml'] = ''.join(wb)
    files['xl/_rels/workbook.xml.rels'] = ''.join(wbr)
    files['xl/styles.xml'] = STYLES
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', files.pop('[Content_Types].xml'))
        for k, v in files.items():
            z.writestr(k, v)
    print('written', out, f'{len(sheets)} sheets, {n_chart} charts')


if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
