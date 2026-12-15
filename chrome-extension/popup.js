(function () {
  const $ = (id) => document.getElementById(id);
  const TYPE_LABEL = { single: '객관식', multi: '체크박스', text: '주관식' };

  let survey = null;
  let running = false;

  $('version').textContent = 'v' + chrome.runtime.getManifest().version;

  function setStatus(text, kind) {
    const el = $('status');
    el.textContent = text || '';
    el.className = kind || '';
  }

  function renderWarnings(list) {
    const ul = $('pvWarn');
    ul.textContent = '';
    (list || []).forEach(function (w) {
      const li = document.createElement('li');
      li.textContent = w;
      ul.appendChild(li);
    });
    ul.hidden = !(list && list.length);
  }

  function renderPreview(s) {
    $('preview').hidden = false;
    $('pvTitle').textContent = s.title || '(제목 없음)';
    $('pvCount').textContent = s.questions.length + '문항';
    const list = $('pvList');
    list.textContent = '';
    s.questions.forEach(function (q) {
      const li = document.createElement('li');
      li.textContent = q.title + ' ';
      const small = document.createElement('small');
      small.textContent = '· ' + TYPE_LABEL[q.type] + (q.type === 'text' ? '' : ' ' + q.choices.length + '개') + (q.required ? ' · 필수' : '');
      li.appendChild(small);
      list.appendChild(li);
    });
  }

  $('file').addEventListener('change', async function (e) {
    const file = e.target.files[0];
    survey = null;
    $('run').disabled = true;
    $('preview').hidden = true;
    setStatus('');
    if (!file) return;

    $('fileLabel').textContent = file.name;
    renderWarnings([]);
    try {
      let parsed;
      let warnings = [];
      if (/\.xlsx$/i.test(file.name)) {
        const r = await window.parseSurveyXlsx(await file.arrayBuffer());
        parsed = r.survey;
        warnings = r.warnings;
      } else if (/\.xls$/i.test(file.name)) {
        setStatus('옛날 형식(.xls)은 읽을 수 없어요. 엑셀에서 [다른 이름으로 저장]으로 .xlsx 로 저장해 주세요.', 'error');
        return;
      } else {
        parsed = window.parseSurveyMd(await file.text());
        if (parsed.questions.length === 0) {
          setStatus('질문을 찾지 못했어요. **Q1. 질문** 형태의 줄이 있는지 확인해 주세요.', 'error');
          return;
        }
      }
      survey = parsed;
      renderPreview(parsed);
      renderWarnings(warnings);
      $('run').disabled = false;
    } catch (err) {
      setStatus(err.message, 'error');
    }
  });

  chrome.runtime.onMessage.addListener(function (msg) {
    if (msg && msg.type === 'jeju-progress' && running) setStatus(msg.text);
  });

  $('run').addEventListener('click', async function () {
    if (!survey || running) return;

    const tabs = await chrome.tabs.query({ active: true, currentWindow: true });
    const tab = tabs[0];
    const url = (tab && tab.url) || '';
    if (!/^https:\/\/docs\.google\.com\/forms\/d\/[^/]+\/edit/.test(url)) {
      setStatus('구글폼 편집 화면(…/forms/d/…/edit)을 연 탭에서 눌러 주세요.', 'error');
      return;
    }

    const data = window.numberQuestions(survey, $('numberQ').checked);

    running = true;
    $('run').disabled = true;
    setStatus('입력을 시작합니다…');

    try {
      await chrome.scripting.executeScript({ target: { tabId: tab.id }, files: ['content.js'] });
      const results = await chrome.scripting.executeScript({
        target: { tabId: tab.id },
        args: [data, $('fillTitle').checked],
        func: async function (data, fillTitle) {
          try {
            const r = await window.__jejuFormFill(data, {
              fillTitle: fillTitle,
              onProgress: function (text) { chrome.runtime.sendMessage({ type: 'jeju-progress', text: text }); },
            });
            return { ok: true, count: r.count };
          } catch (e) {
            return { ok: false, error: e && e.message ? e.message : String(e) };
          }
        },
      });
      const r = results && results[0] && results[0].result;
      if (r && r.ok) setStatus('완료! ' + r.count + '문항을 입력했어요. 화면에서 확인해 주세요.', 'ok');
      else setStatus('멈췄어요: ' + ((r && r.error) || '알 수 없는 오류'), 'error');
    } catch (err) {
      setStatus('실행하지 못했어요: ' + err.message, 'error');
    } finally {
      running = false;
      $('run').disabled = false;
    }
  });
})();
