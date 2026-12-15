#!/usr/bin/env python3
"""설문지 마크다운(.md)을 엑셀 양식(.xlsx)으로 바꿉니다.

실행:  python3 chrome-extension/tools/md_to_xlsx.py docs/설문지.md docs/설문지.xlsx
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_template as mt


def parse(text):
    title, desc, qs, cur = '', [], [], None
    state = 'head'
    for line in text.splitlines():
        t = line.strip()
        if state == 'head':
            if t.startswith('# ') and not title:
                title = t[2:].strip()
            elif t == '---' or t.startswith('##'):
                state = 'body'
            elif t and title:
                desc.append(t)
        if state == 'body' or t.startswith('**'):
            m = re.match(r'^\*\*(.+)\*\*$', t)
            if m:
                state = 'body'
                q = re.sub(r'^[Qq]?\s*\d+\s*[.)]\s*', '', m.group(1)).strip()  # 번호 제거
                cur = [q, []]
                qs.append(cur)
            elif cur and (m := re.match(r'^- \[[ xX]\]\s*(.+)$', t)):
                cur[1].append(m.group(1).strip())
    out = []
    for q, ch in qs:
        typ = '주관식' if not ch else '체크박스' if re.search(r'복수\s*선택', q) else '객관식'
        out.append((q, typ, '아니오' if typ == '주관식' else '예', ch))
    return title, ' '.join(desc), out


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    title, desc, qs = parse(open(sys.argv[1], encoding='utf-8').read())
    mt.TITLE, mt.DESCRIPTION, mt.SAMPLE, mt.OUT = title, desc, qs, os.path.abspath(sys.argv[2])
    mt.main()
