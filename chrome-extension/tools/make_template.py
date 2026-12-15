#!/usr/bin/env python3
"""엑셀 양식(templates/survey-template.xlsx)을 만드는 스크립트.

외부 라이브러리 없이 파이썬 기본 기능(zipfile)만으로 .xlsx 를 직접 만듭니다.
양식의 칸 구성을 바꾸면 excel.js 의 읽기 규칙도 함께 바꿔야 합니다.

실행:  python3 chrome-extension/tools/make_template.py
"""
import os
import zipfile
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'templates', 'survey-template.xlsx')

MAX_CHOICES = 10          # 선택지1 ~ 선택지10
LAST_ROW = 61             # 문항 시트에서 입력·드롭다운을 적용할 마지막 줄 (60문항)

TITLE = '제주 여행 불편 사항 설문지'
DESCRIPTION = ('제주를 여행하는 분들이 어떤 불편을 겪는지 알아보기 위한 설문입니다. '
               '총 9문항이며 3분 정도 걸립니다. 응답은 앱 기획 참고용으로만 사용합니다.')

# (질문, 유형, 필수, [선택지...]) — docs/설문지.md 의 9문항을 예시로 넣어 둠
SAMPLE = [
    ('연령대가 어떻게 되시나요?', '객관식', '예',
     ['10대 이하', '20대', '30대', '40대', '50대', '60대 이상']),
    ('누구와 함께 여행하셨나요? (가장 최근 제주 여행 기준)', '객관식', '예',
     ['혼자', '친구', '연인·부부', '아이를 동반한 가족', '부모님 등 어르신을 동반한 가족', '기타']),
    ('제주에서 이동할 때 주로 어떤 교통수단을 이용하셨나요?', '객관식', '예',
     ['렌터카', '시내·시외버스', '택시', '자전거·전동 킥보드', '도보', '기타']),
    ('여행 중 가장 불편했던 부분은 무엇인가요? (하나만 선택)', '객관식', '예',
     ['교통·이동 (버스 배차 간격, 주차 등)', '숙소 (예약, 위치, 가격 등)', '식당 (대기, 정보 부족, 가격 등)',
      '관광지 정보 (운영 시간, 혼잡도 등)', '날씨 변화 (비, 바람, 안개 등)', '언어·의사소통', '불편한 점이 없었다']),
    ('일정을 짜거나 정보를 찾을 때 가장 어려운 점은 무엇인가요?', '객관식', '예',
     ['정보가 너무 많아 고르기 어렵다', '후기를 믿기 어렵다', '장소 간 거리·이동 시간을 가늠하기 어렵다',
      '현지 운영 정보(휴무, 대기 등)가 부정확하다', '여러 앱을 오가야 해서 번거롭다', '특별히 어려운 점이 없다']),
    ('비가 오거나 바람이 센 날, 일정을 바꾸는 데 얼마나 불편하셨나요?', '객관식', '예',
     ['매우 불편했다', '약간 불편했다', '보통이다', '불편하지 않았다', '날씨 때문에 일정을 바꾼 적이 없다']),
    ('여행 중 정보를 찾을 때 주로 사용한 방법은 무엇인가요? (복수 선택 가능)', '체크박스', '예',
     ['지도 앱', '검색 포털', 'SNS (인스타그램, 유튜브 등)', '블로그·커뮤니티 후기', '여행 전문 앱', '지인 추천',
      '현지 안내소·간판']),
    ('제주 여행에 도움이 되는 앱이 있다면 가장 필요한 기능은 무엇인가요?', '객관식', '예',
     ['날씨에 맞춘 일정 추천', '실시간 혼잡도·대기 정보', '버스·택시 등 이동 경로 안내', '주변 맛집·카페 추천',
      '일정 자동 짜기', '현지인 추천 숨은 장소', '기타']),
    ('제주 여행 중 겪은 가장 큰 불편이나, 앱이 있었다면 해결해 주었으면 하는 점을 자유롭게 적어 주세요.', '주관식', '아니오', []),
]

HOWTO = [
    ('설문지 → 구글폼 엑셀 양식 사용 방법', 'title'),
    ('', None),
    ('1. [설정] 시트에 설문지 제목과 설명을 적습니다.', None),
    ('2. [문항] 시트에 질문을 한 줄에 하나씩 적습니다. 예시 9문항이 들어 있으니 지우고 새로 적거나 고쳐 쓰세요.', None),
    ('     · 질문: 질문 문장만 적으면 됩니다. 앞의 "Q1." 번호는 확장 프로그램이 자동으로 붙입니다.', None),
    ('     · 유형: 목록에서 고릅니다.  객관식(하나만 선택) / 체크박스(여러 개 선택) / 주관식(자유롭게 글쓰기)', None),
    ('     · 필수: 목록에서 고릅니다.  예 / 아니오  (비워 두면 주관식은 아니오, 나머지는 예)', None),
    ('     · 선택지1~선택지10: 객관식·체크박스일 때 보기를 칸마다 하나씩 적습니다. 주관식은 비워 둡니다.', None),
    ('3. 파일을 저장합니다 (.xlsx 형식 그대로).', None),
    ('4. 구글폼 편집 화면에서 확장 프로그램을 열고, 저장한 엑셀 파일을 올립니다.', None),
    ('', None),
    ('주의', 'bold'),
    ('     · 시트 이름([설정], [문항])과 첫 줄의 제목 칸(질문, 유형, 필수, 선택지1…)은 바꾸지 마세요.', None),
    ('     · 질문은 최대 60개, 선택지는 질문당 최대 10개까지 적을 수 있습니다.', None),
    ('     · 객관식·체크박스는 선택지가 2개 이상 있어야 합니다.', None),
]

# ---------- 작은 도우미 ----------
def col_letter(n):          # 1 -> A
    s = ''
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def cell(ref, value, style=0):
    if value is None or value == '':
        return f'<c r="{ref}" s="{style}"/>'
    if isinstance(value, (int, float)):
        return f'<c r="{ref}" s="{style}"><v>{value}</v></c>'
    return (f'<c r="{ref}" s="{style}" t="inlineStr"><is>'
            f'<t xml:space="preserve">{escape(str(value))}</t></is></c>')


def row(r, cells, height=None):
    ht = f' ht="{height}" customHeight="1"' if height else ''
    return f'<row r="{r}"{ht}>' + ''.join(cells) + '</row>'


def worksheet(rows_xml, cols, freeze=False, validations='', tab_selected=False):
    cols_xml = '<cols>' + ''.join(
        f'<col min="{i}" max="{i}" width="{w}" customWidth="1"/>' for i, w in cols) + '</cols>'
    pane = ('<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>'
            '<selection pane="bottomLeft" activeCell="A2" sqref="A2"/>') if freeze else ''
    sel = ' tabSelected="1"' if tab_selected else ''
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            f'<sheetViews><sheetView workbookViewId="0"{sel}>{pane}</sheetView></sheetViews>'
            '<sheetFormatPr defaultRowHeight="18"/>'
            f'{cols_xml}<sheetData>{"".join(rows_xml)}</sheetData>{validations}'
            '<pageMargins left="0.7" right="0.7" top="0.75" bottom="0.75" header="0.3" footer="0.3"/>'
            '</worksheet>')


# 스타일 번호
S_DEFAULT, S_HEADER, S_BODY, S_TITLE, S_BOLD, S_LABEL = 0, 1, 2, 3, 4, 5

STYLES = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
<fonts count="4">
<font><sz val="11"/><name val="Malgun Gothic"/></font>
<font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Malgun Gothic"/></font>
<font><b/><sz val="14"/><color rgb="FF0F5C6E"/><name val="Malgun Gothic"/></font>
<font><b/><sz val="11"/><name val="Malgun Gothic"/></font>
</fonts>
<fills count="4">
<fill><patternFill patternType="none"/></fill>
<fill><patternFill patternType="gray125"/></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FF1F8A9E"/><bgColor indexed="64"/></patternFill></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FFD9F0F1"/><bgColor indexed="64"/></patternFill></fill>
</fills>
<borders count="2">
<border><left/><right/><top/><bottom/><diagonal/></border>
<border><left style="thin"><color rgb="FFB9B3A0"/></left><right style="thin"><color rgb="FFB9B3A0"/></right><top style="thin"><color rgb="FFB9B3A0"/></top><bottom style="thin"><color rgb="FFB9B3A0"/></bottom><diagonal/></border>
</borders>
<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
<cellXfs count="6">
<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>
<xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="center" vertical="center" wrapText="1"/></xf>
<xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf>
<xf numFmtId="0" fontId="2" fillId="0" borderId="0" xfId="0" applyFont="1"/>
<xf numFmtId="0" fontId="3" fillId="0" borderId="0" xfId="0" applyFont="1"/>
<xf numFmtId="0" fontId="3" fillId="3" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf>
</cellXfs>
<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>
</styleSheet>'''


def sheet_howto():
    rows = []
    for i, (text, kind) in enumerate(HOWTO, start=1):
        style = S_TITLE if kind == 'title' else S_BOLD if kind == 'bold' else S_DEFAULT
        rows.append(row(i, [cell(f'A{i}', text, style)]))
    return worksheet(rows, [(1, 110)], tab_selected=True)


def sheet_settings():
    rows = [
        row(1, [cell('A1', '항목', S_HEADER), cell('B1', '내용', S_HEADER)], 24),
        row(2, [cell('A2', '설문지 제목', S_LABEL), cell('B2', TITLE, S_BODY)], 24),
        row(3, [cell('A3', '설문지 설명', S_LABEL), cell('B3', DESCRIPTION, S_BODY)], 64),
    ]
    return worksheet(rows, [(1, 16), (2, 90)])


def sheet_questions():
    headers = ['번호', '질문', '유형', '필수'] + [f'선택지{i}' for i in range(1, MAX_CHOICES + 1)]
    rows = [row(1, [cell(f'{col_letter(i)}1', h, S_HEADER) for i, h in enumerate(headers, start=1)], 26)]
    for n in range(1, LAST_ROW):
        r = n + 1
        q = SAMPLE[n - 1] if n <= len(SAMPLE) else None
        cells = [cell(f'A{r}', n, S_BODY)]
        if q:
            title, typ, req, choices = q
            cells += [cell(f'B{r}', title, S_BODY), cell(f'C{r}', typ, S_BODY), cell(f'D{r}', req, S_BODY)]
            for i in range(MAX_CHOICES):
                cells.append(cell(f'{col_letter(5 + i)}{r}', choices[i] if i < len(choices) else '', S_BODY))
        else:
            for i in range(3 + MAX_CHOICES):
                cells.append(cell(f'{col_letter(2 + i)}{r}', '', S_BODY))
        rows.append(row(r, cells))
    validations = (
        '<dataValidations count="2">'
        f'<dataValidation type="list" allowBlank="1" showErrorMessage="1" errorTitle="유형" '
        f'error="객관식, 체크박스, 주관식 중에서 골라 주세요." sqref="C2:C{LAST_ROW}">'
        '<formula1>"객관식,체크박스,주관식"</formula1></dataValidation>'
        f'<dataValidation type="list" allowBlank="1" showErrorMessage="1" errorTitle="필수" '
        f'error="예 또는 아니오 중에서 골라 주세요." sqref="D2:D{LAST_ROW}">'
        '<formula1>"예,아니오"</formula1></dataValidation>'
        '</dataValidations>')
    cols = [(1, 7), (2, 58), (3, 12), (4, 8)] + [(5 + i, 22) for i in range(MAX_CHOICES)]
    return worksheet(rows, cols, freeze=True, validations=validations)


def main():
    sheets = [('사용방법', sheet_howto()), ('설정', sheet_settings()), ('문항', sheet_questions())]

    content_types = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                     '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                     '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                     '<Default Extension="xml" ContentType="application/xml"/>'
                     '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
                     '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
                     + ''.join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
                               for i in range(1, len(sheets) + 1))
                     + '</Types>')
    root_rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                 '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                 '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
                 '</Relationships>')
    workbook = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                '<bookViews><workbookView activeTab="0"/></bookViews><sheets>'
                + ''.join(f'<sheet name="{escape(name)}" sheetId="{i}" r:id="rId{i}"/>'
                          for i, (name, _) in enumerate(sheets, start=1))
                + '</sheets></workbook>')
    wb_rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
               '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
               + ''.join(f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>'
                         for i in range(1, len(sheets) + 1))
               + f'<Relationship Id="rId{len(sheets) + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
               '</Relationships>')

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', content_types)
        z.writestr('_rels/.rels', root_rels)
        z.writestr('xl/workbook.xml', workbook)
        z.writestr('xl/_rels/workbook.xml.rels', wb_rels)
        z.writestr('xl/styles.xml', STYLES)
        for i, (_, xml) in enumerate(sheets, start=1):
            z.writestr(f'xl/worksheets/sheet{i}.xml', xml)
    print('만들었습니다:', os.path.normpath(OUT), os.path.getsize(OUT), 'bytes')


if __name__ == '__main__':
    main()
