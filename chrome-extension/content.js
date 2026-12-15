/**
 * 열려 있는 구글폼 '편집' 화면에 설문 데이터를 입력합니다.
 * 팝업에서 chrome.scripting.executeScript 로 주입되며, window.__jejuFormFill(survey, options) 를 호출합니다.
 *
 * 구글폼 화면은 class 이름이 자주 바뀌어서, 접근성 속성(role, aria-label)으로 요소를 찾습니다.
 * 화면 문구가 한국어일 때를 기준으로 만들었습니다.
 *
 * 직접 만들어 보며 알게 된 점
 *  - 칸에 글자를 넣기 전에 먼저 클릭해서 '활성화'해야 입력이 반영됩니다. (처음 열린 질문, 설명 칸 등)
 *  - 질문 유형 메뉴는 가짜 클릭으로는 안 열려서 ↓ 키로 열고, 좌표가 있는 클릭으로 고릅니다.
 */
(function () {
  const LABEL = {
    formTitle: '설문지 제목',
    formDesc: '설문지 설명',
    question: '질문',
    addQuestion: '질문 추가',
    optionValue: '옵션 값',
    optionAdd: '옵션 추가',
    type: '질문 유형',
    required: '필수',
  };
  const TYPE_NAME = { single: '객관식 질문', multi: '체크박스', text: '장문형' };

  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const all = (sel, root) => Array.from((root || document).querySelectorAll(sel));
  const isVisible = (el) => !!el && el.offsetParent !== null;

  async function waitFor(fn, timeout, step) {
    const end = Date.now() + (timeout || 4000);
    while (Date.now() < end) {
      const v = fn();
      if (v) return v;
      await sleep(step || 50);
    }
    return null;
  }

  function report(onProgress, text) {
    try { if (onProgress) onProgress(text); } catch (e) { /* 팝업이 닫혀 있어도 계속 진행 */ }
  }

  // ----- 마우스 / 키보드 흉내 -----
  function mouse(el, type) {
    const r = el.getBoundingClientRect();
    el.dispatchEvent(new MouseEvent(type, {
      bubbles: true, cancelable: true, view: window, button: 0,
      clientX: r.left + r.width / 2, clientY: r.top + r.height / 2,
    }));
  }
  async function realClick(el) {
    mouse(el, 'mousedown'); await sleep(40);
    mouse(el, 'mouseup'); await sleep(40);
    mouse(el, 'click'); await sleep(40);
  }
  function key(el, type, k, code) {
    el.dispatchEvent(new KeyboardEvent(type, { key: k, code: code, keyCode: code, which: code, bubbles: true, cancelable: true }));
  }
  const KEY = { ESC: 27, DOWN: 40 };

  // ----- 요소 찾기 -----
  function editableByLabel(label) {
    return all('[role="textbox"][contenteditable="true"]').filter(function (el) {
      const l = document.getElementById(el.getAttribute('aria-labelledby'));
      return l && l.textContent.trim() === label;
    });
  }
  const questionBoxes = () => editableByLabel(LABEL.question);

  // 질문 제목 칸이 딱 하나만 들어 있는 가장 큰 상위 요소 = 그 질문 카드
  function cardOf(titleBox) {
    const boxes = questionBoxes();
    let el = titleBox;
    while (el.parentElement) {
      const next = el.parentElement;
      const inside = boxes.filter(function (b) { return next.contains(b); }).length;
      if (inside > 1) break;
      el = next;
    }
    return el;
  }

  // ----- 글자 입력 (입력칸 / 서식 있는 칸 모두 같은 방식) -----
  const readValue = (el) => (typeof el.value === 'string' ? el.value : el.textContent).trim();

  // settle: 입력 직후 바로 다른 칸으로 넘어가면 구글이 값을 되돌리는 경우가 있어서 잠시 기다립니다.
  async function setText(el, text, settle) {
    for (let attempt = 0; attempt < 3; attempt++) {
      await realClick(el);           // 먼저 활성화
      el.focus();
      if (typeof el.select === 'function') {
        el.select();
      } else {
        const range = document.createRange();
        range.selectNodeContents(el);
        const sel = window.getSelection();
        sel.removeAllRanges();
        sel.addRange(range);
      }
      document.execCommand('insertText', false, text);
      await sleep(settle === undefined ? 450 : settle);
      if (readValue(el) === text.trim()) return;
    }
    throw new Error("'" + text.slice(0, 20) + "' 입력이 반영되지 않았습니다.");
  }

  // ----- 질문 하나 추가 -----
  // '질문 추가'는 선택된 질문 바로 아래에 새 질문을 만들므로, 새로 생긴 칸을 집합 차이로 찾습니다.
  async function addQuestion() {
    const before = questionBoxes();
    const buttons = all('[role="button"][aria-label="' + LABEL.addQuestion + '"]');
    const btn = buttons.filter(isVisible).pop() || buttons.pop();
    if (!btn) throw new Error("'질문 추가' 버튼을 찾지 못했습니다. 구글폼 편집 화면(질문 탭)인지 확인해 주세요.");
    btn.click();
    const created = await waitFor(function () {
      return questionBoxes().find(function (b) { return before.indexOf(b) === -1; });
    }, 5000);
    if (!created) throw new Error('새 질문 칸이 만들어지지 않았습니다.');
    await sleep(250);
    return created;
  }

  // 아직 아무것도 입력하지 않은 기본 질문인지 (새 설문지를 열면 질문이 하나 들어 있음)
  function isUntouchedFirstQuestion() {
    const boxes = questionBoxes();
    if (boxes.length !== 1) return false;
    const text = boxes[0].textContent.trim();
    const card = cardOf(boxes[0]);
    const values = all('input[aria-label="' + LABEL.optionValue + '"]', card);
    const defaultTitle = text === '' || text === '제목 없는 질문';
    const defaultOptions = values.length <= 1 && values.every(function (v) { return /^옵션 \d+$/.test(v.value) || v.value === ''; });
    return defaultTitle && defaultOptions;
  }

  // ----- 질문 유형 바꾸기 -----
  const typeBox = (card) => card.querySelector('[role="listbox"][aria-label="' + LABEL.type + '"]');
  const shownOptions = (lb) => Array.from(lb.querySelectorAll('[role="option"]')).filter(function (o) { return o.getBoundingClientRect().height > 0; });
  function currentTypeName(card) {
    const lb = typeBox(card);
    const sel = lb && lb.querySelector('[role="option"][aria-selected="true"]');
    return sel ? sel.textContent.trim() : '';
  }

  async function setType(card, name) {
    if (currentTypeName(card) === name) return;
    const lb = typeBox(card);
    if (!lb) throw new Error('질문 유형 선택칸을 찾지 못했습니다.');

    for (let attempt = 0; attempt < 3; attempt++) {
      lb.scrollIntoView({ block: 'center' });
      await sleep(150);
      lb.focus();
      key(lb, 'keydown', 'ArrowDown', KEY.DOWN);             // 메뉴 열기
      const opened = await waitFor(function () { return shownOptions(lb).length > 1; }, 1500);
      if (!opened) continue;

      const opt = shownOptions(lb).find(function (o) { return o.textContent.trim() === name; });
      if (!opt) continue;
      await realClick(opt);                                  // 항목 고르기
      await waitFor(function () { return currentTypeName(card) === name; }, 2000);

      // 메뉴가 안 닫혀 있으면 Esc 로 닫기
      const stillOpen = await waitFor(function () { return shownOptions(lb).length <= 1; }, 800);
      if (!stillOpen) {
        const target = shownOptions(lb)[0] || opt;
        key(target, 'keydown', 'Escape', KEY.ESC);
        key(target, 'keyup', 'Escape', KEY.ESC);
        await waitFor(function () { return shownOptions(lb).length <= 1; }, 1500);
      }
      await sleep(250);
      if (currentTypeName(card) === name) return;
    }
    throw new Error("질문 유형을 '" + name + "'(으)로 바꾸지 못했습니다.");
  }

  // ----- 선택지 입력 -----
  // 첫 칸에 쓰고, Enter 로 다음 칸을 만들어 가며 채웁니다.
  // (Enter 를 눌러야 값이 확정되고, 첫 칸의 기본값 '옵션 1' 로 되돌아가지 않습니다.)
  async function fillChoices(card, choices) {
    const valueInputs = () => all('input[aria-label="' + LABEL.optionValue + '"]', card);
    let current = await waitFor(function () { return valueInputs()[0]; }, 3000);
    if (!current) throw new Error('선택지 입력칸을 찾지 못했습니다.');

    for (let i = 0; i < choices.length; i++) {
      await setText(current, choices[i], 200);
      if (i === choices.length - 1) break;

      const before = valueInputs().length;
      key(current, 'keydown', 'Enter', 13);                    // 다음 선택지 칸 만들기
      const next = await waitFor(function () {
        const a = document.activeElement;
        return valueInputs().length > before && a && a !== current &&
               a.getAttribute('aria-label') === LABEL.optionValue && card.contains(a) ? a : null;
      }, 3000);
      if (!next) throw new Error('선택지 ' + (i + 2) + ' 번째 칸이 만들어지지 않았습니다.');
      current = next;
    }

    // 마지막 칸 확정
    current.blur();
    await sleep(300);
  }

  // ----- 필수 -----
  function setRequired(card, want) {
    const cb = card.querySelector('[role="checkbox"][aria-label="' + LABEL.required + '"]');
    if (!cb) throw new Error("'필수' 스위치를 찾지 못했습니다.");
    if ((cb.getAttribute('aria-checked') === 'true') !== want) cb.click();
  }

  // ----- 진행 상황 띠 -----
  function makeBanner() {
    const old = document.getElementById('jeju-fill-banner');
    if (old) old.remove();
    const el = document.createElement('div');
    el.id = 'jeju-fill-banner';
    el.setAttribute('role', 'status');
    el.style.cssText = 'position:fixed;left:50%;top:12px;transform:translateX(-50%);z-index:2147483647;' +
      'padding:10px 18px;border-radius:999px;background:#0f5c6e;color:#fff;font:600 14px/1.4 sans-serif;' +
      'box-shadow:0 4px 16px rgba(0,0,0,.3);pointer-events:none;';
    document.body.appendChild(el);
    return {
      set: function (t) { el.textContent = '🍊 ' + t + ' (화면을 건드리지 마세요)'; },
      done: function (t) {
        el.textContent = '🍊 ' + t;
        el.style.background = '#1a7f4b';
        setTimeout(function () { el.remove(); }, 15000);
      },
    };
  }

  // ----- 전체 입력 -----
  async function fill(survey, options) {
    options = options || {};
    const total = survey.questions.length;

    if (!location.pathname.includes('/forms/') || !location.pathname.endsWith('/edit')) {
      throw new Error('구글폼 편집 화면(주소가 .../edit 로 끝나는 화면)에서 실행해 주세요.');
    }
    // 새 폼은 화면이 다 그려질 때까지 몇 초 걸리므로 편집 화면이 나타날 때까지 기다림
    const ready = await waitFor(function () {
      return editableByLabel(LABEL.formTitle)[0] && questionBoxes().length > 0;
    }, 30000, 300);
    if (!ready) {
      throw new Error('구글폼 편집 화면을 찾지 못했습니다. 설문지의 [질문] 탭이 열려 있는지 확인해 주세요.');
    }
    await sleep(800);

    // 진행 상황을 화면 위쪽 띠로 보여 줌 (팝업이 닫혀 있어도 보이도록)
    const banner = makeBanner();
    const onProgress = function (text) {
      banner.set(text);
      if (options.onProgress) options.onProgress(text);
    };

    // 처음 열린 기본 질문이 아직 비어 있는지는 설문 제목을 고치기 전에 확인
    const reuseFirst = isUntouchedFirstQuestion();

    if (options.fillTitle !== false) {
      report(onProgress, '제목과 설명 입력 중…');
      const t = editableByLabel(LABEL.formTitle)[0];
      if (t && survey.title) await setText(t, survey.title);
      const d = editableByLabel(LABEL.formDesc)[0];
      if (d && survey.description) await setText(d, survey.description);
    }

    for (let i = 0; i < total; i++) {
      const q = survey.questions[i];
      report(onProgress, (i + 1) + ' / ' + total + ' 입력 중…');

      let titleBox;
      if (i === 0 && reuseFirst) titleBox = questionBoxes()[0];
      else titleBox = await addQuestion();

      await setText(titleBox, q.title);
      await sleep(250); // 제목 문구에 따라 구글이 유형을 자동으로 바꾸기도 해서 잠시 기다림

      const card = cardOf(titleBox);
      await setType(card, TYPE_NAME[q.type]);
      if (q.type !== 'text') await fillChoices(card, q.choices);
      setRequired(card, !!q.required);
      await sleep(150);
    }

    report(onProgress, '완료');
    banner.done('완료! ' + total + '문항을 입력했어요. 내용을 확인하고 [게시]는 직접 눌러 주세요.');
    return { count: total, url: location.href };
  }

  window.__jejuFormFill = fill;
})();
