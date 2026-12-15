/**
 * 엑셀(.xlsx) 양식을 설문 데이터로 바꿉니다. (templates/survey-template.xlsx 형식)
 *
 * 외부 라이브러리 없이 브라우저 기본 기능만 사용합니다.
 *   - .xlsx 는 zip 파일이라서 직접 풀고 (DecompressionStream)
 *   - 안의 XML 을 DOMParser 로 읽습니다.
 *
 * 읽는 규칙 (칸 구성을 바꾸면 tools/make_template.py 도 함께 바꿀 것)
 *   [설정] 시트: A열 '설문지 제목' / '설문지 설명' 옆 B열 값
 *   [문항] 시트: 첫 줄(머리글)에 '질문', '유형', '필수', '선택지1'~ 이 있고, 그 아래 줄마다 질문 하나
 */
(function (root) {
  const MAX_QUESTIONS = 60;

  // ---------- zip 읽기 ----------
  function u16(v, o) { return v.getUint16(o, true); }
  function u32(v, o) { return v.getUint32(o, true); }

  function readZipDirectory(bytes) {
    const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    let eocd = -1;
    for (let i = bytes.length - 22; i >= Math.max(0, bytes.length - 22 - 65535); i--) {
      if (u32(view, i) === 0x06054b50) { eocd = i; break; }
    }
    if (eocd < 0) throw new Error('엑셀(.xlsx) 파일이 아니에요. 내려받은 양식을 .xlsx 로 저장했는지 확인해 주세요.');

    const count = u16(view, eocd + 10);
    let p = u32(view, eocd + 16);
    const decoder = new TextDecoder('utf-8');
    const entries = {};
    for (let n = 0; n < count; n++) {
      if (u32(view, p) !== 0x02014b50) throw new Error('엑셀 파일 구조를 읽지 못했어요.');
      const method = u16(view, p + 10);
      const csize = u32(view, p + 20);
      const nlen = u16(view, p + 28);
      const elen = u16(view, p + 30);
      const clen = u16(view, p + 32);
      const offset = u32(view, p + 42);
      const name = decoder.decode(bytes.subarray(p + 46, p + 46 + nlen));
      entries[name] = { method: method, csize: csize, offset: offset };
      p += 46 + nlen + elen + clen;
    }
    return { entries: entries, view: view };
  }

  async function inflateRaw(data) {
    const stream = new Blob([data]).stream().pipeThrough(new DecompressionStream('deflate-raw'));
    return new Uint8Array(await new Response(stream).arrayBuffer());
  }

  async function zipText(zip, bytes, name) {
    const e = zip.entries[name];
    if (!e) return null;
    const v = zip.view;
    if (u32(v, e.offset) !== 0x04034b50) throw new Error('엑셀 파일 구조를 읽지 못했어요.');
    const start = e.offset + 30 + u16(v, e.offset + 26) + u16(v, e.offset + 28);
    const raw = bytes.subarray(start, start + e.csize);
    const data = e.method === 0 ? raw : await inflateRaw(raw);
    return new TextDecoder('utf-8').decode(data);
  }

  // ---------- XML 도우미 ----------
  function xml(text) {
    const doc = new DOMParser().parseFromString(text, 'application/xml');
    if (doc.getElementsByTagName('parsererror').length) throw new Error('엑셀 안의 내용을 읽지 못했어요.');
    return doc;
  }
  const byTag = (node, name) => Array.from(node.getElementsByTagNameNS('*', name));

  // <si> / <is> 안의 글자 (서식이 섞여 있어도 이어 붙이고, 발음 표기(rPh)는 제외)
  function richText(node) {
    let s = '';
    for (const ch of Array.from(node.children)) {
      if (ch.localName === 't') s += ch.textContent;
      else if (ch.localName === 'r') {
        for (const t of Array.from(ch.children)) if (t.localName === 't') s += t.textContent;
      }
    }
    return s;
  }

  function colIndex(ref) {            // 'C5' -> 2
    const letters = ref.replace(/[^A-Z]/gi, '').toUpperCase();
    let n = 0;
    for (const ch of letters) n = n * 26 + (ch.charCodeAt(0) - 64);
    return n - 1;
  }
  function rowNumber(ref) { return parseInt(ref.replace(/\D/g, ''), 10); }

  // ---------- 통합 문서 읽기 ----------
  async function readWorkbook(arrayBuffer) {
    const bytes = new Uint8Array(arrayBuffer);
    const zip = readZipDirectory(bytes);

    const wbText = await zipText(zip, bytes, 'xl/workbook.xml');
    if (!wbText) throw new Error('엑셀(.xlsx) 파일이 아니에요.');
    const relsText = await zipText(zip, bytes, 'xl/_rels/workbook.xml.rels');
    const ssText = await zipText(zip, bytes, 'xl/sharedStrings.xml');

    const rels = {};
    if (relsText) {
      byTag(xml(relsText), 'Relationship').forEach(function (r) {
        rels[r.getAttribute('Id')] = r.getAttribute('Target');
      });
    }
    const shared = ssText ? byTag(xml(ssText), 'si').map(richText) : [];

    const sheets = [];
    for (const s of byTag(xml(wbText), 'sheet')) {
      const name = s.getAttribute('name') || '';
      const rid = s.getAttributeNS('http://schemas.openxmlformats.org/officeDocument/2006/relationships', 'id') ||
                  s.getAttribute('r:id');
      let target = rels[rid];
      if (!target) continue;
      target = target.replace(/^\//, '');
      const path = target.startsWith('xl/') ? target : 'xl/' + target;
      const text = await zipText(zip, bytes, path);
      if (!text) continue;

      const rows = [];                                    // rows[행번호-1][열번호] = 글자
      for (const c of byTag(xml(text), 'c')) {
        const ref = c.getAttribute('r');
        if (!ref) continue;
        const t = c.getAttribute('t');
        let value = '';
        if (t === 'inlineStr') {
          const is = byTag(c, 'is')[0];
          value = is ? richText(is) : '';
        } else {
          const v = byTag(c, 'v')[0];
          const raw = v ? v.textContent : '';
          if (t === 's') value = shared[parseInt(raw, 10)] || '';
          else if (t === 'b') value = raw === '1' ? 'TRUE' : 'FALSE';
          else value = raw;
        }
        const r = rowNumber(ref) - 1;
        (rows[r] = rows[r] || [])[colIndex(ref)] = value;
      }
      sheets.push({ name: name, rows: rows });
    }
    return { sheets: sheets };
  }

  // ---------- 설문 데이터로 바꾸기 ----------
  const norm = (s) => String(s == null ? '' : s).trim();

  function mapType(raw) {
    const t = norm(raw).replace(/\s/g, '').toLowerCase();
    if (!t) return '';
    if (/체크|복수|다중|multi|check/.test(t)) return 'multi';
    if (/객관|단일|라디오|single|radio|choice/.test(t)) return 'single';
    if (/주관|장문|서술|단답|text|paragraph|short/.test(t)) return 'text';
    return null;
  }
  function mapRequired(raw) {
    const t = norm(raw).replace(/\s/g, '').toLowerCase();
    if (!t) return '';
    if (/^(예|네|y|yes|o|true|필수|1)$/.test(t)) return true;
    if (/^(아니오|아니요|아뇨|no|n|x|false|선택|0)$/.test(t)) return false;
    return null;
  }

  async function parseSurveyXlsx(arrayBuffer) {
    const book = await readWorkbook(arrayBuffer);
    const warnings = [];
    const problems = [];
    const survey = { title: '', description: '', questions: [] };

    const settings = book.sheets.find(function (s) { return s.name.trim() === '설정'; });
    if (settings) {
      for (const row of settings.rows) {
        if (!row) continue;
        const key = norm(row[0]);
        const val = norm(row[1]);
        if (key === '설문지 제목' || key === '제목') survey.title = val;
        else if (key === '설문지 설명' || key === '설명') survey.description = val;
      }
    } else {
      warnings.push("[설정] 시트가 없어서 설문지 제목·설명은 비워 둬요.");
    }

    const hasQuestionHeader = (s) => s.rows.some(function (r) { return r && r.some(function (c) { return norm(c) === '질문'; }); });
    const qs = book.sheets.find(function (s) { return s.name.trim() === '문항'; }) || book.sheets.find(hasQuestionHeader);
    if (!qs) throw new Error("[문항] 시트를 찾지 못했어요. 내려받은 양식을 그대로 사용했는지 확인해 주세요.");

    let headerIdx = -1;
    for (let i = 0; i < qs.rows.length; i++) {
      const r = qs.rows[i];
      if (r && r.some(function (c) { return norm(c) === '질문'; })) { headerIdx = i; break; }
    }
    if (headerIdx < 0) throw new Error("[문항] 시트 첫 줄에서 '질문' 칸을 찾지 못했어요. 첫 줄의 제목 칸은 바꾸지 마세요.");

    const header = qs.rows[headerIdx];
    const qCol = header.findIndex(function (c) { return norm(c) === '질문'; });
    const typeCol = header.findIndex(function (c) { return norm(c) === '유형'; });
    const reqCol = header.findIndex(function (c) { return norm(c) === '필수'; });
    const choiceCols = [];
    header.forEach(function (c, i) { if (norm(c).startsWith('선택지')) choiceCols.push(i); });
    if (typeCol < 0) throw new Error("[문항] 시트에서 '유형' 칸을 찾지 못했어요.");

    for (let i = headerIdx + 1; i < qs.rows.length; i++) {
      const r = qs.rows[i] || [];
      const lineNo = i + 1;
      const title = norm(r[qCol]);
      const choices = choiceCols.map(function (c) { return norm(r[c]); }).filter(Boolean);

      if (!title) {
        if (choices.length || norm(r[typeCol])) warnings.push(lineNo + '번째 줄: 질문 칸이 비어 있어서 건너뛰었어요.');
        continue;
      }

      let type = mapType(r[typeCol]);
      if (type === null) {
        problems.push(lineNo + "번째 줄: 유형 '" + norm(r[typeCol]) + "'을(를) 알 수 없어요. 객관식, 체크박스, 주관식 중에서 골라 주세요.");
        continue;
      }
      if (type === '') type = choices.length ? 'single' : 'text';

      if (type === 'text' && choices.length) {
        warnings.push(lineNo + '번째 줄: 주관식이라서 선택지는 입력하지 않아요.');
      }
      if (type !== 'text' && choices.length < 2) {
        problems.push(lineNo + '번째 줄: 객관식·체크박스는 선택지가 2개 이상 필요해요. (지금 ' + choices.length + '개)');
        continue;
      }

      let required = reqCol >= 0 ? mapRequired(r[reqCol]) : '';
      if (required === null) {
        warnings.push(lineNo + "번째 줄: 필수 칸 '" + norm(r[reqCol]) + "'을(를) 알 수 없어서 기본값으로 처리했어요.");
        required = '';
      }
      if (required === '') required = type !== 'text';

      survey.questions.push({ title: title, type: type, choices: type === 'text' ? [] : choices, required: required });
    }

    if (problems.length) throw new Error('엑셀 내용을 확인해 주세요.\n· ' + problems.join('\n· '));
    if (survey.questions.length === 0) throw new Error('질문을 찾지 못했어요. [문항] 시트의 질문 칸에 내용을 적었는지 확인해 주세요.');
    if (survey.questions.length > MAX_QUESTIONS) warnings.push('질문이 ' + MAX_QUESTIONS + '개를 넘어요. 입력에 시간이 오래 걸릴 수 있어요.');

    return { survey: survey, warnings: warnings };
  }

  // 질문 앞에 'Q1. ' 번호를 붙인 복사본을 돌려줍니다. 이미 번호가 있으면 그대로 둡니다.
  function numberQuestions(survey, on) {
    const copy = JSON.parse(JSON.stringify(survey));
    if (!on) return copy;
    copy.questions.forEach(function (q, i) {
      if (!/^\s*[Qq]?\s*\d+\s*[.)\]:]/.test(q.title)) q.title = 'Q' + (i + 1) + '. ' + q.title;
    });
    return copy;
  }

  const api = { parseSurveyXlsx: parseSurveyXlsx, numberQuestions: numberQuestions };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else { root.parseSurveyXlsx = parseSurveyXlsx; root.numberQuestions = numberQuestions; }
})(typeof self !== 'undefined' ? self : this);
